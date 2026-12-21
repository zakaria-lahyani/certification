# Examen blanc — AZ-305 Designing Microsoft Azure Infrastructure Solutions
> 54 questions · 100 minutes · conditions réelles. Score indicatif : % de bonnes réponses ; viser ≥ 80 % (la barre officielle est 700/1000, score pondéré non publié).
> Répartition : Identité, gouvernance et monitoring 14 · Stockage de données 11 · Continuité d'activité 9 · Infrastructure 20 (soit 26 / 20 / 17 / 37 % : l'infrastructure dépasse un peu sa fourchette de 30–35 % pour couvrir les 4 objectifs ajoutés en Q51 à Q54).
> Méthode : pour chaque question, repérer d'abord la contrainte prioritaire (coût, effort, HA, RPO/RTO, conformité). Séries oui/non et études de cas : pas de retour en arrière.
> Reporter le score par domaine dans [suivi.md](suivi.md).

*Basé sur le guide d'étude officiel (compétences au 17 avril 2026, toujours en vigueur au 20 décembre 2026) et sur la documentation learn.microsoft.com consultée le 20/12/2026. Noms de services à jour : Azure Managed Redis, Microsoft Entra External ID, Azure Monitor Agent, DMS (Azure portal), Azure Catalyst (nouveau nom d'Azure Migrate), Global load balancer (ex-cross-region). Dates de retrait : table [Retraits et renommages](fiche-synthese.md#retraits-et-renommages).*

**Notation.** 1 point par question. Choix multiples (« Choisissez-en deux ») et glisser-déposer : 1 point seulement si **tout** est juste. Pour les glisser-déposer, chaque service peut être utilisé une fois, plusieurs fois ou pas du tout.

---

## Questions

### Q1
L'équipe sécurité utilise un SIEM tiers hébergé on-premises. Elle doit recevoir **en quasi temps réel** les journaux de ressources de 300 ressources Azure et le journal d'activité des abonnements. Vous configurez des paramètres de diagnostic. Quelle destination choisir ?

- A. Un compte de stockage Azure
- B. Un espace de travail Log Analytics
- C. Azure Event Hubs
- D. Des classeurs Azure Monitor (Workbooks)

### Q2
Une base Azure SQL Database de recette n'est utilisée que quelques heures par semaine, à des moments imprévisibles. Un délai de quelques secondes à la première connexion est acceptable. Vous devez **minimiser le coût**. Que recommandez-vous ?

- A. Business Critical, calcul provisionné, 2 vCores
- B. General Purpose, calcul serverless avec mise en pause automatique
- C. Hyperscale, calcul provisionné, 2 vCores
- D. General Purpose, calcul provisionné, 2 vCores

### Q3
Une équipe déploie 25 microservices conteneurisés. Certains sont déclenchés par des messages Service Bus et doivent pouvoir **descendre à zéro instance**. L'équipe n'a **pas besoin d'accéder à l'API Kubernetes** et veut **minimiser l'effort d'exploitation** (pas de gestion de cluster ni de mises à niveau de nœuds). Quel service recommandez-vous ?

- A. Azure Kubernetes Service (AKS Standard)
- B. Azure Container Instances
- C. Azure App Service (conteneurs)
- D. Azure Container Apps

### Q4
Suite à deux acquisitions, votre entreprise possède **trois forêts Active Directory déconnectées** (aucune approbation, aucune connectivité réseau entre elles). Tous les utilisateurs doivent se connecter à Microsoft 365 avec leur mot de passe AD, l'authentification doit continuer de fonctionner si les datacenters on-premises sont indisponibles, et vous voulez **minimiser l'infrastructure on-premises**. Que recommandez-vous ?

- A. Microsoft Entra Cloud Sync avec synchronisation du hachage de mot de passe, un agent de provisionnement léger par forêt
- B. Un serveur Microsoft Entra Connect Sync par forêt, chacun avec l'authentification directe (PTA)
- C. Une fédération AD FS dans chaque forêt
- D. Microsoft Entra Domain Services

### Q5 — calcul de SLA composite
Une application web est déployée ainsi :
- Azure Front Door (SLA supposé : 99,99 %) ;
- une application App Service dans **deux régions** en actif-actif derrière Front Door (SLA supposé : 99,95 % par région) ;
- une **seule** base Azure SQL Database dans la région primaire, utilisée par les deux régions (SLA supposé : 99,99 %).

Quel est le SLA composite théorique de la solution (arrondi) ?

- A. 99,93 %
- B. 99,98 %
- C. 99,99 %
- D. 99,995 %

### Q6
Une base OLTP de 25 To croît de 1 To par mois et atteindra 60 To. Les exigences : restauration rapide quelle que soit la taille, sauvegardes sans impact sur les performances, jusqu'à 4 réplicas en lecture pour décharger le reporting, service PaaS. Quel niveau de service recommandez-vous ?

- A. Azure SQL Database Business Critical
- B. Azure SQL Database General Purpose
- C. Azure SQL Database Hyperscale
- D. Azure SQL Managed Instance Business Critical

### Q7 — glisser-déposer
Associez chaque besoin au service de messagerie ou d'événements le plus adapté.

| # | Besoin |
|---|---|
| 1 | Déclencher une Function à chaque création de blob, en mode push, avec filtrage par type d'événement |
| 2 | Ingérer 1,5 million d'événements de télémétrie par seconde, rejouer les 3 derniers jours, clients Apache Kafka existants |
| 3 | Traiter des commandes dans l'ordre strict par client, avec détection des doublons et transactions |
| 4 | File de travail simple dont le backlog peut dépasser 80 Go, coût minimal |
| 5 | Diffuser chaque événement « commande validée » à 4 systèmes abonnés, chacun avec son propre filtre, avec livraison durable |

| Lettre | Service |
|---|---|
| A | Service Bus — topic et abonnements |
| B | Files d'attente Azure Storage |
| C | Azure Event Grid |
| D | Azure Relay |
| E | Azure Event Hubs |
| F | Service Bus — file avec sessions |

### Q8
Vingt applications Azure Functions doivent accéder au même coffre Key Vault et au même compte de stockage. Les applications sont régulièrement supprimées et recréées par le pipeline ; les autorisations doivent survivre à ces recréations. Aucun secret ne doit être stocké. Vous devez **minimiser l'effort d'administration**. Que recommandez-vous ?

- A. Une identité managée affectée par le système sur chaque application, avec des attributions de rôles par application
- B. Une identité managée affectée par l'utilisateur, attachée aux 20 applications, avec des attributions de rôles uniques
- C. Un principal de service avec un secret client stocké dans les paramètres d'application
- D. Des jetons SAS et des clés d'accès stockés dans Key Vault

### Q9 — dimensionnement de migration
Vous devez transférer **200 To** de fichiers d'un NAS on-premises vers Azure Blob Storage en **moins de 3 semaines**. Le lien Internet fait 500 Mbit/s, dont 80 % sont utilisables pour la migration. Que recommandez-vous ?

- A. AzCopy sur le lien Internet existant
- B. Azure Data Box Disk
- C. Azure Data Box (appareil nouvelle génération)
- D. Azure Data Box Heavy

### Q10
Une base Azure SQL contient des numéros de sécurité sociale. Les DBA (y compris les administrateurs du serveur) ne doivent **jamais** pouvoir lire ces valeurs en clair ; seule l'application, qui détient les clés, peut les déchiffrer. Que recommandez-vous ?

- A. Transparent Data Encryption (TDE) avec clé gérée par le client
- B. Le masquage dynamique des données
- C. La sécurité au niveau des lignes (RLS)
- D. Always Encrypted

### Q11
Une application doit stocker des certificats TLS, des chaînes de connexion et une **clé protégée par HSM** utilisée comme clé gérée par le client (CMK) pour chiffrer Azure Storage. Exigence de conformité : clés HSM certifiées **FIPS 140-3 niveau 3**. Aucune exigence de tenant unique ni de souveraineté des clés. Vous devez **minimiser le coût**. Que recommandez-vous ?

- A. Azure Key Vault Standard
- B. Azure Key Vault Managed HSM
- C. Azure Key Vault Premium
- D. Azure Cloud HSM

### Q12 — choisissez-en deux
Des utilisateurs suppriment ou écrasent parfois des blobs par erreur. Vous devez pouvoir restaurer un blob supprimé **et** la version précédente d'un blob écrasé pendant 14 jours, avec un coût et un effort minimaux, sans coffre de sauvegarde séparé. Quelles **deux** fonctionnalités activer ?

- A. La suppression réversible (soft delete) des blobs, rétention 14 jours
- B. La suppression réversible des conteneurs
- C. Le stockage géo-redondant (GRS)
- D. Le versioning des blobs
- E. Une stratégie d'immuabilité avec rétention limitée dans le temps

### Q13
Une charge de travail soumise à PCI DSS doit faire inspecter **le trafic HTTPS sortant** (déchiffrement TLS) et appliquer un **système de détection et de prévention d'intrusion (IDPS)** à base de signatures. Quelle solution recommandez-vous ?

- A. Azure Firewall Premium
- B. Azure Firewall Standard
- C. Azure Firewall Basic
- D. Des groupes de sécurité réseau (NSG) avec des groupes de sécurité d'application

### Q14 — glisser-déposer
Associez chaque besoin au service de stockage le plus adapté.

| # | Besoin |
|---|---|
| 1 | Partages SMB pour des serveurs de fichiers Windows migrés tels quels, avec un cache local dans 12 agences |
| 2 | Data lake pour Spark avec espace de noms hiérarchique et ACL de type POSIX |
| 3 | Profils au format JSON, lectures et écritures < 10 ms dans 5 régions, écritures multi-régions |
| 4 | Fichiers de sauvegarde conservés 7 ans, lus moins d'une fois par an, réhydratation de 15 h acceptable, coût minimal |
| 5 | Millions d'entités clé/attributs à schéma souple, recherches simples par clé, une seule région, coût minimal |

| Lettre | Service |
|---|---|
| A | Azure SQL Database |
| B | Blob Storage — niveau Archive |
| C | Azure Files (avec Azure File Sync) |
| D | Azure Data Lake Storage Gen2 |
| E | Azure Table Storage |
| F | Azure Cosmos DB for NoSQL |

### Q15
Vous devez collecter les journaux d'événements Windows et les compteurs de performance de 400 VM Azure et de 100 serveurs on-premises dans un espace Log Analytics, en filtrant les données **à la collecte** pour limiter le coût d'ingestion. Que recommandez-vous ?

- A. L'agent Log Analytics (MMA) sur tous les serveurs
- B. L'extension Azure Diagnostics (WAD) vers un compte de stockage
- C. Des paramètres de diagnostic sur chaque VM
- D. Azure Monitor Agent avec des règles de collecte de données (DCR), les serveurs on-premises étant connectés via Azure Arc

### Q16
Vous migrez une base SQL Server 2019 on-premises vers une base unique **Azure SQL Database**. L'application ne tolère qu'une **coupure de quelques minutes** à la bascule. Quelle méthode prend en charge une migration **en ligne** vers cette cible ?

- A. Azure Database Migration Service en mode en ligne
- B. La réplication transactionnelle, Azure SQL Database étant l'abonné
- C. Log Replay Service (LRS)
- D. Le lien Managed Instance

### Q17
Des VM Azure hébergent une application de facturation. Exigences : RPO de **4 heures** au maximum, restauration de fichiers individuels, rétention d'un an, protection des VM Trusted Launch. Que recommandez-vous ?

- A. Azure Backup avec une stratégie **Enhanced** planifiée toutes les 4 heures
- B. Azure Backup avec une stratégie Standard quotidienne
- C. Azure Site Recovery vers une région secondaire
- D. Des instantanés de disques managés planifiés par un runbook Azure Automation

---

### Série oui/non A (Q18 à Q20)
> Ces questions font partie d'une série présentant le **même scénario**. Chaque question propose une solution. Une série peut avoir une, plusieurs ou aucune solution correcte. Une fois la réponse donnée, **vous ne pouvez pas revenir** à la question.

**Scénario.** Les 12 ingénieurs de l'équipe Ops ont aujourd'hui le rôle **Owner** permanent sur l'abonnement Prod. La sécurité exige : aucun privilège Owner permanent ; obtention du rôle **seulement en cas de besoin**, pour **4 heures maximum**, avec **justification** et **approbation** du responsable sécurité ; traçabilité des activations. Le tenant dispose de licences Microsoft Entra ID P2.

#### Q18
Solution : vous créez dans Microsoft Entra Privileged Identity Management (PIM) une attribution **éligible** du rôle Owner sur l'abonnement pour le groupe Ops, avec une durée d'activation maximale de 4 heures, justification obligatoire et approbation requise par le responsable sécurité.
La solution répond-elle à l'objectif ?
- A. Oui
- B. Non

#### Q19
Solution : vous créez un rôle personnalisé reprenant les actions d'Owner et vous ajoutez à l'attribution une **condition Azure ABAC** limitant l'accès aux heures ouvrées.
La solution répond-elle à l'objectif ?
- A. Oui
- B. Non

#### Q20
Solution : vous conservez les attributions Owner permanentes et créez une **révision d'accès** mensuelle du rôle Owner, avec suppression automatique des accès non confirmés.
La solution répond-elle à l'objectif ?
- A. Oui
- B. Non

---

### Q21
Un éditeur SaaS héberge **200 bases Azure SQL Database**, une par client. Chaque base a une faible utilisation moyenne et des pics imprévisibles qui ne surviennent pas au même moment. Vous devez **minimiser le coût** tout en absorbant les pics. Que recommandez-vous ?

- A. Un pool élastique Azure SQL Database
- B. 200 bases General Purpose serverless distinctes
- C. Une seule base Hyperscale avec un schéma par client
- D. Une instance Azure SQL Managed Instance Business Critical

### Q22
Votre entreprise compte 30 agences équipées de boîtiers SD-WAN, 2 000 télétravailleurs en VPN point à site et un circuit ExpressRoute au siège. Toutes les agences, les utilisateurs et les VNet de trois régions doivent communiquer entre eux (**transit any-to-any**) avec un **effort d'administration minimal**. Que recommandez-vous ?

- A. Une topologie hub-and-spoke avec peering de VNet et une passerelle VPN par région
- B. Azure Virtual WAN Standard
- C. Azure Virtual WAN Basic
- D. ExpressRoute Global Reach

### Q23
Les consultants d'un cabinet partenaire (qui utilise Microsoft Entra ID) doivent **demander eux-mêmes** l'accès à un ensemble de ressources (une équipe Teams, un site SharePoint et une application). Chaque demande doit être approuvée par un sponsor interne, l'accès doit **expirer après 90 jours**, et les comptes invités sans accès restant doivent être supprimés automatiquement. Que recommandez-vous ?

- A. Une révision d'accès trimestrielle des invités
- B. PIM pour les groupes
- C. B2B direct connect
- D. Un package d'accès de la gestion des droits d'utilisation (entitlement management) avec une organisation connectée

### Q24
Des données Blob critiques doivent survivre à la perte d'une **zone de disponibilité** sans interruption, et rester **lisibles depuis la région secondaire** pendant une panne régionale, sans attendre de basculement. Quelle redondance choisir ?

- A. ZRS
- B. RA-GZRS
- C. GRS
- D. LRS avec réplication d'objets

### Q25 — choisissez-en deux
Votre datacenter doit se connecter à Azure avec une bande passante de 1 Gbit/s, une latence prévisible et un trafic qui **ne transite pas par Internet**. Si ce lien principal tombe, un chemin de secours chiffré doit prendre le relais automatiquement. Quelles **deux** composantes recommandez-vous ?

- A. Une passerelle VPN point à site
- B. Un circuit ExpressRoute avec peering privé
- C. Une connexion VPN site à site coexistant avec la passerelle ExpressRoute, comme chemin de secours
- D. Azure Virtual WAN Basic
- E. ExpressRoute Global Reach

### Q26 — glisser-déposer
Associez chaque besoin de continuité à la solution la plus adaptée.

| # | Besoin |
|---|---|
| 1 | Application 3 tiers sur VM Azure : reprise dans une autre région, RPO de quelques minutes, RTO d'environ 1 h, plan de reprise orchestré |
| 2 | Azure SQL Database : basculement vers une autre région sans modifier la chaîne de connexion |
| 3 | Restaurer une base Azure SQL dans son état d'hier 14 h 05, juste avant un DELETE erroné |
| 4 | Conserver une sauvegarde mensuelle des bases Azure SQL pendant 7 ans pour l'audit |
| 5 | Survivre à la perte d'une zone de disponibilité sans perte de données pour Azure SQL Database |

| Lettre | Solution |
|---|---|
| A | Restauration à un point dans le temps (PITR) |
| B | Géo-restauration |
| C | Azure Site Recovery |
| D | Configuration redondante interzone (zone redundancy) |
| E | Groupe de basculement (failover group) |
| F | Rétention à long terme (LTR) |
| G | Azure Backup pour VM |

### Q27
Vous exposez 15 adresses IP publiques réparties dans 3 VNet. Exigences : accès à l'équipe **DDoS Rapid Response** pendant une attaque et **protection des coûts** (crédit en cas de montée en charge due à une attaque). Que recommandez-vous ?

- A. DDoS IP Protection sur chacune des 15 adresses
- B. La protection d'infrastructure DDoS incluse par défaut
- C. Un plan DDoS Network Protection associé aux 3 VNet
- D. Un WAF sur Application Gateway

### Q28 — glisser-déposer
Associez chaque besoin à la fonctionnalité Microsoft Entra adaptée.

| # | Besoin |
|---|---|
| 1 | Les administrateurs activent le rôle Global Administrator juste-à-temps pour 2 heures, avec approbation |
| 2 | Chaque trimestre, les managers recertifient les membres du groupe « Finance-Prod » ; les accès non confirmés sont retirés automatiquement |
| 3 | Des partenaires externes demandent un ensemble d'accès (Teams + SharePoint + application) avec approbation et expiration à 90 jours |
| 4 | Exiger un changement de mot de passe sécurisé quand les identifiants d'un utilisateur ont fuité |
| 5 | Désactiver automatiquement le compte et retirer les accès le dernier jour d'un employé, à partir de l'attribut de date de départ |

| Lettre | Fonctionnalité |
|---|---|
| A | Gestion des droits d'utilisation (entitlement management) |
| B | Privileged Identity Management (PIM) |
| C | Workflows de cycle de vie (Lifecycle Workflows) |
| D | Unités administratives |
| E | Révisions d'accès (access reviews) |
| F | Microsoft Entra ID Protection (stratégie basée sur le risque utilisateur) |

### Q29
Chaque nuit, vous devez copier des données d'un SQL Server et d'un serveur de fichiers **on-premises** (sans exposition Internet) vers ADLS Gen2, avec une orchestration **sans code** et une supervision centralisée. Que recommandez-vous ?

- A. Azure Logic Apps (Consumption)
- B. Des tâches AzCopy planifiées sur un serveur on-premises
- C. Azure Data Factory avec un runtime d'intégration auto-hébergé (self-hosted IR) on-premises
- D. Azure Stream Analytics

### Q30
Vous préparez la migration de 800 VM VMware. Vous devez identifier les **dépendances réseau** entre serveurs pour constituer des groupes de migration, **sans installer d'agent** sur les VM. Que recommandez-vous ?

- A. Azure Catalyst (anciennement Azure Migrate) avec l'appliance et l'analyse des dépendances sans agent
- B. Service Map avec l'agent Log Analytics
- C. Azure Site Recovery
- D. Data Migration Assistant

### Q31
Un niveau web sans état, hébergé sur des VM, doit survivre à la **perte d'un datacenter** de la région et viser un SLA de 99,99 % pour les VM. Que recommandez-vous ?

- A. Un groupe à haute disponibilité (availability set) de deux VM
- B. Une VM unique avec des disques SSD Premium
- C. Un groupe de placement de proximité
- D. Un Virtual Machine Scale Set (orchestration flexible) réparti sur trois zones de disponibilité, derrière un Load Balancer Standard

### Q32
Vous concevez une **nouvelle** application web qui doit stocker les sessions et mettre en cache les résultats de requêtes. Exigences : redondance de zone, authentification Microsoft Entra ID plutôt que clés d'accès, service pérenne. Que recommandez-vous ?

- A. Azure Cache for Redis Premium
- B. Azure CDN Standard from Microsoft (classic)
- C. Azure App Configuration
- D. Azure Managed Redis

### Q33
Une application métier utilise **FILESTREAM**, s'appuie sur **SQL Server Reporting Services (SSRS)** installé sur le même serveur et nécessite un agent de supervision tiers sur le système d'exploitation. Vous devez la migrer vers Azure **sans modifier le code**. Quelle cible recommandez-vous ?

- A. Azure SQL Database Hyperscale
- B. SQL Server sur une machine virtuelle Azure
- C. Azure SQL Managed Instance Business Critical
- D. Azure SQL Managed Instance General Purpose

### Q34
Des API sont consommées en Europe et en Amérique du Nord. Vous voulez **une seule instance** API Management avec des passerelles **dans les deux régions** (actif-actif), une injection dans un VNet en mode interne et la redondance de zone. Quel niveau choisir ?

- A. Premium (classique)
- B. Premium v2
- C. Standard v2
- D. Consumption

### Q35
Les comptes ayant un rôle d'administrateur Microsoft Entra doivent utiliser une **MFA résistante au phishing** (FIDO2, Windows Hello for Business, authentification par certificat). Les autres utilisateurs conservent les notifications push de Microsoft Authenticator. Que recommandez-vous ?

- A. Une stratégie d'accès conditionnel ciblant les rôles d'administrateur avec le contrôle « Exiger la force d'authentification : MFA résistante au phishing »
- B. Activer les paramètres de sécurité par défaut (security defaults)
- C. Activer la MFA par utilisateur pour les administrateurs
- D. Une stratégie ID Protection basée sur le risque de connexion exigeant la MFA

### Q36
Chaque nuit, vous devez exécuter 10 000 tâches de rendu indépendantes et redémarrables. Le délai est flexible, les interruptions sont acceptables et vous devez **minimiser le coût**. Que recommandez-vous ?

- A. Un pool de nœuds AKS dédié
- B. Azure App Service Premium avec mise à l'échelle automatique
- C. Azure Batch avec un pool de VM Spot
- D. Azure Container Instances en capacité dédiée

### Q37
Une application intranet sur des VM d'une seule région ne doit être accessible **que depuis le réseau on-premises** (via ExpressRoute) et les VNet. Elle doit router `/api/*` et `/portail/*` vers des pools différents, terminer TLS et appliquer les règles OWASP d'un WAF. Que recommandez-vous ?

- A. Azure Front Door Premium
- B. Un Load Balancer Standard interne
- C. Azure Traffic Manager
- D. Azure Application Gateway WAF v2 avec une adresse IP frontale privée

---

### Série oui/non B (Q38 à Q40)
> Ces questions font partie d'une série présentant le **même scénario**. Chaque question propose une solution. Une série peut avoir une, plusieurs ou aucune solution correcte. Une fois la réponse donnée, **vous ne pouvez pas revenir** à la question.

**Scénario.** La base Azure SQL Database « Orders » (Business Critical, redondante interzone) est hébergée en France Central. En cas de panne de **toute la région**, l'équipe doit pouvoir basculer elle-même vers North Europe avec un **RTO de quelques minutes**, une **perte de données de quelques secondes au plus**, et **sans modifier les chaînes de connexion** des applications.

#### Q38
Solution : vous configurez la **géo-réplication active** vers une base secondaire en North Europe et documentez une procédure de basculement forcé.
La solution répond-elle à l'objectif ?
- A. Oui
- B. Non

#### Q39
Solution : vous créez un **groupe de basculement** vers un serveur logique en North Europe, avec une stratégie de basculement gérée par le client ; les applications utilisent l'écouteur en lecture-écriture `<nom-du-groupe>.database.windows.net`.
La solution répond-elle à l'objectif ?
- A. Oui
- B. Non

#### Q40
Solution : vous conservez la redondance interzone, configurez un stockage de sauvegarde géo-redondant et prévoyez une **géo-restauration** vers North Europe en cas de sinistre.
La solution répond-elle à l'objectif ?
- A. Oui
- B. Non

---

### Étude de cas 1 — Fabrikam Logistique (Q41 à Q45)

**Présentation.** Fabrikam Logistique est un transporteur français de 2 500 salariés, siège à Lyon, 40 agences. L'entreprise migre son datacenter de Lyon vers Azure.

**Environnement existant**
- Une forêt Active Directory `fabrikam.local`, synchronisée avec Microsoft Entra ID par Entra Connect Sync (hachage de mot de passe). Licences Microsoft 365 E5 (Entra ID P2 incluse).
- **SuiviColis** : application web IIS sur Windows Server 2019, en **authentification Windows intégrée (Kerberos)**. Les chauffeurs et les partenaires y accèdent à distance via un VPN SSL que l'entreprise veut supprimer.
- **FABDB** : SQL Server 2016, 4 bases (1,2 To au total). Les procédures stockées utilisent des **requêtes inter-bases** (noms en trois parties) et 35 **travaux SQL Server Agent**. Pas de FILESTREAM ni de CLR.
- **TransERP** : 6 VM Windows (application et middleware), à réhéberger telles quelles sur des VM Azure en France Central.
- Lien site à site VPN de 500 Mbit/s entre Lyon et Azure.

**Exigences métier**
- Résidence des données : toutes les ressources restent en France (France Central en primaire, France South pour la reprise ; l'accès à France South est accordé à l'abonnement).
- Minimiser l'effort d'administration ; privilégier le PaaS quand il est compatible.
- Supprimer le VPN SSL de SuiviColis d'ici le 2e trimestre.
- Coupure de FABDB à la bascule de migration : 15 minutes au plus.

**Exigences techniques**
- SuiviColis : accès distant sans VPN, MFA imposée par l'accès conditionnel, **aucun port entrant** ouvert sur le pare-feu, code de l'application inchangé.
- FABDB : conserver les travaux SQL Agent et les requêtes inter-bases sans réécriture.
- TransERP (après migration sur VM Azure) : **RPO 15 min, RTO 4 h**, reprise en France South, tests de reprise réguliers sans impact sur la production.
- Gouvernance : tous les abonnements actuels et futurs sont rangés sous le groupe d'administration « Fabrikam ». Il faut **interdire** tout déploiement hors France Central et France South, **exiger** le tag `CostCenter`, disposer d'un tableau de conformité et **minimiser le nombre d'affectations** à maintenir.

#### Q41
Quelle cible recommandez-vous pour FABDB ?
- A. Azure SQL Database (bases uniques) General Purpose, avec des travaux élastiques
- B. Azure SQL Managed Instance General Purpose
- C. SQL Server sur des VM Azure
- D. Azure SQL Database Hyperscale

#### Q42
Quelle méthode de migration recommandez-vous pour FABDB, compte tenu de la cible choisie et de la fenêtre de coupure ?
- A. Azure Database Migration Service en mode hors ligne
- B. Export BACPAC puis import
- C. Azure Database Migration Service (Azure portal) en mode **en ligne** vers la cible choisie
- D. Azure Data Box

#### Q43
Que recommandez-vous pour l'accès distant à SuiviColis ?
- A. Le proxy d'application Microsoft Entra avec un connecteur de réseau privé on-premises et la délégation Kerberos contrainte (KCD)
- B. Une passerelle VPN point à site avec authentification Microsoft Entra
- C. Azure Front Door Premium avec une origine on-premises
- D. Microsoft Entra Domain Services

#### Q44
Que recommandez-vous pour la reprise après sinistre de TransERP ?
- A. Azure Backup (stratégie Enhanced) avec restauration interrégion
- B. Un groupe de basculement Azure SQL
- C. Un Virtual Machine Scale Set réparti sur des zones de disponibilité
- D. Azure Site Recovery de France Central vers France South, avec un plan de reprise et des tests de basculement

#### Q45
Que recommandez-vous pour les exigences de gouvernance ?
- A. Un rôle RBAC personnalisé dans chaque abonnement, sans l'action d'écriture hors des régions autorisées
- B. Une initiative Azure Policy (emplacements autorisés + tag obligatoire, effet Deny) affectée au groupe d'administration « Fabrikam »
- C. Des verrous de ressource ReadOnly sur chaque abonnement
- D. Des affectations Azure Policy individuelles sur chaque groupe de ressources

---

### Étude de cas 2 — VitaCare (Q46 à Q50)

**Présentation.** VitaCare édite une plateforme SaaS de télésuivi de patients (application mobile et web) utilisée par 1,2 million de patients au Canada et en Europe. 200 000 dispositifs médicaux connectés envoient des mesures.

**Environnement existant**
- Tout est dans Azure, en Canada Central uniquement.
- API sur App Service ; données patients dans **Azure Cosmos DB for NoSQL** (une seule région).
- Les patients se connectent avec un identifiant et un mot de passe stockés dans une table maison.
- La télémétrie arrive en HTTPS sur l'API, qui sature aux heures de pointe. Le pipeline Spark des data engineers consomme via l'**API Kafka**.
- Les documents médicaux (PDF, imagerie) sont dans un compte Blob Storage (niveau Hot) : 400 To, +20 To par mois.

**Exigences métier**
- Ouvrir la région West Europe en **actif-actif** avec Canada Central.
- Remplacer le magasin de mots de passe maison par un service d'identité managé, en **minimisant le développement et l'administration**.
- Minimiser les coûts de stockage.

**Exigences techniques**
- Identité patients : inscription en libre-service, connexion avec Google ou Facebook ou e-mail et mot de passe, MFA par code à usage unique envoyé par e-mail ; annuaire **séparé** de celui des employés.
- Cosmos DB multirégion : un patient doit **toujours relire immédiatement ses propres écritures** (journal de traitement) ; pour le reste, latence et coût en RU les plus faibles possibles ; pas besoin de linéarisabilité globale.
- Télémétrie : jusqu'à **2 millions d'événements/s** en pointe, ordre conservé par dispositif, **rejeu sur 3 jours**, compatibilité avec les consommateurs Kafka existants.
- Point d'entrée global unique en HTTPS avec **WAF** et règles gérées ; les origines (App Service dans les deux régions) **ne doivent pas être accessibles publiquement**.
- Documents médicaux : accès fréquents pendant 30 jours, rares ensuite ; après 180 jours, une réhydratation de plusieurs heures est acceptable ; conservation **10 ans non modifiable** (WORM réglementaire).

#### Q46
Quelle solution d'identité recommandez-vous pour les patients ?
- A. Un nouveau tenant Azure AD B2C
- B. La collaboration B2B dans le tenant des employés
- C. Microsoft Entra External ID dans un tenant en configuration externe
- D. Microsoft Entra Domain Services

#### Q47
Quel niveau de cohérence par défaut configurez-vous sur le compte Cosmos DB ?
- A. Eventual
- B. Strong
- C. Bounded staleness
- D. Session

#### Q48
Quel service recommandez-vous pour ingérer la télémétrie ?
- A. Azure Event Hubs
- B. Azure Service Bus Premium (topics)
- C. Azure Event Grid
- D. Files d'attente Azure Storage

#### Q49
Quel point d'entrée recommandez-vous ?
- A. Azure Traffic Manager avec une Application Gateway WAF v2 par région
- B. Azure Front Door Premium avec WAF et origines connectées par Private Link
- C. Azure Front Door Standard avec des règles WAF personnalisées
- D. Un Global load balancer (ex-cross-region Load Balancer)

#### Q50 — choisissez-en deux
Quelles **deux** actions recommandez-vous pour les documents médicaux ?
- A. Une règle de gestion du cycle de vie : Hot → Cool à 30 jours → Archive à 180 jours
- B. Migrer les documents vers Azure Files Premium
- C. Une stratégie d'immuabilité avec rétention limitée dans le temps de 10 ans, verrouillée
- D. Une conservation légale (legal hold) sur le conteneur
- E. La réplication d'objets vers un second compte en West Europe

---

### Questions complémentaires (Q51 à Q54)
> Ajoutées pour couvrir quatre objectifs du guide absents des 50 premières questions (performance réseau, configuration applicative, déploiement automatisé, CAF). Énoncés en anglais, comme à l'examen passé en anglais.

### Q51
A trading application runs on Azure VMs in a single region. A front-end tier (D-series VMs) calls a back-end tier (M-series VMs) hundreds of times per transaction. You need to **minimize network latency and jitter** between the two tiers and reduce the CPU used by networking on the VMs. Resiliency to a datacenter failure is handled by a separate DR region. What should you recommend?

- A. Deploy each tier across three availability zones behind a zone-redundant Standard Load Balancer
- B. Deploy both tiers in the same proximity placement group in a single availability zone, and enable accelerated networking on all the VMs
- C. Place Azure Front Door between the front-end and back-end tiers
- D. Connect the two tiers through an ExpressRoute circuit with FastPath enabled

### Q52
Twelve microservices hosted on Azure App Service and Azure Container Apps share about 200 settings, with different values for the dev, test, and prod environments. Requirements: changes must be picked up **without redeploying** the apps; a new checkout feature must be enabled **for 10 % of users first**, then for everyone, without a new release; the database password must **not** be stored in clear text in the configuration service; you must **minimize administrative effort**. What should you recommend?

- A. App settings on each app, with deployment slot settings for each environment
- B. Azure Key Vault Premium to store all the settings, feature flags, and the password
- C. Azure App Configuration with labels per environment, a feature flag with a Targeting filter, and a Key Vault reference for the password, read by the apps' managed identities
- D. A JSON configuration file in Azure Blob Storage, read by each app at startup

### Q53
A platform team must deploy the same baseline (hub virtual network peering, Key Vault, Log Analytics workspace, diagnostic settings) to every new subscription from a versioned template shared with other teams through Azure RBAC. Requirements: the baseline resources are managed **as a single unit**; application teams, **including subscription Owners**, must not be able to delete them; resources removed from the template must be **deleted automatically** at the next deployment; the solution must remain supported after 2027. What should you recommend?

- A. A Bicep deployment stack at subscription scope with deny settings set to denyDelete and actionOnUnmanage set to delete resources, deploying a template spec
- B. Azure Blueprints assignments at the management group
- C. ARM template deployments in Complete mode, followed by CanNotDelete resource locks
- D. Azure Deployment Environments with an environment definition per subscription

### Q54
Contoso is migrating an ASP.NET line-of-business application that runs on IIS (Windows Server 2016 VMs) with a SQL Server 2016 database. Requirements: stop patching operating systems and SQL Server; finish the migration within three months; only configuration changes (connection strings, app settings) are allowed in the code; no redesign of the architecture. According to the Cloud Adoption Framework, which migration strategy should you recommend?

- A. Rehost
- B. Replatform
- C. Refactor
- D. Rebuild

---

## Corrigé

| Q | Réponse | Domaine | Contrainte clé | Compétence du guide (courte) |
|---|---|---|---|---|
| 1 | C | Identité, gouvernance, monitoring | Streaming quasi temps réel vers un SIEM tiers | Routage des logs |
| 2 | B | Stockage de données | Coût minimal, usage intermittent | Tier de service et de calcul |
| 3 | D | Infrastructure | Effort d'exploitation minimal, scale to zero | Solution à base de conteneurs |
| 4 | A | Identité, gouvernance, monitoring | Forêts déconnectées, infra minimale | Gestion des identités (hybride) |
| 5 | B | Continuité d'activité | Calcul de SLA (série + parallèle) | HA du compute |
| 6 | C | Stockage de données | 60 To, restauration rapide, réplicas | Tier de service et de calcul |
| 7 | 1-C, 2-E, 3-F, 4-B, 5-A | Infrastructure | Type de message / événement | Messagerie et architecture événementielle |
| 8 | B | Identité, gouvernance, monitoring | Effort minimal, identité réutilisable | Autorisation sur les ressources Azure |
| 9 | C | Infrastructure | Délai de 3 semaines | Migration de données non structurées |
| 10 | D | Stockage de données | DBA sans accès au clair | Protection des données relationnelles |
| 11 | C | Identité, gouvernance, monitoring | FIPS 140-3 niv. 3 + secrets/certificats, coût | Secrets, certificats et clés |
| 12 | A, D | Continuité d'activité | Coût et effort minimaux, 14 jours | Sauvegarde des données non structurées |
| 13 | A | Infrastructure | Inspection TLS + IDPS | Sécurité réseau |
| 14 | 1-C, 2-D, 3-F, 4-B, 5-E | Stockage de données | Type de données et coût | Stockage semi-structuré et non structuré |
| 15 | D | Identité, gouvernance, monitoring | Filtrage à la collecte, hybride | Solution de journalisation |
| 16 | B | Infrastructure | Migration en ligne vers SQL Database | Migration des bases de données |
| 17 | A | Continuité d'activité | RPO 4 h, Trusted Launch | Sauvegarde du compute |
| 18 | A (Oui) | Identité, gouvernance, monitoring | Juste-à-temps, approbation | Autorisation (PIM) |
| 19 | B (Non) | Identité, gouvernance, monitoring | Juste-à-temps, approbation | Autorisation (RBAC/ABAC) |
| 20 | B (Non) | Identité, gouvernance, monitoring | Aucun privilège permanent | Gouvernance des identités |
| 21 | A | Stockage de données | Coût, pics décalés multi-bases | Scalabilité des bases |
| 22 | B | Infrastructure | Transit any-to-any, effort minimal | Connectivité on-premises |
| 23 | D | Identité, gouvernance, monitoring | Libre-service, expiration, invités | Gouvernance des identités |
| 24 | B | Stockage de données | Zone + lecture secondaire | Protection et durabilité |
| 25 | B, C | Infrastructure | Lien privé + secours chiffré | Connectivité on-premises |
| 26 | 1-C, 2-E, 3-A, 4-F, 5-D | Continuité d'activité | RPO/RTO par scénario | Sauvegarde et reprise des bases |
| 27 | C | Infrastructure | DDoS Rapid Response + protection des coûts | Sécurité réseau |
| 28 | 1-B, 2-E, 3-A, 4-F, 5-C | Identité, gouvernance, monitoring | Bon outil par besoin | Gouvernance des identités |
| 29 | C | Stockage de données | Sources on-premises privées, sans code | Intégration de données |
| 30 | A | Infrastructure | Sans agent | Évaluer les serveurs pour la migration |
| 31 | D | Continuité d'activité | Perte d'un datacenter, 99,99 % | HA du compute |
| 32 | D | Infrastructure | Nouvelle conception, service pérenne | Cache applicatif |
| 33 | B | Stockage de données | FILESTREAM + SSRS + accès OS | Stockage relationnel |
| 34 | A | Infrastructure | Multirégion + VNet + zones | Intégration d'API |
| 35 | A | Identité, gouvernance, monitoring | MFA résistante au phishing ciblée | Authentification |
| 36 | C | Infrastructure | Coût minimal, interruptions acceptées | Traitement batch |
| 37 | D | Infrastructure | Privé, L7, WAF, une région | Répartition de charge |
| 38 | B (Non) | Continuité d'activité | Chaîne de connexion inchangée | HA/DR du relationnel |
| 39 | A (Oui) | Continuité d'activité | Chaîne de connexion inchangée, RTO court | HA/DR du relationnel |
| 40 | B (Non) | Continuité d'activité | RTO de quelques minutes | Sauvegarde et reprise des bases |
| 41 | B | Stockage de données | SQL Agent + requêtes inter-bases, PaaS | Stockage relationnel |
| 42 | C | Infrastructure | Coupure ≤ 15 min | Migration des bases de données |
| 43 | A | Identité, gouvernance, monitoring | Pas de VPN ni de port entrant, IWA | Accès aux ressources on-premises |
| 44 | D | Continuité d'activité | RPO 15 min, RTO 4 h, tests | Reprise Azure et hybride |
| 45 | B | Identité, gouvernance, monitoring | Résidence, tag, minimum d'affectations | Conformité et structure de gouvernance |
| 46 | C | Identité, gouvernance, monitoring | Identité client, nouveau déploiement | Gestion des identités |
| 47 | D | Stockage de données | Lire ses écritures, latence/coût faibles | Stockage semi-structuré |
| 48 | A | Infrastructure | Débit massif, rejeu, Kafka | Architecture événementielle |
| 49 | B | Infrastructure | Global + WAF géré + origines privées | Répartition de charge |
| 50 | A, C | Stockage de données | Coût + WORM 10 ans | Équilibre fonctionnalités, performance, coût |
| 51 | B | Infrastructure | Latence minimale entre VMs | Performance réseau |
| 52 | C | Infrastructure | Config partagée, sans redéploiement, flag progressif | Configuration applicative |
| 53 | A | Infrastructure | Unité gérée, suppression bloquée même pour Owner, nettoyage | Déploiement automatisé |
| 54 | B | Infrastructure | Plus de patching, code inchangé, 3 mois | Migration selon le CAF |

---

## Explications

### Q1 — C
Contrainte : streaming quasi temps réel vers un système tiers. Event Hubs est la destination des paramètres de diagnostic prévue pour diffuser les logs vers un SIEM non-Microsoft. Le stockage sert à l'archivage et à l'audit (pas au streaming). Log Analytics sert à l'analyse dans Azure (Sentinel, KQL), pas à l'alimentation d'un SIEM tiers. Les classeurs ne sont qu'une visualisation, pas une destination.
https://learn.microsoft.com/en-us/azure/azure-monitor/data-collection/diagnostic-settings

### Q2 — B
Contrainte : coût minimal pour un usage intermittent. Le calcul serverless General Purpose est facturé à la seconde et, quand la base est en pause, seul le stockage est facturé. Business Critical ne prend pas en charge le serverless (et coûte le plus cher). Les options provisionnées facturent le calcul en continu. Hyperscale serverless existe, mais sa mise en pause automatique est encore en préversion et le niveau est surdimensionné ici.
https://learn.microsoft.com/en-us/azure/azure-sql/database/serverless-tier-overview

### Q3 — D
Contrainte : effort d'exploitation minimal, sans API Kubernetes. Container Apps est serverless, s'appuie sur KEDA (mise à l'échelle sur file Service Bus, jusqu'à zéro) et Dapr, sans cluster à gérer. AKS se justifie quand il faut l'API Kubernetes et le contrôle du cluster. ACI est une brique de bas niveau sans mise à l'échelle ni découverte de services. App Service vise les applications web, pas des microservices pilotés par événements avec scale to zero.
https://learn.microsoft.com/en-us/azure/container-apps/compare-options

### Q4 — A
Contrainte : forêts déconnectées et infrastructure minimale. Cloud Sync gère nativement plusieurs forêts déconnectées avec des agents légers (pas de serveur de synchronisation lourd), et le hachage de mot de passe permet l'authentification cloud même si les DC sont tombés. B : plusieurs serveurs Connect Sync actifs vers un même tenant ne sont pas pris en charge, et la PTA dépend des DC on-premises. C : AD FS dépend lui aussi de l'on-premises et ajoute de l'infrastructure. D : Entra Domain Services fournit un domaine managé dans Azure, ce n'est pas un outil de synchronisation.
https://learn.microsoft.com/en-us/entra/identity/hybrid/cloud-sync/what-is-cloud-sync

### Q5 — B
Calcul : les composants en série se multiplient ; les composants redondants se combinent par 1 − (1 − a)². App Service sur 2 régions : 1 − 0,0005² = 99,999975 %. Total : 0,9999 × 0,99999975 × 0,9999 ≈ **99,98 %**. 99,93 % correspond au calcul sans la seconde région. On ne dépasse pas 99,99 %, car la base SQL unique reste un point de défaillance unique.
https://learn.microsoft.com/en-us/azure/well-architected/reliability/metrics

### Q6 — C
Contrainte : taille (60 To) et restauration rapide. Hyperscale monte jusqu'à 128 To, ses sauvegardes reposent sur des instantanés (restauration rapide quelle que soit la taille) et il offre des réplicas HA et nommés en lecture. Business Critical et General Purpose sont limités à 4 To pour une base unique. SQL Managed Instance plafonne à 16 To (32 To en General Purpose nouvelle génération).
https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tier-hyperscale

### Q7 — 1-C, 2-E, 3-F, 4-B, 5-A
Event Grid sert à la réaction à des événements discrets en push (BlobCreated). Event Hubs sert au streaming à très haut débit, avec rétention et rejeu, et expose un point de terminaison Kafka. Les files Service Bus avec sessions garantissent le FIFO par clé, la détection des doublons et les transactions. Les files Storage acceptent un backlog > 80 Go au coût le plus bas. Les topics Service Bus font du publish/subscribe durable, avec un filtre par abonnement. Azure Relay expose des services on-premises : hors sujet.
https://learn.microsoft.com/en-us/azure/service-bus-messaging/compare-messaging-services

### Q8 — B
Contrainte : effort minimal et autorisations qui survivent aux recréations. Une identité managée affectée par l'utilisateur est une ressource indépendante, partageable entre les 20 applications, avec une seule série d'attributions de rôles. L'identité affectée par le système disparaît avec l'application (attributions à refaire, et ×20). Le principal de service avec secret et les SAS violent l'exigence « aucun secret ».
https://learn.microsoft.com/en-us/entra/identity/managed-identities-azure-resources/overview

### Q9 — C
Calcul : 200 To × 8 = 1,6 × 10¹⁵ bits ; débit utile 400 Mbit/s → 4 × 10⁶ s ≈ **46 jours** > 21 jours. AzCopy est donc exclu. Data Box est recommandé au-delà de 40 To avec une connectivité limitée ; un appareil nouvelle génération de 525 To (ou deux de 120 To) suffit. Data Box Disk vise de plus petits volumes. Data Box Heavy est retiré et ne peut plus être commandé.
https://learn.microsoft.com/en-us/azure/databox/data-box-overview

### Q10 — D
Contrainte : même les administrateurs ne voient pas le clair. Always Encrypted chiffre côté client ; les clés ne sont jamais exposées au moteur. TDE chiffre au repos, mais le moteur (donc le DBA) lit les données en clair. Le masquage dynamique est contournable par les utilisateurs privilégiés (UNMASK) et ne chiffre rien. RLS filtre des lignes, pas des colonnes.
https://learn.microsoft.com/en-us/sql/relational-databases/security/encryption/always-encrypted-database-engine

### Q11 — C
Contrainte : HSM FIPS 140-3 niveau 3, secrets **et** certificats, coût minimal. Key Vault Premium propose des clés protégées par HSM (FIPS 140-3 niveau 3 sur la plateforme HSM 2) et stocke secrets et certificats. Standard : logiciel uniquement (FIPS 140-2 niveau 1). Managed HSM : tenant unique et souveraineté des clés, mais **clés uniquement** (pas de secrets ni de certificats), et plus cher. Cloud HSM : modèle IaaS (PKCS#11), sans intégration aux CMK des services PaaS.
https://learn.microsoft.com/en-us/azure/security/fundamentals/key-management-choose

### Q12 — A, D
La suppression réversible des blobs restaure les blobs supprimés pendant la période de rétention. Le versioning conserve l'état précédent d'un blob écrasé. Les deux restent dans le compte, sans coffre. La suppression réversible des conteneurs ne protège que les conteneurs. GRS réplique aussi les suppressions. L'immuabilité bloque les modifications légitimes et ne sert pas à restaurer une erreur.
https://learn.microsoft.com/en-us/azure/storage/blobs/data-protection-overview

### Q13 — A
Contrainte : inspection TLS sortante et IDPS. Seul Firewall Premium fait l'inspection TLS (proxy de transfert), l'IDPS managé et le filtrage d'URL complet. Standard offre le renseignement sur les menaces et les catégories web, mais ni TLS ni IDPS. Basic est limité à 250 Mbit/s et à des fonctions de base. Les NSG filtrent en couches 3-4 sans inspection.
https://learn.microsoft.com/en-us/azure/firewall/choose-firewall-sku

### Q14 — 1-C, 2-D, 3-F, 4-B, 5-E
Azure Files (avec File Sync pour le cache en agence) correspond aux partages SMB migrés tels quels. ADLS Gen2 (espace de noms hiérarchique, ACL POSIX) est le stockage du data lake. Cosmos DB for NoSQL apporte la distribution mondiale et les écritures multi-régions. Le niveau Archive est le moins cher pour des données lues rarement, avec réhydratation en heures. Table Storage stocke des entités clé/attributs à très bas coût sans distribution mondiale. Azure SQL Database est relationnel : surdimensionné et inadapté ici.
https://learn.microsoft.com/en-us/azure/architecture/guide/technology-choices/data-stores-getting-started

### Q15 — D
Contrainte : filtrage à la collecte, Azure et on-premises. Azure Monitor Agent avec des DCR permet de cibler les événements et compteurs (et d'appliquer des transformations) ; les serveurs on-premises passent par Azure Arc. L'agent Log Analytics (MMA) est retiré depuis août 2024. L'extension WAD n'alimente pas Log Analytics de manière filtrée. Les paramètres de diagnostic d'une VM ne collectent pas les journaux du système invité.
https://learn.microsoft.com/en-us/azure/azure-monitor/agents/azure-monitor-agent-overview

### Q16 — B
Piège classique : DMS ne fait que du **hors ligne** vers Azure SQL Database (le mode en ligne existe vers SQL Managed Instance et SQL Server sur VM). La méthode en ligne documentée vers SQL Database est la réplication transactionnelle, SQL Database étant abonné. LRS et le lien Managed Instance ciblent uniquement SQL Managed Instance.
https://learn.microsoft.com/en-us/azure/azure-sql/database/features-comparison

### Q17 — A
Contrainte : RPO de 4 h et VM Trusted Launch. La stratégie Enhanced permet des sauvegardes toutes les 4 h (RPO minimal de 4 h), prend en charge Trusted Launch et la restauration de fichiers, avec rétention longue en coffre. La stratégie Standard ne fait qu'une sauvegarde par jour. Site Recovery est une solution de reprise (réplication), pas de sauvegarde avec rétention d'un an. Les instantanés scriptés ajoutent de l'effort, sans catalogue ni rétention gérée.
https://learn.microsoft.com/en-us/azure/backup/backup-azure-vms-enhanced-policy

### Q18 — Oui
Une attribution éligible PIM sur une ressource Azure donne exactement l'accès juste-à-temps, avec durée maximale, justification, approbation et journal d'audit. Aucun privilège n'est permanent.
https://learn.microsoft.com/en-us/entra/id-governance/privileged-identity-management/pim-configure

### Q19 — Non
Les conditions Azure ABAC ne s'appliquent qu'à certaines actions de données (Blob et Queue Storage) et filtrent un accès ; elles n'apportent ni activation juste-à-temps, ni approbation, ni justification. Le rôle reste attribué en permanence.
https://learn.microsoft.com/en-us/azure/role-based-access-control/conditions-overview

### Q20 — Non
Une révision d'accès recertifie des accès périodiquement, mais le privilège Owner reste permanent entre deux révisions, sans approbation au moment de l'usage. Révision d'accès ≠ juste-à-temps.
https://learn.microsoft.com/en-us/entra/id-governance/access-reviews-overview

### Q21 — A
Contrainte : coût et nombreuses bases aux pics décalés. Le pool élastique mutualise les ressources entre bases à usage faible et imprévisible ; c'est le cas d'école. La documentation recommande le provisionné en pool plutôt que le serverless pour plusieurs bases consolidables. Une base Hyperscale unique casse l'isolation par client et impose de refondre le schéma. SQL Managed Instance Business Critical est surdimensionnée.
https://learn.microsoft.com/en-us/azure/azure-sql/database/elastic-pool-overview

### Q22 — B
Contrainte : transit any-to-any (SD-WAN, P2S, ExpressRoute, VNet) avec effort minimal. Virtual WAN Standard fournit des hubs managés maillés, le routage de transit VNet-à-VNet et le transit VPN-ExpressRoute. Virtual WAN Basic ne gère que le VPN site à site. Un hub-and-spoke manuel demande des NVA ou Route Server et beaucoup d'administration. Global Reach relie des sites ExpressRoute entre eux uniquement.
https://learn.microsoft.com/en-us/azure/virtual-wan/virtual-wan-about

### Q23 — D
Contrainte : demande en libre-service par des externes, approbation, expiration, nettoyage des invités. Le package d'accès avec une organisation connectée regroupe Teams, SharePoint et l'application, gère l'approbation par le sponsor, l'expiration et la suppression automatique des invités sans accès restant. Une révision d'accès recertifie mais ne gère pas la demande. PIM pour les groupes sert à l'élévation juste-à-temps. B2B direct connect ne concerne que les canaux partagés Teams.
https://learn.microsoft.com/en-us/entra/id-governance/entitlement-management-external-users

### Q24 — B
Contrainte : résistance à une panne de zone **et** lecture secondaire sans basculement. RA-GZRS combine ZRS dans la région primaire et une copie géographique lisible. ZRS ne protège pas d'une panne régionale. GRS n'offre pas de lecture sans basculement et reste LRS dans la région primaire. La réplication d'objets est asynchrone, au niveau des blobs, sans garantie de zone.
https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy

### Q25 — B, C
ExpressRoute (peering privé) apporte une connexion privée, hors Internet, à bande passante et latence prévisibles. Un VPN site à site coexistant constitue le chemin de secours chiffré documenté, utilisé seulement si le circuit tombe. P2S sert aux utilisateurs individuels. Virtual WAN Basic ne prend pas en charge ExpressRoute. Global Reach relie des sites on-premises entre eux via ExpressRoute.
https://learn.microsoft.com/en-us/azure/expressroute/expressroute-howto-coexist-resource-manager

### Q26 — 1-C, 2-E, 3-A, 4-F, 5-D
Site Recovery réplique les VM entre régions (points de récupération toutes les 5 min, SLA de RTO de 1 h, plans de reprise). Le groupe de basculement fournit des écouteurs dont le nom ne change pas. La PITR restaure dans la fenêtre de 1 à 35 jours. La LTR conserve des sauvegardes jusqu'à 10 ans. La redondance interzone offre un RPO de 0 et un RTO < 30 s en cas de perte de zone. La géo-restauration (RPO/RTO en minutes ou heures) et Azure Backup pour VM ne répondent à aucun de ces besoins aussi bien.
https://learn.microsoft.com/en-us/azure/azure-sql/database/business-continuity-high-availability-disaster-recover-hadr-overview

### Q27 — C
Contrainte : DDoS Rapid Response et protection des coûts. Seul DDoS Network Protection inclut l'accès à l'équipe DRR, la protection des coûts et la remise sur le WAF ; il est facturé par tranche de 100 IP et protège les VNet associés. DDoS IP Protection, facturée par IP, n'offre ni DRR ni protection des coûts. La protection d'infrastructure par défaut n'est ni ajustée ni assortie de ces garanties. Le WAF protège en couche 7, pas contre les attaques volumétriques L3/L4.
https://learn.microsoft.com/en-us/azure/ddos-protection/ddos-protection-sku-comparison

### Q28 — 1-B, 2-E, 3-A, 4-F, 5-C
PIM sert à l'élévation juste-à-temps avec approbation. Les révisions d'accès servent à la recertification périodique avec application automatique. L'entitlement management fournit des packages d'accès en libre-service pour les externes, avec expiration. ID Protection détecte les identifiants divulgués et sa stratégie de risque utilisateur impose un changement de mot de passe. Les workflows de cycle de vie automatisent les départs (leaver) à partir de la date de départ. Les unités administratives délèguent l'administration : hors sujet.
https://learn.microsoft.com/en-us/entra/id-governance/identity-governance-overview

### Q29 — C
Contrainte : sources on-premises non exposées, orchestration sans code. Le runtime d'intégration auto-hébergé permet à Data Factory d'atteindre les réseaux privés par une connexion sortante, et les pipelines sont sans code avec supervision intégrée. Logic Apps n'est pas fait pour des copies de données en volume. AzCopy ne gère ni SQL Server ni l'orchestration centralisée. Stream Analytics traite des flux, pas des copies par lot.
https://learn.microsoft.com/en-us/azure/data-factory/create-self-hosted-integration-runtime

### Q30 — A
Contrainte : aucun agent. L'analyse des dépendances sans agent d'Azure Catalyst (nouveau nom d'Azure Migrate) est disponible en GA pour VMware, Hyper-V, les serveurs physiques et les autres clouds ; c'est l'approche recommandée. L'analyse avec agent (Service Map/MMA) ne permet plus d'intégrer de nouveaux serveurs. Site Recovery réplique des VM sans évaluer les dépendances. DMA évalue la compatibilité SQL.
https://learn.microsoft.com/en-us/azure/migrate/concepts-dependency-visualization

### Q31 — D
Contrainte : perte d'un datacenter, SLA de 99,99 %. Des instances réparties sur plusieurs zones de disponibilité (VMSS flexible) derrière un Load Balancer Standard redondant interzone donnent un SLA de 99,99 %. Un groupe à haute disponibilité protège seulement contre les pannes de rack dans un même datacenter (99,95 %). Une VM unique offre au mieux 99,9 %. Un groupe de placement de proximité **rapproche** les VM pour réduire la latence, à l'inverse du besoin.
https://learn.microsoft.com/en-us/azure/reliability/reliability-virtual-machine-scale-sets

### Q32 — D
Contrainte : nouvelle conception, redondance de zone, Entra ID. Azure Managed Redis est redondant interzone par défaut et conçu pour l'authentification Entra ID. Azure Cache for Redis (Basic, Standard et Premium) sera retiré le 30 septembre 2028 et ne doit plus être choisi pour une nouvelle conception. Le CDN classique est retiré le 30 septembre 2027 (avant la date de l'examen) et ne stocke pas de sessions. App Configuration gère la configuration, pas le cache.
https://learn.microsoft.com/en-us/azure/redis/overview

### Q33 — B
Contrainte : FILESTREAM, SSRS sur le même serveur, accès au système d'exploitation. SQL Managed Instance et SQL Database ne prennent en charge ni FILESTREAM ni SSRS en tant que service, et ne donnent pas accès à l'OS. Seul SQL Server sur une VM Azure garantit la compatibilité complète avec accès à l'OS.
https://learn.microsoft.com/en-us/azure/azure-sql/database/features-comparison

### Q34 — A
Piège : seul le niveau **Premium (classique)** offre le déploiement multirégion, avec en plus l'injection dans un VNet et les zones de disponibilité. Premium v2 propose l'injection VNet et les zones, mais **pas** le multirégion. Standard v2 n'offre que l'intégration sortante avec des backends en VNet. Consumption n'a ni VNet ni zones.
https://learn.microsoft.com/en-us/azure/api-management/api-management-features

### Q35 — A
Contrainte : méthodes résistantes au phishing, ciblage précis. La force d'authentification intégrée « MFA résistante au phishing » (FIDO2, Windows Hello for Business, authentification par certificat multifacteur) dans une stratégie d'accès conditionnel ciblant les rôles d'administrateur répond exactement au besoin. Les paramètres de sécurité par défaut et la MFA par utilisateur ne permettent pas d'exiger une méthode précise. Une stratégie de risque de connexion n'agit que sur les connexions à risque.
https://learn.microsoft.com/en-us/entra/identity/authentication/concept-authentication-strengths

### Q36 — C
Contrainte : coût minimal, tâches indépendantes et interruptibles. Azure Batch planifie les tâches et les remet automatiquement en file en cas de préemption ; les VM Spot sont fortement remisées (sans SLA). AKS et App Service demandent plus d'ingénierie et coûtent plus cher en capacité dédiée. ACI dédiée n'offre ni ordonnancement de tâches ni tarif Spot.
https://learn.microsoft.com/en-us/azure/batch/batch-spot-vms

### Q37 — D
Contrainte : application privée, régionale, en couche 7, avec WAF. Application Gateway WAF v2 avec une IP frontale privée fournit le routage par chemin, la terminaison TLS et les règles OWASP, à l'intérieur du VNet. Front Door est global et exposé sur Internet. Le Load Balancer interne fonctionne en couche 4 (ni chemins, ni WAF). Traffic Manager est un répartiteur DNS global, sans couche 7.
https://learn.microsoft.com/en-us/azure/architecture/guide/technology-choices/load-balancing-overview

### Q38 — Non
La géo-réplication active offre un RPO de quelques secondes, mais la base secondaire a un **autre nom de serveur** : les chaînes de connexion doivent changer après le basculement.
https://learn.microsoft.com/en-us/azure/azure-sql/database/business-continuity-high-availability-disaster-recover-hadr-overview

### Q39 — Oui
Le groupe de basculement fournit des écouteurs en lecture-écriture et en lecture seule dont le nom ne change pas ; seul l'enregistrement DNS est mis à jour (TTL de 30 s). Le basculement géré par le client (recommandé) donne un RTO typique < 60 s, avec une perte de données limitée au retard de réplication asynchrone.
https://learn.microsoft.com/en-us/azure/azure-sql/database/failover-group-sql-db

### Q40 — Non
La redondance interzone ne protège pas d'une panne régionale. La géo-restauration crée une nouvelle base (nouveau nom de serveur) avec un RPO et un RTO de l'ordre de minutes à heures : ni le RTO ni la chaîne de connexion ne sont respectés.
https://learn.microsoft.com/en-us/azure/azure-sql/database/business-continuity-high-availability-disaster-recover-hadr-overview

### Q41 — B
Contrainte : SQL Agent et requêtes inter-bases, en PaaS. SQL Managed Instance prend en charge SQL Server Agent et les requêtes et transactions inter-bases au sein de l'instance. Azure SQL Database n'a ni SQL Agent (seulement les travaux élastiques, à réécrire) ni requêtes en trois parties. Une VM est compatible mais augmente l'effort d'administration, contraire à l'exigence PaaS. Hyperscale reste une base SQL Database, avec les mêmes limites.
https://learn.microsoft.com/en-us/azure/azure-sql/database/features-comparison

### Q42 — C
Contrainte : coupure ≤ 15 min vers SQL Managed Instance. DMS (version Azure portal, la version classique pour SQL étant retirée) prend en charge la migration **en ligne** vers SQL Managed Instance : synchronisation continue, puis bascule courte. Le hors ligne et le BACPAC imposent une coupure égale à la durée de copie (1,2 To). Data Box transporte des fichiers, ce n'est pas un outil de migration de base.
https://learn.microsoft.com/en-us/azure/dms/dms-overview

### Q43 — A
Contrainte : pas de VPN, pas de port entrant, IWA, code inchangé. Le proxy d'application publie l'application via un connecteur en connexion **sortante uniquement**, applique l'accès conditionnel et la MFA, et assure le SSO Kerberos grâce à la KCD. Le VPN P2S est ce que l'entreprise veut supprimer. Front Door ne fait pas le SSO Kerberos et exige une origine joignable. Entra Domain Services fournit un domaine managé, pas une publication d'application.
https://learn.microsoft.com/en-us/entra/identity/app-proxy/overview-what-is-app-proxy

### Q44 — D
Contrainte : RPO de 15 min, RTO de 4 h, tests sans impact. Site Recovery réplique en continu (points cohérents en cas de crash toutes les 5 min), orchestre la reprise par plan de reprise et permet des tests de basculement isolés. Azure Backup donne au mieux un RPO de 4 h. Le groupe de basculement concerne Azure SQL. Les zones protègent dans une région, pas vers France South.
https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-architecture

### Q45 — B
Contrainte : interdiction, conformité visible, minimum d'affectations, abonnements futurs inclus. Une initiative (emplacements autorisés + tag obligatoire, effet Deny) affectée au groupe d'administration s'hérite par tous les abonnements actuels et futurs et alimente le tableau de conformité. RBAC contrôle *qui* agit, pas *où* : on ne peut pas filtrer par région. Les verrous bloquent toute modification. Des affectations par groupe de ressources multiplient l'effort et oublient les nouveaux abonnements.
https://learn.microsoft.com/en-us/azure/governance/policy/overview

### Q46 — C
Contrainte : identité client (CIAM) dans un annuaire séparé, nouveau déploiement. External ID en tenant externe propose l'inscription en libre-service, Google, Facebook, e-mail et mot de passe, et la MFA par code e-mail. Azure AD B2C n'est plus commercialisé auprès des nouveaux clients depuis le 1er mai 2025. B2B sert aux partenaires dans le tenant des employés, l'inverse de l'exigence de séparation. Entra Domain Services est hors sujet.
https://learn.microsoft.com/en-us/entra/external-id/external-identities-overview

### Q47 — D
Contrainte : relire ses propres écritures, latence et coût en RU minimaux. Session garantit read-your-writes dans la session du client, avec des lectures sur un seul réplica (coût et latence proches d'Eventual). Strong et Bounded staleness lisent sur 2 réplicas, doublant le coût en RU des lectures ; Strong est en plus incompatible avec les écritures multi-régions qu'exige l'actif-actif. Bounded staleness est un anti-modèle en écritures multi-régions. Eventual ne garantit pas la relecture de ses écritures.
https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels

### Q48 — A
Contrainte : débit massif, ordre par dispositif (clé de partition), rejeu de 3 jours, Kafka. Event Hubs est le service de streaming, avec rétention et rejeu, partitionnement et un point de terminaison compatible Kafka ; à dimensionner en Premium ou Dedicated pour 2 M événements/s. Service Bus est un broker transactionnel, pas un service d'ingestion massive avec rejeu. Event Grid distribue des événements discrets. Les files Storage n'offrent ni ordre ni rejeu.
https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-about

### Q49 — B
Contrainte : point d'entrée global HTTP, WAF avec règles **gérées**, origines privées. Front Door Premium est le seul niveau à offrir les ensembles de règles gérés par Microsoft, la protection contre les bots et la **connexion Private Link aux origines**. Front Door Standard n'a ni règles gérées ni Private Link. Traffic Manager est un répartiteur DNS (basculement plus lent) et exige deux WAF régionaux. Le Global load balancer (ex-cross-region) fonctionne en couche 4, sans WAF.
https://learn.microsoft.com/en-us/azure/frontdoor/front-door-cdn-comparison

### Q50 — A, C
La gestion du cycle de vie déplace automatiquement les blobs vers Cool puis Archive (coût minimal, réhydratation en heures acceptée). Une stratégie d'immuabilité avec rétention de 10 ans, **verrouillée**, assure le WORM réglementaire ; tous les niveaux d'accès sont compatibles et les changements de niveau restent possibles. Azure Files Premium coûte plus cher. La conservation légale sert aux durées indéterminées (contentieux). La réplication d'objets double le coût sans répondre au WORM.
https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview

### Q51 — B
Contrainte : latence et jitter minimaux entre deux tiers bavards d'une même région. Le groupe de placement de proximité colocalise les VMs (y compris de séries différentes) dans le même datacenter, et l'accelerated networking (SR-IOV) contourne le commutateur virtuel de l'hôte : latence et jitter plus faibles, moins de CPU, à activer sur les VMs des deux extrémités. A répartit les VMs sur trois zones : bon pour la résilience, mais chaque appel traverse des datacenters distincts (jusqu'à ~2 ms aller-retour) et un PPG ne s'étend pas sur plusieurs zones. C : Front Door est un point d'entrée HTTP(S) mondial pour les utilisateurs, pas un chemin entre VMs. D : ExpressRoute et FastPath relient l'on-premises à Azure, pas deux tiers d'un même VNet.
https://learn.microsoft.com/en-us/azure/virtual-machines/co-location
https://learn.microsoft.com/en-us/azure/virtual-network/accelerated-networking-overview

### Q52 — C
Contrainte : configuration partagée par plusieurs apps, par environnement, rafraîchie sans redéploiement, activation progressive, secret hors du store. App Configuration centralise les clés (labels `dev`, `test`, `prod`), les providers les rechargent à chaud ; le feature flag avec filtre Targeting active la fonctionnalité pour 10 % des utilisateurs sans nouvelle release ; la Key Vault reference laisse le mot de passe dans Key Vault, lu par identité managée. A : les app settings sont propres à chaque app (200 × 12 à maintenir), sans feature flags, et leur modification redémarre l'app. B : Key Vault stocke des secrets, pas une configuration hiérarchique avec labels et feature flags. D : un fichier lu au démarrage impose un redémarrage et n'offre ni flags ni gestion d'accès fine.
https://learn.microsoft.com/en-us/azure/azure-app-configuration/overview
https://learn.microsoft.com/en-us/azure/azure-app-configuration/feature-management-overview

### Q53 — A
Contrainte : ensemble géré comme une unité, suppression bloquée même pour les Owners, nettoyage automatique, solution pérenne. Un deployment stack garde la liste de ses ressources ; ses deny settings (`denyDelete`) créent des deny assignments que même un Owner ne peut contourner (hors principals exclus), et `actionOnUnmanage` = delete supprime ce qui sort du modèle ; le template spec partage le modèle versionné par RBAC. B : Azure Blueprints est retiré le 31/01/2027. C : le mode Complete ne nettoie qu'au niveau d'un groupe de ressources, et un Owner peut retirer un lock. D : Azure Deployment Environments sert aux environnements en libre-service des développeurs et est retiré le 22/02/2027.
https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/deployment-stacks

### Q54 — B
Contrainte : supprimer le patching sans réécrire. Replatform change la plateforme (App Service, Azure SQL Database ou Managed Instance) avec de petits changements de configuration : moins d'effort opérationnel, échéance tenable. A : Rehost déplace les VMs telles quelles, le patching de l'OS et de SQL Server reste à faire. C : Refactor modifie le code pour réduire la dette technique, hors du cadre « configuration seulement ». D : Rebuild réécrit toute la solution : le plus long, incompatible avec trois mois.
https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/migration/rationalization-strategies

---

## Barème par domaine

| Domaine | Questions | Nombre | Score |
|---|---|---|---|
| Identité, gouvernance et monitoring (25–30 %) | 1, 4, 8, 11, 15, 18, 19, 20, 23, 28, 35, 43, 45, 46 | 14 | __ / 14 |
| Stockage de données (20–25 %) | 2, 6, 10, 14, 21, 24, 29, 33, 41, 47, 50 | 11 | __ / 11 |
| Continuité d'activité (15–20 %) | 5, 12, 17, 26, 31, 38, 39, 40, 44 | 9 | __ / 9 |
| Infrastructure (30–35 %) | 3, 7, 9, 13, 16, 22, 25, 27, 30, 32, 34, 36, 37, 42, 48, 49, 51, 52, 53, 54 | 20 | __ / 20 |
| **Total** | | **54** | __ / 54 (= __ %) |

> Lecture : < 70 % dans un domaine = relire la fiche topic correspondante et refaire les questions ratées sous 48 h ; ≥ 80 % partout = prêt pour le practice assessment officiel.
