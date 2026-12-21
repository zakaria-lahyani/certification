# Fiche de synthèse — AZ-305 Designing Microsoft Azure Infrastructure Solutions (à relire à J-2)

> Le condensé des 5 [fiches topics](README.md#fiches-par-topic). Compétences évaluées au 17 avril 2026, toujours valables d'après le guide vérifié le 20 déc. 2026.
> Les bases de l'AZ-104 sont supposées acquises (voir sa [fiche de synthèse](../04-az-104/fiche-synthese.md)). À relire avec ta fiche d'erreurs ([suivi.md](suivi.md)).
> **Méthode** : repérer d'abord la **contrainte prioritaire** de la question, éliminer ce qui la viole, puis choisir la solution **la plus simple** qui la respecte.

## 1. La contrainte décide

| Mot-clé | Ce qu'il oriente |
|---|---|
| *minimize costs* | Le service le moins cher qui remplit **juste** le besoin : PaaS, tier inférieur, serverless, LRS, restaurer plutôt que répliquer |
| *minimize administrative effort* | Managé ou PaaS plutôt qu'IaaS ; Container Apps plutôt qu'AKS ; SQL Database plutôt que SQL sur VM |
| *highly available*, *zero downtime* | Zones de disponibilité, géo-redondance, actif-actif, Front Door devant plusieurs régions |
| *RPO / RTO* | RTO en heures → **restaurer** (Backup) ; RTO en minutes → **répliquer** (ASR, failover groups, multi-région) |
| *data residency*, souveraineté | Région, Policy *Allowed locations*, pas de géo-réplication hors de la zone géographique |
| *least privilege* | RBAC à la portée la plus basse, **PIM**, managed identities |
| *lowest latency*, global | Front Door (L7), CDN, Cosmos DB multi-région, Business Critical |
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
| Déployer un environnement gouverné | **Deployment stacks** + template specs (Blueprints est retiré le 31/01/2027) |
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
| Le DBA ne doit pas voir les données | **Always Encrypted** ; masquer pour certains utilisateurs → **Dynamic data masking** ; filtrer les lignes → **RLS** |
| Clé de chiffrement gérée par le client | **TDE avec CMK** (Key Vault) |
| Preuve d'inaltérabilité des données | **Ledger** |
| Cohérence forte entre régions | Cosmos DB **Strong** (2× RU en lecture, pas avec multi-region writes) |
| L'utilisateur voit ses propres écritures | **Session** (défaut) |
| Données en ordre, sans trou | **Consistent prefix** ; débit maximal → **Eventual** |
| Retard borné et RPO maîtrisé | **Bounded staleness** |
| Charge Cosmos imprévisible et faible | **Serverless** ; variable → **autoscale** ; stable → provisionné |
| Data lake pour l'analytique | **ADLS Gen2** (HNS) — mais pas de PITR ni de WORM par version |
| Rétention légale WORM (SEC 17a-4) | Politique d'immuabilité **verrouillée** (time-based) ou **legal hold** |
| Partages SMB à très haute performance, NFS d'entreprise | **Azure NetApp Files** |
| Orchestration ETL low-code | **Data Factory** (ou Data Factory dans Fabric) |
| Spark, data engineering avancé, ML | **Azure Databricks** |
| Plateforme analytique unifiée SaaS | **Microsoft Fabric** (Synapse reste supporté mais n'est plus la cible) |
| Flux en temps réel avec SQL simple | **Stream Analytics** ; séries temporelles et logs à requêter vite → **Azure Data Explorer** |

### Continuité d'activité (15–20 %)
| Besoin | Solution | RPO / RTO typiques |
|---|---|---|
| Revenir à un état antérieur, coût minimal | **Azure Backup** | RPO de 4 à 24 h, RTO en heures |
| VM qui doit redémarrer dans une autre région | **Azure Site Recovery** | RPO de quelques minutes (points toutes les 5 min), RTO < 2 h |
| Plusieurs bases SQL qui basculent ensemble, même chaîne de connexion | **Failover groups** (SQL DB et MI) | RTO < 60 s |
| Une seule base, réplicas de lecture dans d'autres régions | **Active geo-replication** (SQL DB seulement, 4 réplicas max) | RPO de quelques secondes |
| Survivre à la perte d'une zone sans perte de données | **Zone-redundant** SQL DB (pas en Basic/Standard DTU) | RPO 0, RTO < 30 s |
| Restaurer une base SQL à la minute près | **PITR** : 7 j par défaut, 35 max ; au-delà → **LTR** (10 ans) | |
| Cosmos DB, restauration fine | **Continuous backup** : 7 j gratuits, 30 ou 35 j payants | |
| Cosmos DB, disponibilité maximale en écriture | **Multi-region writes** (99,999 %) | |
| Blobs : restaurer après une suppression ou une corruption | Soft delete, versioning, PITR ; hors du compte → **vaulted backup** | |
| Lire dans la région secondaire pendant une panne | **RA-GRS / RA-GZRS** | |

- **Redondance ≠ sauvegarde** : une suppression est répliquée partout.
- Après un failover de stockage **non planifié**, le compte redevient **LRS**.
- **VMware ou physique vers Azure** : uniquement l'appliance de réplication ASR modernisée (l'expérience classique n'est plus supportée depuis mars 2026).
- **Recovery Services vault** : VM, SQL dans une VM, Azure Files, MARS, ASR. **Backup vault** : disques, blobs, ADLS, AKS, PostgreSQL.

**SLA composite** : en série, on **multiplie** ; pour un tier redondant, on prend **1 − (1 − SLA)ⁿ**.
- Front Door 99,99 % × App Service 99,95 % × SQL 99,99 % = **99,93 %**.
- Deux régions App Service : 1 − (0,0005)² ≈ 99,99998 %, puis × Front Door 99,99 % × Cosmos DB multi-région 99,999 % → **99,989 %**.
- Repères : VM seule 99,9 % · availability set 99,95 % · 2 zones ou plus 99,99 % (« 9-95-99 »).

### Infrastructure (30–35 %)
| La question dit… | Réponse attendue |
|---|---|
| Kubernetes complet, contrôle fin | **AKS** ; Kubernetes caché, microservices, scale to zero → **Container Apps** ; un seul conteneur ponctuel → **ACI** |
| Code déclenché par événement, serverless | **Functions**, plan **Flex Consumption** par défaut (Consumption Linux retiré) |
| Pas de démarrage à froid, VNet | Functions **Premium** |
| Workflow avec beaucoup de connecteurs | **Logic Apps** (Standard pour le VNet et l'hébergement dédié) |
| Calcul parallèle massif, HPC | **Azure Batch** (Spot, plus de low-priority) |
| Ordre FIFO, détection de doublons, transactions, dead-letter | **Service Bus** (sessions pour le FIFO) |
| File simple, énorme, bon marché | **Storage Queue** (64 Ko par message) |
| Réagir à un événement discret (blob créé, ressource modifiée) | **Event Grid** |
| Millions d'événements par seconde, télémétrie, Kafka | **Event Hubs** (2 M/s → Premium ou Dedicated) |
| Exposer des API avec quotas, versions, portail développeur | **API Management** ; multi-région ou self-hosted gateway → **Premium classique** |
| Cache de session ou de données | **Azure Managed Redis** (Azure Cache for Redis en retrait) |
| Feature flags, paramètres centralisés | **App Configuration** ; secrets → **Key Vault** (références depuis App Configuration) |
| Migration : premier inventaire et évaluation | **Azure Catalyst** (ex-Azure Migrate, l'examen peut dire « Azure Migrate ») |
| SQL Server vers SQL Database | **DMS hors ligne** (en ligne : réplication transactionnelle ou outils partenaires) |
| SQL Server vers Managed Instance, temps d'arrêt minimal | **MI link** (seule voie en ligne vers Business Critical) ou DMS en ligne ; jobs et logins à recréer |
| 80 To sur un lien de 200 Mbit/s | **Data Box** (1 To ≈ 1 jour à 100 Mbit/s → environ 53 jours ici) |
| Garder un serveur de fichiers on-prem avec cache | **Azure File Sync** ; vider le serveur → **Storage Mover** |
| Connexion privée avec SLA et bande passante garantie | **ExpressRoute** (pas chiffré par défaut) ; via Internet chiffré → **VPN Gateway** |
| Beaucoup de sites (plus de 100 tunnels), transit global | **Virtual WAN Standard** (Basic = VPN seul) |
| Relier deux sites on-prem via le backbone Microsoft | **ExpressRoute Global Reach** ; contourner la passerelle vers les VNets → **FastPath** |
| HTTP(S) global, WAF, latence minimale | **Front Door** (WAF managé et Private Link vers l'origine → Premium) |
| HTTP(S) régional, WAF, routage par URL | **Application Gateway** |
| Non-HTTP global, routage DNS | **Traffic Manager** ; non-HTTP régional → **Load Balancer** |
| Inspection TLS sortante, IDPS | Azure Firewall **Premium** ; catégories web → Standard suffit |
| PaaS joignable seulement en privé, y compris depuis on-prem | **Private endpoint** + DNS privé |
| App Service : slots et autoscale / zones / isolation réseau | **Standard** (5 slots) / **Premium v3-v4** (≥ 2 instances) / **Isolated v2** (ASE v3) |
| Événement Azure (blob créé) / MQTT ou pull | Event Grid **Basic** (system topic) / Event Grid **Standard** (namespace) |
| Bloquer l'exfiltration entre PaaS | **Network Security Perimeter** ; NVA en BGP → **Route Server** |
| DNS d'un private endpoint depuis on-prem | Zone `privatelink.*` dans le hub + **DNS Private Resolver** (forwarder conditionnel vers la zone publique) |
| Protection DDoS de toutes les IP d'un VNet | **DDoS Network Protection** ; quelques IP → **IP Protection** (sans Rapid Response ni protection des coûts) |

## 3. Les chiffres à connaître

| Sujet | Chiffre |
|---|---|
| SLA VM | 99,9 % seule · 99,95 % availability set · 99,99 % sur 2 zones |
| SQL Hyperscale | 128 To, 0 à 4 réplicas HA, 30 réplicas nommés |
| PITR / LTR | 7 j par défaut, 35 j max / 10 ans |
| Cosmos continuous backup | 7, 30 ou 35 j |
| ASR | Points crash-consistent toutes les 5 min, rétention 15 j max |
| Soft delete Azure Backup | 14 j gratuits, jusqu'à 180, impossible à désactiver |
| Messages | Storage Queue 64 Ko · Service Bus Standard 256 Ko · Premium 1 Mo par défaut, 100 Mo en AMQP |
| Event Hubs rétention | 1 j (Basic) · 7 j (Standard) · 90 j (Premium, Dedicated) |
| Functions | Consumption : 5 min par défaut, 10 max ; HTTP : 230 s partout |
| Niveaux d'accès | Cool 30 j · Cold 90 j · Archive 180 j |
| Transfert | 1 To ≈ 22 h à 100 Mbit/s |
| Data Box | 120 ou 525 To (Heavy retiré) ; Data Box Disk ≈ 35 To par commande |
| Retraits | Blueprints 31/01/2027 · Front Door classic 31/03/2027 · Redis Enterprise 31/03/2027 · CDN classic 30/09/2027 · Redis Basic/Standard/Premium 30/09/2028 · Spring Apps 31/03/2028 · DMS classic 15/03/2026 · Azure Data Studio 28/02/2026 |

## 4. Les pièges qui reviennent
- **SQL Database pour une appli qui utilise SQL Agent** ou des requêtes cross-database : non, Managed Instance.
- **Serverless en Business Critical** ou dans un elastic pool : impossible.
- **Strong consistency avec multi-region writes** : incompatible.
- **ZRS + Archive** : impossible ; **ADLS Gen2 + PITR ou WORM par version** : impossible.
- **Géo-redondance comme sauvegarde** : non, une suppression est répliquée.
- **Active geo-replication pour une Managed Instance** : non, failover groups.
- **Azure Backup pour un RTO de quelques minutes** : non, il faut répliquer.
- **Traffic Manager pour du WAF** : non, Traffic Manager ne fait que du DNS ; WAF → Front Door ou Application Gateway.
- **Load Balancer pour router par URL** : non, c'est de la couche 4.
- **ExpressRoute « chiffré »** : pas par défaut (MACsec sur Direct, ou VPN par-dessus).
- **Service endpoint pour un accès depuis on-prem** : non, private endpoint.
- **Copier 80 To par le réseau sur un lien lent** : faire le calcul, puis Data Box.
- **Firewall Premium pour filtrer par catégories web** : Standard suffit.
- **Nouveaux designs avec Azure Cache for Redis, Blueprints, Front Door classic, DMS classic** : retirés ou en retrait.

## 5. Le jour J
- Pour chaque question, **nommer la contrainte** avant de lire les réponses.
- Études de cas : lire les **exigences** business et techniques, puis les questions ; pas de retour après validation.
- Entre deux réponses valides, prendre celle qui demande **le moins d'effort** ou **le moins de coût**, selon ce que la question demande.
- Microsoft Learn est disponible, mais seulement pour vérifier un chiffre ou une capacité de tier.
