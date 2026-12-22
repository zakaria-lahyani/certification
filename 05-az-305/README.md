# AZ-305 — Designing Microsoft Azure Infrastructure Solutions

**Examen cible : vendredi 15 octobre 2027** · Préparation : 9 semaines (16 août → 15 oct., fin août allégée) · ~61 h
**Ordre de passage :** 6e certification, après [AZ-104](../04-az-104/README.md) (avril) et [DP-750](../07-dp-750/README.md) (13 août) ; ensuite [FinOps Certified Engineer (FCE)](../06-finops-engineer/README.md)
**Donne le titre :** Microsoft Certified: Azure Solutions Architect Expert, avec une **AZ-104 active** (prérequis obligatoire)

## Fiche examen (guide d'étude officiel, compétences au 17 avril 2026)

| | |
|---|---|
| Score de réussite | 700 / 1000 |
| Durée | 100 min d'examen, 120 min de siège (examen role-based sans labs ; 120 / 140 min s'il contient des labs) d'après [Exam duration and exam experience](https://learn.microsoft.com/credentials/support/exam-duration-exam-experience) (page du 01/12/2026) ; confirmer la durée affichée à l'inscription |
| Format | QCM, **études de cas longues**, glisser-déposer |
| Passage | Pearson VUE : en ligne (OnVUE) ou en centre |
| Pendant l'examen | Accès à Microsoft Learn (avec parcimonie) |
| Validité | 1 an, renouvellement **gratuit** en ligne |

## C'est un examen de décision
Chaque question cache une **contrainte prioritaire**. Repère-la avant de lire les réponses :

| Mot-clé dans la question | Ce qu'il oriente |
|---|---|
| « coût minimal », « minimize costs » | Le service le moins cher qui remplit **juste** le besoin (souvent PaaS, tier inférieur, serverless) |
| « minimize administrative effort » | Le service managé ou PaaS plutôt que l'IaaS |
| « zéro downtime », « highly available » | Zones de disponibilité, géo-redondance, actif-actif |
| « RPO / RTO » | Le choix de sauvegarde ou de réplication (Backup vs Site Recovery vs géo-réplication) |
| « souveraineté », « data residency » | Région, Policy, pas de réplication hors zone géographique |
| « least privilege » | RBAC à la portée la plus basse, PIM, identités managées |

## Programme officiel — ce que je dois préparer

> Les intitulés suivent le guide officiel. Les services cités après les « : » sont les pistes les plus probables pour chaque objectif, pas une liste officielle.

### 1. Design identity, governance, and monitoring solutions — 25–30 %
**Logs et monitoring**
- [ ] Recommander une solution de journalisation et de routage des logs (diagnostic settings → Log Analytics / Storage / Event Hubs)
- [ ] Recommander une solution de monitoring (Azure Monitor, Insights, alertes)

**Authentification et autorisation**
- [ ] Authentification : MFA, accès conditionnel, SSO, passwordless
- [ ] Gestion des identités : Entra ID, B2B, External ID, hybride (Entra Connect / Cloud Sync)
- [ ] Autorisation sur Azure : RBAC, rôles personnalisés, **PIM**, identités managées
- [ ] Autorisation sur des ressources on-premises : App Proxy, Kerberos, Entra Domain Services
- [ ] Secrets, certificats et clés : **Key Vault** (RBAC vs access policies, HSM managé)

**Gouvernance**
- [ ] Structure management groups / abonnements / RG + stratégie de tags
- [ ] Conformité : Azure Policy, initiatives, Defender for Cloud (regulatory compliance)
- [ ] Gouvernance des identités : access reviews, entitlement management, PIM

### 2. Design data storage solutions — 20–25 %
**Relationnel**
- [ ] Azure SQL Database vs SQL Managed Instance vs SQL sur VM
- [ ] Tiers de service et de compute : DTU vs vCore, General Purpose / Business Critical / Hyperscale, serverless
- [ ] Scalabilité : elastic pools, sharding, réplicas en lecture
- [ ] Protection : TDE, Always Encrypted, masquage dynamique, audit

**Semi-structuré et non structuré**
- [ ] Cosmos DB : API et **niveaux de cohérence**
- [ ] Blob, ADLS Gen2, Azure Files : tiers et redondance
- [ ] Équilibre fonctionnalités / performance / coût
- [ ] Protection et durabilité : immutabilité, soft delete, versioning

**Intégration de données**
- [ ] Intégration : Data Factory, Synapse pipelines, Event Hubs, Fabric
- [ ] Analyse : **Azure Databricks**, Synapse, Fabric, Stream Analytics (ton terrain, acquis en DE Pro et DP-750 : vise 100 % ici)

### 3. Design business continuity solutions — 15–20 %
**Sauvegarde et reprise**
- [ ] Reprise respectant les RPO/RTO pour Azure et l'hybride (Site Recovery)
- [ ] Sauvegarde du compute (Azure Backup : VM, disques)
- [ ] Sauvegarde des bases : PITR, LTR, groupes de basculement automatique, géo-réplication
- [ ] Sauvegarde des données non structurées (redondance, soft delete, sauvegarde de blobs)

**Haute disponibilité**
- [ ] HA du compute : zones, VMSS, load balancing multi-région
- [ ] HA du relationnel : zone-redundant, groupes de basculement
- [ ] HA du semi-structuré et non structuré : Cosmos multi-région, GZRS/RA-GZRS

### 4. Design infrastructure solutions — 30–35 %
**Compute**
- [ ] Choisir le compute selon la charge (arbre de décision Azure)
- [ ] VM ; conteneurs (AKS vs Container Apps vs ACI) ; serverless (Functions, Logic Apps)
- [ ] Traitement batch (Azure Batch, Databricks jobs)

**Architecture applicative**
- [ ] Messagerie : Service Bus vs Storage Queue
- [ ] Événements : Event Grid vs Event Hubs
- [ ] Intégration d'API : API Management
- [ ] Cache : **Azure Managed Redis** (remplace Azure Cache for Redis, en cours de retrait), Front Door Standard/Premium (le CDN classic est retiré le 30/09/2027)
- [ ] Configuration applicative : App Configuration, Key Vault
- [ ] Déploiement automatisé : Bicep, template specs, deployment stacks, pipelines CI/CD en OIDC (Blueprints et Deployment Environments en retrait)

**Migrations**
- [ ] Cloud Adoption Framework : socle en 6 domaines (Strategy, Planning, Architecture/Ready, Governance, Security, Management) + scénarios (Migration, Modernization…) ; l'ancien découpage Plan → Ready → Adopt peut encore apparaître à l'examen
- [ ] Évaluer des serveurs, des données et des applications : **Azure Catalyst** (ex-Azure Migrate, renommé en nov. 2026, mêmes fonctions ; l'examen peut dire « Azure Migrate »)
- [ ] Migration vers IaaS ou PaaS : 5 stratégies (rehost, replatform, refactor, rearchitect, rebuild) ; retire, retain et replace sont des décisions de ne pas migrer
- [ ] Migration de bases : Azure Database Migration Service (DMS *classic* retiré le 15 mars 2026 ; Azure Data Studio retiré le 28 févr. 2026), MI link (seule voie en ligne vers Business Critical), Log Replay Service ; hors ligne seulement vers Azure SQL Database
- [ ] Migration de données non structurées : AzCopy (petits volumes), Storage Mover (> 1 To ou millions de fichiers), Data Box (120 ou 525 To ; Heavy retiré), File Sync

**Réseau**
- [ ] Connectivité Internet : IP publiques, NAT Gateway, Front Door
- [ ] Connectivité on-premises : VPN Gateway vs **ExpressRoute**, Virtual WAN
- [ ] Optimiser la performance réseau : accelerated networking, proximity placement, CDN
- [ ] Optimiser la sécurité réseau : Azure Firewall, NSG, WAF, private endpoints, DDoS
- [ ] Répartition de charge et routage : **Load Balancer (dont le Global load balancer, ex-cross-region) vs App Gateway vs Front Door vs Traffic Manager** (portée régionale ou globale, couche 4 ou 7)

## Ce que tu peux sauter
- La syntaxe CLI et PowerShell : AZ-305 ne demande pas « comment configurer » mais « quoi choisir ».
- Ce qui est déjà acquis dans AZ-104 : relis seulement ta fiche d'erreurs AZ-104.

## Ressources
- Guide d'étude : https://learn.microsoft.com/credentials/certifications/resources/study-guides/az-305
- Practice assessment **gratuit** Microsoft : le nouveau est sur AI Skills Navigator (aka.ms/AZ305-PA) ; l'ancien, sur Learn, n'est plus mis à jour
- **Azure Well-Architected Framework** (les 5 piliers) et **Azure Architecture Center** (arbres de décision compute, stockage, load balancing)
- Cloud Adoption Framework
- Examens blancs : MeasureUp

## Fiches par topic
> Chaque fiche a été validée contre Microsoft Learn (déc. 2026 ; guide d'étude mis à jour le 30 nov. 2026, compétences inchangées depuis le 17 avril 2026). Elle contient : ce qu'il faut maîtriser (tableaux « exigence → service → pourquoi pas les autres » et « mot-clé → réponse »), une mind map, des cheat codes, les pièges, un **exercice d'architecture** corrigé au format étude de cas, 12 questions au format Microsoft avec explications, un auto-test et les sources.

**Fiches détaillées par sujet** : chaque branche de mind map a sa propre fiche, dans le sous-dossier du même nom (ex. `topics/03-continuite/01-objectifs.md`). Elle contient l'essentiel en 5 lignes, une section détaillée par sous-nœud (exigences → service recommandé et pourquoi, SKU et limites chiffrées, SLA composites calculés, arbres de décision), des tableaux de décision, les pièges, 9 à 10 questions flash et les sources. 36 fiches au total. Les liens sont en tête de chaque fiche de topic, section « Fiches détaillées par sujet ». Usage conseillé : lire la fiche de topic, puis la fiche détaillée de chaque sujet raté au diagnostic ou à l'examen blanc.

**Organisation des fiches** : chaque fiche de topic commence par **« Le principe »** (la phrase à retenir, une image, la question à se poser et un arbre de décision) ; les chiffres utiles sont réunis dans **« Chiffres à connaître »** (et tous ensemble dans la [carte des chiffres](fiche-synthese.md#carte-des-chiffres)) ; dans les fiches détaillées, les sections marquées **« (approfondissement) »** (lignes de commande, détails de configuration) sont à sauter en révision de dernière minute. Les dates de retrait et les renommages sont regroupés dans une seule table : [Retraits et renommages](fiche-synthese.md#retraits-et-renommages).

| Topic | Fiches détaillées |
|---|---|
| [01 — Identité, gouvernance et monitoring](topics/01-identite-gouvernance-monitoring.md) | 7 : logs, monitoring, authentification, identités, autorisation, secrets, gouvernance |
| [02 — Stockage des données](topics/02-stockage-donnees.md) | 8 : relationnel, tiers SQL, protection SQL, Cosmos DB, non structuré, protection des blobs, redondance, intégration et analyse |
| [03 — Continuité d'activité](topics/03-continuite.md) | 6 : objectifs RPO/RTO/SLA, Site Recovery, Azure Backup, bases de données, non structuré, HA |
| [04 — Infrastructure : compute et architecture applicative](topics/04-infra-compute-applicatif.md) | 8 : compute, VM, serverless, Batch, messagerie, API et cache, configuration, déploiement |
| [05 — Infrastructure : migrations et réseau](topics/05-infra-migration-reseau.md) | 7 : CAF, Azure Migrate/Catalyst, bases, fichiers, connectivité, sécurité réseau, load balancing |

## Révision et entraînement
- [Examen blanc](examen-blanc.md) : 54 questions (50 selon les pondérations officielles + 4 sur la performance réseau, App Configuration, le déploiement automatisé et le CAF), avec 2 études de cas, des séries oui/non et des associations exigence → service ; corrigé et explications sourcées
- [Fiche de synthèse](fiche-synthese.md) : les principes en une page, la contrainte décide, les réflexes par domaine, la carte des chiffres, les retraits et renommages, les pièges, à relire à J-2
- [Révision express J-1](revision-express.md) : une page à relire la veille
- [Stickers](stickers.md) : un post-it par topic, ce qu'il faut apprendre et ne pas oublier
- [Glossaire](glossaire.md) : les termes propres à l'AZ-305 (les bases sont dans le [glossaire AZ-104](../04-az-104/glossaire.md))
