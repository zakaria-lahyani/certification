# Cloud Adoption Framework et stratégies de migration — AZ-305
> Fiche détaillée du sujet « CAF » de la mind map de [05 — Infrastructure : migrations et réseau](../05-infra-migration-reseau.md). Domaine officiel : **Design infrastructure solutions (30–35 %)** → *Design migrations* → « Evaluate a migration solution that leverages the Microsoft Cloud Adoption Framework for Azure » (et « Recommend a solution for migrating workloads to IaaS and PaaS » pour le choix de la stratégie).

## L'essentiel en 5 lignes
- Le **CAF** (Cloud Adoption Framework) est un *decision-making framework* : une **fondation** commune en **6 domaines** (Strategy, Planning, **Architecture (Ready)** = Azure landing zone, Governance, Security, Management) + **8 scénarios** bâtis dessus (Agents, AI, Azure VMware Solution, Cloud-native, **Migration**, **Modernization**, Sovereignty, Unified data platform). Il n'y a plus de méthodologie « Adopt ».
- La migration se décide en **deux étapes** : la **rationalisation** donne une *disposition* à chaque charge (**Retire**, **Retain**, **Replace**, **Migrate**), puis la **sélection de stratégie** choisit comment migrer (**Rehost**, **Replatform**, **Refactor**, **Rearchitect**, **Rebuild**).
- Les 5 stratégies vont de « change seulement l'hébergement » (Rehost, le plus rapide et le moins risqué) à « reconstruit toute la solution » (Rebuild) : plus de changement = plus de valeur cloud, mais plus de temps et de compétences.
- Réflexes d'examen : « sans toucher au code, échéance courte » → **Rehost** ; « réduire patching et infra sans réécrire » → **Replatform** (App Service, SQL MI) ; « obligation de rester on-prem » → **Retain** + **Azure Arc** ; « SaaS équivalent » → **Replace**.
- Le profil d'audience AZ-305 exige des designs alignés sur le **WAF** (Well-Architected Framework, la charge de travail, 5 piliers) **et** sur le **CAF** (l'adoption à l'échelle de l'organisation).

## Fondation six domaines
### Les six domaines et leur question clé
Le CAF (page d'accueil mise à jour le 01/12/2026) présente deux zones complémentaires : la **fondation Azure** (« ce dont chaque organisation a besoin pour réussir dans Azure ») et les **scénarios courants** (« des parcours distincts bâtis sur la fondation partagée »).

| Domaine (« Azure adoption phases ») | Question clé officielle | Contenu typique |
|---|---|---|
| **Strategy** | How to navigate Azure adoption? | Motivations, résultats métier, justification financière |
| **Planning** | How to prepare for Azure adoption? | Inventaire du parc, rationalisation, plan de compétences, vagues |
| **Architecture (Ready)** | How to design an Azure landing zone? | Landing zone : management groups, abonnements, réseau hub, identité, policies de base |
| **Governance** | How to govern usage of Azure? | Azure Policy, coûts, conformité, tags |
| **Security** | How to secure our estate on Azure? | Zero Trust, Defender for Cloud, protection des données |
| **Management** | How to manage and grow with Azure? | Monitoring, sauvegarde, patching, opérations |

- Strategy et Planning **informent** les autres domaines (flèche « Informs » sur le schéma officiel).
- Governance, Security et Management sont **continus** et reposent sur **Architecture (Ready)**, sous-titré « Azure landing zone ».

### Azure landing zone : les design areas
Une **Azure landing zone** est l'environnement gouverné qui accueille les charges migrées. Le CAF la décrit par des *design areas* à évaluer avant de choisir une option d'implémentation :

| Groupe | Design area | Objectif |
|---|---|---|
| Environnement | **Azure billing and Active Directory tenant** | Créer le tenant, l'inscription et la facturation tôt |
| Environnement | **Identity and access management** | Frontière de sécurité principale du cloud public |
| Environnement | **Resource organization** | Hiérarchie de management groups, conception des abonnements |
| Environnement | **Network topology and connectivity** | Décisions réseau fondatrices (hub-and-spoke ou Virtual WAN) |
| Conformité | **Security** | Contrôles et processus de protection |
| Conformité | **Management** | Base de gestion : visibilité, conformité opérationnelle, protection et reprise |
| Conformité | **Governance** | Audit et application automatisés des policies |
| Conformité | **Platform automation and DevOps** | Outils et modèles pour déployer les landing zones |

- Prérequis côté AZ-104 : [gouvernance (management groups, Policy)](../../../04-az-104/topics/01-identites-gouvernance/03-gouvernance.md). L'angle AZ-305 (structure management groups / abonnements / tags) est traité dans [07 — Gouvernance](../01-identite-gouvernance-monitoring/07-gouvernance.md).
- Lien avec la migration : le CAF demande que la landing zone et les processus de gouvernance, sécurité et gestion soient **prêts avant l'arrivée des charges** (prérequis « Technical foundations » de l'article *Migration readiness and discovery*).

### Correspondance avec l'ancien découpage
L'examen (compétences au 17 avril 2026) peut encore employer l'ancien vocabulaire.

| Ancien CAF (Strategy, Plan, Ready, Adopt, Govern, Manage, Secure) | CAF actuel |
|---|---|
| Strategy | **Strategy** |
| Plan | **Planning** |
| Ready | **Architecture (Ready)** |
| Adopt → Migrate | Scénario **Migration** |
| Adopt → Innovate | Scénarios **Modernization** / **Cloud-native** (et AI) |
| Govern / Manage / Secure | **Governance** / **Management** / **Security** |

## Scénarios Migration Modernisation
### Les 8 scénarios
| Scénario | Objet (texte officiel) |
|---|---|
| Agents | How and when to adopt AI agents |
| AI | How to adopt AI (generative and nongenerative) workloads |
| Azure VMware Solution | How to adopt Azure VMware Solution |
| Cloud-native | When and how to build cloud native workloads |
| **Migration** | How to migrate workloads to Azure |
| **Modernization** | When and how to modernize workloads |
| Sovereignty | How to meet sovereignty requirements |
| Unified data platform | How to create a unified data platform for AI and analytics |

### Le scénario Migration, étape par étape
L'article d'entrée *Migration readiness and discovery* fixe l'ordre :
1. **Prérequis** : *migration drivers* (pourquoi, avec un résultat mesurable : date de sortie du datacenter, réduction de coût visée), *migration scope* (périmètre et exclusions explicites, contraintes contractuelles ou réglementaires), *technical foundations* (landing zone prête).
2. **Rôles** : migration leads, workload owners (métier + technique), platform teams, migration delivery teams (éventuellement une *migration factory* pour des vagues répétables), operations teams. Les partenaires peuvent compléter, l'organisation garde la responsabilité.
3. **Compétences** : identifier les lacunes selon les stratégies attendues (réseau Azure, outillage de migration).
4. **Découverte des charges** : un inventaire par **charge de travail** (pas seulement par serveur) avec composants, propriétaires, valeur métier, criticité, classification des données, contraintes, **dépendances**.
5. Puis **rationalisation**, **sélection de stratégie**, **évaluation** détaillée (qui confirme ou change la stratégie), planification en **vagues**, exécution.

| Environnement source | Outil de découverte recommandé par le CAF | Remarque |
|---|---|---|
| Serveurs et bases on-premises | **Appliance Azure Migrate** | Sans coût supplémentaire |
| VMs AWS / Google Cloud | Azure Migrate | Traitées comme des serveurs physiques |
| Services PaaS AWS / Google Cloud | Outils du fournisseur (AWS Resource Explorer, Google Cloud Asset Inventory) | Azure Migrate ne découvre pas le PaaS |
| Environnement qui bloque les agents de découverte | **Modèle d'import** Azure Migrate | Saisie manuelle à faire valider |

Détail de l'outillage : [02 — Azure Migrate](02-azure-migrate.md).

### Migration ou modernisation ?
- **Migration** = déplacer la charge (Rehost, Replatform le plus souvent) avec une échéance.
- **Modernization** = changer la façon dont la charge est construite (Refactor, Rearchitect, Rebuild), souvent **après** une première migration : le Rehost donne de l'expérience Azure avant de moderniser.
- Le CAF note qu'une charge dont la modernisation est prévue « dans l'année ou les deux ans » gagne souvent à financer la modernisation **pendant** la migration.

## Retire Retain Replace
La **rationalisation** décide d'abord si la charge bouge. Chaque charge retirée ou remplacée supprime un effort d'évaluation et de migration. La disposition est proposée selon le contexte métier, **confirmée par le workload owner** et **consignée dans l'inventaire**.

| Disposition | Quand la choisir | Compromis | Exemple de mesure de succès |
|---|---|---|---|
| **Retire** | Faible valeur métier ou doublon d'un autre système | Archivage des données + validation du propriétaire | Toutes les charges obsolètes retirées avant la 1re vague |
| **Retain** | Réglementation ou contrainte technique forte ; ou aucun motif de bouger | Garde ses coûts actuels, gestion hybride nécessaire | Charges conservées **gérées depuis Azure** |
| **Replace** | Un SaaS couvre le besoin avec peu de personnalisation | On cède du contrôle contre moins d'effort opérationnel | CRM passé en SaaS sans code spécifique |
| **Migrate** | Valeur durable, aucun bloqueur connu dans Azure | Passe à la sélection de stratégie et à l'évaluation | — |

### Retire (decommission)
- Candidats : systèmes obsolètes, doublons, faible usage. Vérifier qu'**aucun autre système n'en dépend** ; archiver les données soumises à rétention avant l'arrêt.
- Moteur : supprimer les charges redondantes ou de faible valeur ; le coût de migration dépasse le bénéfice.

### Retain (keep as is)
- Charges stables sans motif de bouger, ou **réglementation** imposant le maintien sur place. Chaque charge conservée reçoit une **date de revue** (les contraintes évoluent).
- Outils cités par le CAF : **Azure Arc** (étendre la gestion Azure aux serveurs restés on-prem) et **Azure Local** (plateforme on-prem moderne connectée à Azure).

### Replace (use SaaS alternative)
- Remplacer une application spécifique ou packagée par un **SaaS** mature ; supprime développement et maintenance. Coûts à prévoir : migration des données, formation, changement de processus.

## Rehost sans code
### Les 5 stratégies de migration
| Stratégie | Ce qui change | Quand la choisir | Compromis |
|---|---|---|---|
| **Rehost** | L'hébergement seulement | Charge stable et compatible Azure ; échéance serrée ; équipe peu expérimentée | Le plus rapide et le moins risqué, mais les problèmes et coûts existants voyagent avec la charge |
| **Replatform** | La plateforme, petits changements de code | Réduire patching et travail d'infrastructure sans réécrire | Moins d'effort opérationnel, mais il faut tester sur la nouvelle plateforme |
| **Refactor** | Le code, **même architecture** | La dette technique fait exploser la maintenance | Coût long terme plus bas, mais du temps développeur pendant la migration |
| **Rearchitect** | L'architecture **et** le code | Le design actuel limite l'échelle ou la vitesse de livraison | Le plus de valeur cloud parmi les stratégies de migration, mais le plus long |
| **Rebuild** | Toute la solution | Système obsolète, modernisation infaisable | Pleine utilisation d'Azure, mais risque d'un nouveau projet de développement |

- Le CAF recommande pour un grand portefeuille une **stratégie par défaut** (souvent dictée par le moteur du programme), les propriétaires justifiant les exceptions.
- La stratégie est **préliminaire** : elle fixe le degré de changement, pas les services cibles ; l'**évaluation** la valide.

### Rehost en pratique
| Source | Cible Azure | Exemples |
|---|---|---|
| On-premises | IaaS | Serveurs → **Azure Virtual Machines** |
| IaaS d'un autre cloud | IaaS | AWS EC2, Google Compute Engine → Azure VMs |
| PaaS d'un autre cloud | PaaS équivalent | AWS Beanstalk, Google App Engine → **App Service** |

- Moteur officiel : « minimal business disruption with no near-term modernization ».
- Le Rehost **ne corrige pas** les problèmes de performance ou de fiabilité : une charge connue pour ses problèmes convient mieux au Replatform ou au Refactor.
- Outils : [Azure Migrate](02-azure-migrate.md) (VMware, Hyper-V, physiques), Azure VMware Solution pour garder vSphere tel quel.

## Replatform vers PaaS
| Source | Cible | Exemples officiels |
|---|---|---|
| On-premises | PaaS | VMs → **App Service** ; SQL Server sur VM → **Azure SQL Database** |
| IaaS d'un autre cloud | PaaS | AWS EC2 → App Service ; MySQL sur EC2 → Azure SQL Database |
| Azure IaaS | PaaS | Azure VMs → App Service ; SQL Server on Azure VMs → Azure SQL Database |

- Moteur officiel : « less maintenance through PaaS with minimal code changes ». Gains : fiabilité et reprise simplifiées, moins d'OS et de licences à gérer.
- Cibles PaaS typiques à l'examen : **App Service** (ou Managed Instance on App Service pour les apps .NET dépendantes de Windows), **Azure SQL Managed Instance** (compatibilité d'instance quasi totale), **Azure SQL Database**, **AKS / Container Apps** si l'app est conteneurisable.
- Le choix précis de la base cible est détaillé dans [03 — Bases](03-bases.md) et [01 — Relationnel](../02-stockage-donnees/01-relationnel.md).

### Refactor, Rearchitect, Rebuild
- **Refactor** : améliorer la structure interne du code **sans ajouter de fonctions** ; occasion de traiter la dette technique ; les SDK Azure améliorent l'observabilité.
- **Rearchitect** : découper un monolithe en services qui scalent indépendamment ; les décisions se prennent avec le **WAF**.
- **Rebuild** : nouvelle solution cloud-native (PaaS, IA). Exemple officiel : les **contrôleurs de domaine**, qu'on redéploie dans Azure plutôt que de migrer les serveurs existants.

## Well-Architected Framework : le pendant « charge de travail » du CAF
| Pilier | Préoccupation | Principe clé |
|---|---|---|
| **Reliability** | Résilience, disponibilité, reprise | Concevoir selon les exigences métier, rester simple |
| **Security** | Confidentialité, intégrité, disponibilité | Zero Trust |
| **Cost Optimization** | Modèle de coût, budgets, gaspillage | Optimiser usage et tarif (réservations, savings plan, Azure Hybrid Benefit) |
| **Operational Excellence** | Observabilité, DevOps | Standards, monitoring, déploiements sûrs (IaC) |
| **Performance Efficiency** | Scalabilité, tests de charge | Scale horizontal, tester tôt et souvent |

- Chaque pilier a ses **tradeoffs** : la contrainte prioritaire de la question tranche.
- Outils : **Azure Well-Architected Review** (auto-évaluation), **Azure Advisor** (recommandations par pilier, Advisor score), **service guides**, architectures de référence de l'Architecture Center.
- CAF = l'organisation et le programme ; WAF = chaque charge. Une question « aligner l'architecture d'une app sur les bonnes pratiques » vise le WAF ; « structurer l'adoption, la landing zone, les vagues » vise le CAF.

## Tableaux de comparaison / de décision
| Indice dans la question | Domaine ou décision CAF |
|---|---|
| Motivations, résultats métier, justification financière | **Strategy** |
| Inventaire, rationalisation, plan de compétences, vagues | **Planning** |
| Management groups, hub réseau, identité, policies de base | **Architecture (Ready)** |
| Policies, coûts, conformité, tags | **Governance** |
| Zero Trust, Defender for Cloud | **Security** |
| Monitoring, sauvegarde, patching | **Management** |
| Découverte, évaluation, réplication, cutover | Scénario **Migration** |
| Passer d'IaaS à PaaS, réécrire, microservices | Scénario **Modernization** |

| Contrainte de l'énoncé | Stratégie |
|---|---|
| « le plus vite possible », « sans modifier le code », sortie de datacenter à date fixe | **Rehost** |
| « réduire l'administration / le patching », « minimal code changes » | **Replatform** |
| « dette technique », « coûts de maintenance élevés », même architecture | **Refactor** |
| « scalabilité par composant », « microservices », « le design bloque les nouvelles fonctions » | **Rearchitect** |
| « système obsolète », « modernisation impossible » | **Rebuild** |
| « faible valeur », « doublon » | **Retire** |
| « réglementation impose de rester sur site » | **Retain** (+ Azure Arc) |
| « un SaaS existe » | **Replace** |

## Pièges d'examen
- Chercher une méthodologie « Adopt » dans le CAF actuel : elle a disparu, remplacée par les **scénarios** Migration, Modernization, Cloud-native…
- Confondre la landing zone (**Architecture / Ready**) avec la gouvernance continue (**Governance**).
- **Rehost** pour « réduire le patching de l'OS » : faux, l'OS reste à gérer → **Replatform**.
- **Refactor** quand l'énoncé interdit toute modification de code : exclu ; Refactor change le code (sans changer l'architecture).
- Confondre **Refactor** (code, même architecture) et **Rearchitect** (architecture **et** code).
- Compter Retire, Retain et Replace parmi les stratégies de migration : ce sont des **dispositions** de non-migration ; les stratégies de migration sont 5.
- Retain = abandon de toute gestion : non, le CAF prévoit une gestion hybride depuis Azure (**Azure Arc**) et une date de revue.
- Croire que la stratégie choisie fixe le service cible : elle est **préliminaire**, l'évaluation la confirme.
- Inverser WAF et CAF : WAF = qualité d'une charge (5 piliers) ; CAF = adoption à l'échelle de l'organisation.

## Questions flash
1. Quels sont les 6 domaines de la fondation CAF ?
<details><summary>Réponse</summary>

**Strategy, Planning, Architecture (Ready), Governance, Security, Management**.
</details>

2. Dans quel domaine CAF place-t-on la conception des management groups et du hub réseau ?
<details><summary>Réponse</summary>

**Architecture (Ready)** : c'est la conception de l'Azure landing zone.
</details>

3. Que devient l'ancienne méthodologie « Adopt » ?
<details><summary>Réponse</summary>

Elle n'existe plus : *Adopt-Migrate* correspond au scénario **Migration**, *Adopt-Innovate* aux scénarios **Modernization** / **Cloud-native**.
</details>

4. Quelles sont les 4 dispositions de la rationalisation ?
<details><summary>Réponse</summary>

**Retire**, **Retain**, **Replace**, **Migrate**.
</details>

5. Une charge doit rester on-prem pour raison réglementaire, mais l'équipe veut la gérer depuis Azure. Disposition et outil ?
<details><summary>Réponse</summary>

**Retain** + **Azure Arc** (ou Azure Local comme plateforme on-prem connectée).
</details>

6. Quelle stratégie change le code sans changer l'architecture ?
<details><summary>Réponse</summary>

**Refactor**.
</details>

7. Une app IIS doit cesser d'exiger du patching d'OS, avec seulement des changements de configuration mineurs. Stratégie ?
<details><summary>Réponse</summary>

**Replatform** vers **App Service**.
</details>

8. Quel exemple de Rebuild le CAF cite-t-il pour l'infrastructure ?
<details><summary>Réponse</summary>

Les **contrôleurs de domaine** : on en déploie de nouveaux dans Azure plutôt que de migrer les serveurs existants.
</details>

9. Pourquoi le Rehost n'est-il pas idéal pour une charge aux problèmes de performance connus ?
<details><summary>Réponse</summary>

Il déplace la charge telle quelle : les problèmes et les coûts existants voyagent avec elle ; le CAF oriente alors vers Replatform ou Refactor.
</details>

10. Quel outil Microsoft donne des recommandations classées par pilier du WAF ?
<details><summary>Réponse</summary>

**Azure Advisor** (avec l'Advisor score) ; l'auto-évaluation se fait avec l'**Azure Well-Architected Review**.
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — objectifs « Design migrations », profil d'audience WAF + CAF, compétences au 17 avril 2026
- https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/overview — fondation en 6 domaines, questions clés, 8 scénarios
- https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/migration/rationalization-strategies — dispositions, 5 stratégies, compromis, exemples, Azure Arc / Azure Local, contrôleurs de domaine
- https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/migration/readiness-discovery-inventory — prérequis, rôles, inventaire, outils de découverte
- https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/ready/landing-zone/design-areas — design areas de l'Azure landing zone
- https://learn.microsoft.com/en-us/azure/well-architected/pillars — 5 piliers du WAF
