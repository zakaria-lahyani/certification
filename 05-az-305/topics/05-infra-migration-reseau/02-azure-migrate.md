# Azure Migrate (Azure Catalyst) : découvrir, évaluer, migrer vers IaaS ou PaaS — AZ-305
> Fiche détaillée du sujet « Azure Migrate » de la mind map de [05 — Infrastructure : migrations et réseau](../05-infra-migration-reseau.md). Domaine officiel : **Design infrastructure solutions (30–35 %)** → *Design migrations* → « Evaluate on-premises servers, data, and applications for migration » et « Recommend a solution for migrating workloads to infrastructure as a service (IaaS) and platform as a service (PaaS) ».

## L'essentiel en 5 lignes
- Azure Migrate, renommé Azure Catalyst en novembre 2026, est le service gratuit qui découvre, évalue puis migre serveurs, bases et applications web.
- Découverte : l'appliance sans agent (recommandée) collecte en continu configuration et performances ; sinon Collector (réseau isolé), import CSV/RVTools ou Azure Arc.
- Business case = TCO et économies pour décider ; assessments = préparation, dimensionnement (performance-based ou as-is) et coût par cible Azure.
- Dependency analysis agentless (appliance, connexions TCP relevées toutes les 5 min) regroupe les serveurs interdépendants dans la même vague.
- Réplication : VMware sans agent, Hyper-V par provider agents sur l'hôte, physiques et autres clouds par replication appliance ; ASP.NET en masse vers App Service.

## Le service : nom, périmètre et coût
- **Renommage** : la page produit s'intitule désormais « **Azure Catalyst (formerly Azure Migrate)** » (renommage de **novembre 2026**) ; mêmes fonctions, projets existants inchangés. Le guide d'étude (compétences au 17 avril 2026) dit « **Azure Migrate** » : reconnaître les deux noms.
- **Gratuit** pour la découverte, l'évaluation, le plan et la migration avec les outils intégrés ; les **outils partenaires** intégrés peuvent être payants.
- **Périmètre** : serveurs, bases de données, applications web, postes de travail virtuels, et transfert **hors ligne** de gros volumes via **Data Box**.
- **Vue classique** (*Azure Migrate Classic*) : sans vues par application ; l'analyse de dépendances agent-based n'y survit que jusqu'à sa dépréciation fin 2026.

## Découverte : l'appliance sans agent et ses alternatives
### Quatre façons de découvrir

| Méthode | Fonctionnement | Quand la choisir |
|---|---|---|
| **Appliance Azure Migrate** (recommandée) | VM légère dans le datacenter, collecte **continue** de configuration et de performances | Cas général ; seule méthode qui fournit performances fines et dépendances agentless |
| **Collector** | Instantané (*snapshot*) sans connectivité Azure continue | Réseaux **air-gapped** ou restreints où l'appliance est impossible |
| **Import CSV / RVTools XLSX** | Inventaire saisi ou exporté | Business case rapide, pas de déploiement ; pas de dépendances ni d'historique de performance |
| **Découverte via Azure Arc** (preview) | Réutilise les données des serveurs et SQL Server **déjà Arc-enabled** | Parc déjà sous Arc : business case et assessments « en moins d'une heure » |

- Nouveautés 2026 (preview) : import d'exports d'inventaire existants (CMDB) analysés par IA, découverte réseau VMware/NSX et **network assessments** (recommandation de VNets, NSG, Azure Firewall, load balancers, Virtual Network Manager).

### L'appliance en chiffres

| Environnement | Déploiement | Limite de découverte | Fréquence de collecte |
|---|---|---|---|
| **VMware** | Modèle **OVA** ou script PowerShell | **10 000 serveurs**, jusqu'à **10 vCenter** par appliance | Config toutes les 15 min ; performance : 1 point envoyé toutes les 50 min (échantillon toutes les 20 s) |
| **Hyper-V** | Modèle **VHD** ou script PowerShell | **5 000 serveurs**, jusqu'à **300 hôtes** | Config toutes les 30 min ; performance : échantillon toutes les 30 s, 1 point toutes les 15 min |
| **Physique / autres clouds** | Script PowerShell **uniquement** | **1 000 serveurs** | Config toutes les 3 h ; performance toutes les 5 min |

- Prérequis matériels : Windows Server 2022 ou 2025, 8 vCPU, environ 80 Go de disque, 32 Go de RAM (16 Go annoncés pour Hyper-V), accès Internet direct ou via proxy (ou ExpressRoute private / Microsoft peering).
- **Une appliance = un seul projet** ; un projet peut avoir **plusieurs appliances** (une par environnement : VMware, Hyper-V, physique).
- Ce qu'elle découvre aussi : **inventaire logiciel** (toutes les 24 h), instances et bases **SQL Server**, web apps **ASP.NET** (VMware et physique), dépendances agentless.
- Ne pas installer la **replication appliance** sur le même serveur que l'appliance de découverte.
- Rôles RBAC intégrés (novembre 2025) : **Azure Migrate Owner** (bout en bout, requis pour créer un projet), **Azure Migrate Decide & Plan Expert**, **Azure Migrate Execute Expert** : plus besoin de Contributor/Owner sur l'abonnement → *least privilege*.

### Les assessments

| Type d'assessment | Cible | Remarques |
|---|---|---|
| **Azure VM** | VMs Azure | VMware, Hyper-V, physiques |
| **Azure SQL** | SQL Database, SQL Managed Instance, SQL Server on Azure VM | Recommandation de SKU ; remplace l'évaluation faite autrefois par DMA |
| **Web apps** | App Service (code, conteneurs, **Managed Instance**), **AKS**, **Container Apps** (ces deux dernières cibles en preview depuis nov. 2026) | Readiness, effort, SKU, coût |
| **Azure VMware Solution (AVS)** | Nœuds AVS | Nombre de nœuds |
| Autres (preview) | MongoDB → Azure DocumentDB, MySQL, Spring Apps | Peu probable à l'examen |

**Critères de dimensionnement (Azure VM)**

| Critère | Base de la recommandation | Quand |
|---|---|---|
| **Performance-based** | Utilisation réelle CPU, RAM, IOPS, débit disque et réseau | Serveurs surdimensionnés on-prem : économies |
| **As-is on-premises** | Taille allouée on-prem | Pas d'historique, ou migration « à l'identique » |

- **Performance history** (durée évaluée) et **percentile utilization** : au 95e percentile on ignore les pics aberrants ; au 99e on garde les pics.
- **Comfort factor** : marge appliquée (ex. 10 cœurs à 20 % → 2 cœurs ; avec comfort factor 2,0 → 4 cœurs).
- **Performance coverage** (performance-based seulement) : 1 à 5 étoiles selon le % de points de données disponibles (0–20 % = 1 étoile … 81–100 % = 5 étoiles). Pas de note pour l'import CSV ni pour l'as-is.
- **Readiness** : *Ready for Azure*, *Conditionally ready* (ex. OS hors support), *Not ready* (ex. disque > 64 To, > 128 cœurs, > 32 NIC), *Readiness unknown*.
- Le coût intègre les options **reservations** ou **savings plan** (une à la fois), **Azure Hybrid Benefit**, et Defender for Servers.

## Analyse des dépendances sans agent

| | **Agentless** | **Agent-based** |
|---|---|---|
| Statut | **GA**, approche **recommandée** | Vue **classique** seulement, dépréciée fin 2026 ; plus d'onboarding de nouveaux serveurs |
| Environnements | VMware, Hyper-V, physiques, AWS/GCP | — |
| Mécanisme | L'appliance interroge les connexions TCP **toutes les 5 min**, agrège et envoie **toutes les 6 h** | Agents sur chaque serveur + Service Map / Log Analytics |
| Données | Processus, application, port de destination | Idem + plus de détails |
| Sortie | Carte de dépendances, **export CSV** | Carte dans Log Analytics |

- Usage : **regrouper les serveurs interdépendants en applications** et les migrer **dans la même vague** ; éviter les pannes surprises après migration.
- **Wave planning** (preview, puis exécution par vagues en nov. 2026) : Azure Catalyst propose des vagues à partir de l'inventaire, des assessments et des dépendances ; la migration directe sans vague reste possible pour les serveurs.
- Ce n'est **pas** Network Watcher / Connection Monitor : ces outils surveillent des connexions précises dans Azure, ils ne cartographient pas un parc on-prem.

## Business case : TCO et décision de migrer
Le **business case** aide à **décider** de migrer (phase *Decide*) :
- **TCO** on-prem vs Azure ;
- comparaison des **flux de trésorerie** année après année ;
- recommandations de cibles fondées sur l'**utilisation** des ressources ;
- réduction des coûts long terme par le passage **CapEx → OpEx**.

Économies modélisées : **Azure Hybrid Benefit** (Windows Server, SQL Server, RHEL/SLES), **Extended Security Updates** (ESU) gratuits pour les OS/SQL hors support migrés, **savings plan for compute**, réservations, services de gestion (Azure Backup, Azure Monitor, Update Manager), **Defender for Cloud**, **insights de durabilité** (émissions on-prem vs Azure). Export en **.xlsx**. Business case possible aussi depuis un **import CSV / RVTools** (rapide) ou des données **Arc**.

**Decision Insights** (nov. 2026) génère en un clic business case + assessments orientés application + vagues proposées. L'**agent Azure Catalyst** (ex-Azure Copilot Migration Agent, preview) offre une interface conversationnelle de planification.

### Les phases du parcours

| Phase (portail Azure Catalyst) | Contenu |
|---|---|
| **Discover** | Appliance, Collector, import, Arc |
| **Decide** | Business case |
| **Plan** | Assessments (readiness, rightsizing, coûts), dépendances, vagues |
| **Execute** | Réplication, test de migration, migration, par vague ou directe |

## Migrer vers IaaS ou PaaS
### Serveurs (Rehost)

| Source | Outil | Mécanisme |
|---|---|---|
| VMs **VMware** | Migration and modernization | **Agentless** (même appliance que la découverte, VDDK requis) ou agent-based (replication appliance) |
| VMs **Hyper-V** | Migration and modernization | **Provider agents** installés sur l'hôte Hyper-V |
| **Physiques**, autres hyperviseurs, **AWS / GCP** | Migration and modernization | **Replication appliance** (agent-based), traités comme des serveurs physiques |
| VMware à garder tel quel (vCenter, pas de re-IP, sortie rapide) | **Azure VMware Solution** | VMware HCX |

- Cibles possibles en 2026 : VMs Gen2 vers **Trusted Launch** (GA mars 2026), **Confidential VMs** (GA nov. 2026).
- **Test migration** dans un VNet isolé avant la bascule ; la réplication est continue jusqu'au cutover.
- Azure Site Recovery n'est **pas** l'outil de migration recommandé : c'est l'outil de reprise après sinistre (voir [02 — Site Recovery](../03-continuite/02-site-recovery.md)).

### Applications web (Replatform)

| Besoin | Outil / cible |
|---|---|
| Des **centaines d'apps ASP.NET sur IIS** (VMware) | Azure Migrate : découverte agentless, assessment, **migration en masse** vers App Service (jusqu'à 5 App Service plans par flux) |
| Une app web isolée | **App Service Migration Assistant** (ou ses scripts PowerShell pour un serveur IIS) |
| App .NET dépendante de Windows (registre, GAC, montages) | **Managed Instance on Azure App Service** ou conteneurs Windows |
| Modernisation du code .NET | **GitHub Copilot modernization** (assessment, corrections, déploiement) |
| App conteneurisable | **AKS** ou **Container Apps** (assessment web apps) |

### Bases et données
- Bases SQL : assessment **Azure SQL** dans Azure Migrate ou **SQL Server enabled by Azure Arc**, puis migration détaillée dans [03 — Bases](03-bases.md). **DMA** (Data Migration Assistant) est **retiré depuis le 16 juillet 2025**.
- Fichiers et gros volumes : **Data Box** est intégré au hub ; voir [04 — Fichiers](04-fichiers.md).

### Azure Migrate vers VMs Azure ou Azure VMware Solution ?

| Critère | Rehost vers **Azure VMs** (Azure Migrate) | **Azure VMware Solution** |
|---|---|---|
| Sources couvertes | VMware, Hyper-V, physiques, autres clouds | VMware vSphere uniquement |
| Outils d'exploitation | Outils Azure natifs (Monitor, Backup, Update Manager) | vCenter, NSX, HCX conservés |
| Changement d'adresses IP | Possible (nouveau VNet) | Évitable (extension de réseau L2 via HCX) |
| Administration restante | OS des VMs | OS des VMs **et** l'environnement VMware |
| Cas typique | « réduire l'administration », parc hétérogène | « sortir d'un datacenter très vite sans changer les outils VMware », licences ou compétences VMware |

- Les deux s'évaluent dans le même projet (assessment Azure VM ou assessment AVS) ; le business case peut comparer les deux scénarios.

## Démarche type pour un parc de 300 serveurs
1. Créer le projet et attribuer les rôles **Azure Migrate** au bon niveau (moindre privilège).
2. Déployer **une appliance par environnement** (VMware en OVA, Hyper-V en VHD, physiques par script) ; fournir les identifiants invités pour l'inventaire logiciel, SQL et web apps.
3. Laisser tourner la collecte **au moins** la durée de *performance history* visée (ex. 1 semaine ou 1 mois) pour une coverage de 4–5 étoiles.
4. Activer la **dependency analysis agentless**, définir les **applications** et les **vagues**.
5. Construire le **business case** pour la direction (TCO, AHB, ESU, savings plan).
6. Lancer les **assessments** Azure VM (performance-based, 95e percentile, comfort factor), Azure SQL et web apps.
7. Exécuter par vagues : réplication → **test migration** dans un VNet isolé → migration → nettoyage et optimisation.

Les incohérences classiques à éviter dans un énoncé : performance-based demandé alors que seul un import CSV sans performances existe ; dépendances demandées sans appliance ; assessment AVS pour des serveurs Hyper-V.

## Bascule et après-migration (approfondissement)
### Préparer la bascule d'une vague
- Regrouper les serveurs **interdépendants** (résultat de la dependency analysis) dans la même vague pour éviter les appels inter-sites lents ou cassés.
- Valider la **connectivité** cible avant la vague : VPN ou ExpressRoute, DNS hybride, règles de pare-feu (voir [Connectivité](05-connectivite.md)).
- Faire au moins un **test migration** dans un VNet isolé, valider l'application, puis **nettoyer** le test.
- Le jour J : arrêter l'application source, laisser la dernière synchronisation se terminer, lancer la **migration**, basculer le **DNS** ou les IP, puis **arrêter la réplication** une fois la cible validée.
- Garder la source éteinte (et non supprimée) pendant une période de retour arrière décidée avec le métier.

### Après la migration (phase « optimiser » du CAF)

| Action | Service |
|---|---|
| Sauvegarde des VMs migrées | **Azure Backup** (voir [Azure Backup](../03-continuite/03-azure-backup.md)) |
| Supervision (métriques, logs, alertes) | **Azure Monitor** avec l'agent Azure Monitor |
| Correctifs OS | **Azure Update Manager** |
| Posture de sécurité | **Microsoft Defender for Cloud** |
| Taille et coût | **Azure Advisor**, Cost Management, réservations ou savings plan, **Azure Hybrid Benefit** |
| Gouvernance | Azure Policy, tags, landing zone cible (voir [CAF](01-caf.md)) |

- Le business case suppose souvent AHB et des engagements (réservations, savings plan) : ne pas les appliquer après la migration revient à payer plus que prévu.

## Tableaux de comparaison / de décision

| Exigence de l'énoncé | Réponse |
|---|---|
| « identifier les serveurs qui communiquent », « sans installer de logiciel » | **Dependency analysis agentless** (appliance) |
| « estimer TCO et économies avant de décider » | **Business case** |
| « recommander la taille des VMs selon l'usage réel » | Assessment **performance-based** |
| « réseau isolé, pas de connexion Azure permanente » | **Collector** (ou import CSV) |
| « inventaire existant dans un tableur / RVTools, réponse rapide » | **Import CSV / RVTools** |
| « serveurs déjà gérés par Azure Arc » | **Découverte Arc** |
| « 220 VMs VMware, minimum d'administration » | Réplication **agentless** VMware |
| « serveurs physiques et VMs AWS » | **Agent-based** + replication appliance |
| « garder vSphere, pas de re-IP, quitter le datacenter vite » | **Azure VMware Solution** |
| « des centaines d'apps ASP.NET sur IIS » | Azure Migrate → **App Service** (migration en masse) |
| « moindre privilège pour l'équipe migration » | Rôles **Azure Migrate Decide & Plan Expert / Execute Expert** |

## Pièges d'examen
- Croire que « Azure Catalyst » est un autre service : c'est **Azure Migrate renommé** ; même projet, mêmes outils.
- **Agent-based dependency analysis** pour un énoncé « sans agent » : faux ; et elle n'est plus disponible dans la nouvelle expérience.
- **Business case** pour cartographier les dépendances : non, il estime les coûts.
- Import CSV pour un dimensionnement fin et des dépendances : ni historique de performance, ni dépendances.
- **Hyper-V** : pas d'agent dans chaque VM, mais des **provider agents sur l'hôte**.
- **Physiques / AWS / GCP** : jamais agentless pour la réplication → replication appliance.
- Appliance physique en **OVA** : non, uniquement par **script PowerShell**.
- **DMA** ou Movere comme réponse 2026 : retirés (DMA le 16/07/2025, Movere le 01/03/2024).
- **Site Recovery** comme outil de migration recommandé : Azure Migrate est l'outil intégré pour la migration.
- Oublier que l'appliance VMware est limitée à **10 vCenter** et **10 000 serveurs** : au-delà, plusieurs appliances dans le même projet.

## Questions flash
1. Comment s'appelle Azure Migrate depuis novembre 2026 ?
<details><summary>Réponse</summary>

**Azure Catalyst** (mêmes fonctions, projets existants inchangés).
</details>

2. Quelle méthode de découverte choisir pour un réseau air-gapped ?
<details><summary>Réponse</summary>

L'**Azure Migrate Collector** (instantané sans connectivité Azure continue), ou un import CSV.
</details>

3. Combien de serveurs une appliance VMware peut-elle découvrir ?
<details><summary>Réponse</summary>

Jusqu'à **10 000**, répartis sur au plus **10 vCenter Server**.
</details>

4. À quelle fréquence l'appliance collecte-t-elle les connexions TCP pour l'analyse de dépendances agentless ?
<details><summary>Réponse</summary>

**Toutes les 5 minutes**, avec un envoi agrégé à Azure **toutes les 6 heures**.
</details>

5. Différence entre sizing *performance-based* et *as-is on-premises* ?
<details><summary>Réponse</summary>

Performance-based dimensionne selon l'**utilisation réelle** (CPU, RAM, IOPS, réseau) ; as-is reprend la **taille allouée** on-prem.
</details>

6. À quoi sert le comfort factor ?
<details><summary>Réponse</summary>

Une **marge** appliquée aux mesures (saisonnalité, historique court, croissance) : 2,0 double les ressources recommandées.
</details>

7. Quel mécanisme Azure Migrate utilise-t-il pour répliquer des VMs Hyper-V ?
<details><summary>Réponse</summary>

Des **provider agents** installés sur les **hôtes** Hyper-V.
</details>

8. Que contient un business case ?
<details><summary>Réponse</summary>

**TCO** on-prem vs Azure, flux de trésorerie année par année, recommandations selon l'utilisation, économies (AHB, ESU, savings plan, gestion, sécurité), passage CapEx → OpEx.
</details>

9. Quel outil pour migrer des centaines d'apps ASP.NET hébergées sur IIS dans VMware ?
<details><summary>Réponse</summary>

**Azure Migrate** (découverte et assessment agentless, puis migration en masse vers **App Service**).
</details>

10. Quels rôles intégrés permettent le moindre privilège dans un projet Azure Migrate ?
<details><summary>Réponse</summary>

**Azure Migrate Owner**, **Azure Migrate Decide & Plan Expert**, **Azure Migrate Execute Expert**.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/migrate/migrate-services-overview — renommage, service gratuit, phases Decide/Plan/Execute, Collector, business case, outils de migration par source
- https://learn.microsoft.com/en-us/azure/migrate/whats-new — renommage de novembre 2026, Decision Insights, vagues, Arc, rôles RBAC, cibles web apps, Movere retiré
- https://learn.microsoft.com/en-us/azure/migrate/migrate-appliance — scénarios, déploiement, limites, fréquences de collecte
- https://learn.microsoft.com/en-us/azure/migrate/concepts-dependency-visualization — agentless vs agent-based, polling 5 min / envoi 6 h
- https://learn.microsoft.com/en-us/azure/migrate/concepts-assessment-calculation — types d'assessments, sizing, percentile, comfort factor, coverage, readiness
- https://learn.microsoft.com/en-us/azure/app-service/app-service-asp-net-migration — migration ASP.NET en masse, Migration Assistant, Managed Instance on App Service
- https://learn.microsoft.com/en-us/sql/dma/dma-overview — retrait de DMA le 16 juillet 2025
- https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/migration/readiness-discovery-inventory — outils de découverte recommandés par le CAF
