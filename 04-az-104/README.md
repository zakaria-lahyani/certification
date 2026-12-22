# AZ-104 — Microsoft Azure Administrator

**Examen cible : vendredi 23 avril 2027** · Préparation : 9 semaines (22 févr. → 23 avr.) · ~68 h (~7,5 h par semaine) · 3e certification du plan, après DE Associate et FOCP (9 semaines au lieu de 11 : tu travailles déjà sur Azure) ; ensuite : [DE Pro](../02-databricks-de-professional/README.md)

## Fiche examen (guide d'étude officiel, compétences au 17 avril 2026)

| | |
|---|---|
| Score de réussite | 700 / 1000 |
| Durée | **100 min** de questions (120 min de présence) pour un examen role-based sans lab ; 120 min (140 de présence) si des labs sont inclus. Microsoft ne publie pas la liste des examens avec labs : la durée exacte s'affiche à l'inscription. 5 min de pause sont intégrées (le chrono continue) |
| Format | QCM, études de cas, glisser-déposer, séries oui/non ; labs possibles mais non annoncés |
| Passage | Pearson VUE : en ligne (OnVUE) ou en centre |
| Pendant l'examen | Accès à **Microsoft Learn** (onglet intégré, mais ça prend du temps : à réserver aux vérifications de détail) |
| Repassage | 24 h après le 1er échec, puis 14 jours |
| Validité | 1 an, renouvellement **gratuit** en ligne (ouvert 6 mois avant l'expiration) |
| Prix | Selon le pays (voir la page de l'examen) |

⚠️ Relis le guide d'étude deux semaines avant l'examen : Microsoft le met à jour plusieurs fois par an.

## Programme officiel — ce que je dois préparer

### 1. Manage Azure identities and governance — 20–25 %
**Utilisateurs et groupes Entra**
- [ ] Créer des utilisateurs et des groupes ; gérer leurs propriétés
- [ ] Licences Entra ID
- [ ] Utilisateurs externes (B2B)
- [ ] Réinitialisation de mot de passe en libre-service (SSPR)

**Accès aux ressources**
- [ ] Rôles intégrés (Owner, Contributor, Reader, User Access Administrator…)
- [ ] Attribuer des rôles à différentes portées (management group, abonnement, RG, ressource)
- [ ] **Interpréter** des attributions d'accès (héritage, droits effectifs)

**Abonnements et gouvernance**
- [ ] Azure Policy (définition, initiative, affectation, remédiation)
- [ ] Verrous de ressources (CanNotDelete, ReadOnly)
- [ ] Tags ; groupes de ressources ; abonnements
- [ ] Coûts : alertes, budgets, recommandations Azure Advisor
- [ ] Management groups

### 2. Implement and manage storage — 15–20 %
**Accès au stockage**
- [ ] Pare-feu de stockage et réseaux virtuels
- [ ] Jetons **SAS** (service, compte, délégation utilisateur) ; stored access policies
- [ ] Clés d'accès (rotation)
- [ ] Accès par identité pour Azure Files

**Comptes de stockage**
- [ ] Créer et configurer un compte ; **redondance** (LRS / ZRS / GRS / GZRS / RA-*)
- [ ] Réplication d'objets ; chiffrement
- [ ] Storage Explorer et **AzCopy**

**Files et Blob**
- [ ] Partage Azure Files ; conteneur Blob
- [ ] Niveaux d'accès (Hot / Cool / Cold / Archive)
- [ ] Soft delete (blobs, conteneurs, partages) ; snapshots
- [ ] Gestion du cycle de vie ; versioning

### 3. Deploy and manage Azure compute resources — 20–25 %
**ARM et Bicep**
- [ ] Lire un template ARM ou un fichier Bicep
- [ ] Modifier un template ARM ; modifier un fichier Bicep
- [ ] Déployer ; exporter un déploiement ; convertir ARM → Bicep

**Machines virtuelles**
- [ ] Créer une VM ; chiffrement au niveau de l'hôte
- [ ] Déplacer une VM (RG, abonnement, région)
- [ ] Tailles et disques
- [ ] Zones de disponibilité vs groupes à haute disponibilité (availability sets)
- [ ] Virtual Machine Scale Sets

**Conteneurs**
- [ ] Azure Container Registry
- [ ] Azure Container Instances ; Azure Container Apps ; dimensionnement et mise à l'échelle

**App Service**
- [ ] Plan App Service et sa mise à l'échelle
- [ ] Créer une App Service ; certificats et TLS ; domaine personnalisé
- [ ] Sauvegarde ; réseau ; **emplacements de déploiement (slots)**

### 4. Implement and manage virtual networking — 15–20 %
**Réseaux virtuels**
- [ ] VNets et sous-réseaux ; **peering** (non transitif !)
- [ ] IP publiques ; **routes définies par l'utilisateur (UDR)**
- [ ] Dépanner la connectivité

**Accès sécurisé**
- [ ] **NSG** et ASG ; évaluer les règles effectives (priorités, règles par défaut)
- [ ] Azure Bastion
- [ ] **Service endpoints vs private endpoints**

**Nom et répartition de charge**
- [ ] Azure DNS (zones publiques et privées)
- [ ] Load balancer interne ou public ; dépannage

### 5. Monitor and maintain Azure resources — 10–15 %
**Monitoring**
- [ ] Métriques Azure Monitor ; paramètres de diagnostic et de logs
- [ ] Requêtes **KQL** dans Log Analytics
- [ ] Règles d'alerte, groupes d'actions, règles de traitement des alertes
- [ ] Insights (VM, stockage, réseau)
- [ ] Network Watcher et Connection Monitor

**Sauvegarde et reprise**
- [ ] **Recovery Services vault vs Backup vault** (quelles charges dans lequel)
- [ ] Politique de sauvegarde ; sauvegarde et restauration
- [ ] Azure Site Recovery : configuration et basculement vers une région secondaire
- [ ] Rapports et alertes de sauvegarde

## Ce que tu peux sauter (profil data engineer)
- La théorie générale du cloud (IaaS, PaaS…), que tu connais.
- ADLS et le stockage blob en général : revois seulement la redondance, le SAS, le cycle de vie et AzCopy.

## Là où les data engineers perdent des points
- **Réseau** : peering non transitif, priorité des NSG, UDR, private vs service endpoint, DNS privé.
- **Identité** : portée et héritage RBAC, différence entre rôle Entra et rôle Azure.
- **Questions de syntaxe** : CLI, PowerShell, Bicep. Sache **lire** une commande, pas la réciter.
- **Limites** : quelles ressources se déplacent entre régions, combien de NIC selon la taille de VM, etc.

## Ressources
- Guide d'étude : https://learn.microsoft.com/credentials/certifications/resources/study-guides/az-104
- Practice assessment **gratuit** Microsoft : le nouveau est sur AI Skills Navigator (lien depuis la page de l'examen) ; l'ancien, sur Learn, n'est plus mis à jour
- Labs officiels : dépôt GitHub *MicrosoftLearning/AZ-104-MicrosoftAzureAdministrator*
- Examens blancs : MeasureUp (fournisseur officiel)
- Exam sandbox Microsoft pour s'entraîner à l'interface

## Fiches par topic
> Chaque fiche a été validée contre Microsoft Learn (déc. 2026 ; guide d'étude mis à jour le 30 nov. 2026, compétences inchangées depuis le 17 avril 2026). Elle contient : ce qu'il faut maîtriser, une mind map, des cheat codes, les pièges, un **lab guidé** en Azure CLI (coût estimé et nettoyage), 12 questions au format Microsoft avec explications, un auto-test et les sources.
>
> **Organisation des fiches** : chaque topic s'ouvre sur « **Le principe** » (une phrase, une image, la question à se poser, puis un arbre de décision) ; ses chiffres clés sont réunis dans « **Chiffres à connaître** » (section des cheat codes). Dans les fiches détaillées, les sections marquées « **(approfondissement)** » se sautent en révision de dernière minute.

**Fiches détaillées par sujet** : chaque branche de mind map a sa propre fiche, dans le sous-dossier du même nom (ex. `topics/04-reseau/05-acces-prive.md`). Elle contient l'essentiel en 5 lignes, une section détaillée par sous-nœud (SKU et limites chiffrées, rôles RBAC, commandes Azure CLI / PowerShell / Bicep, arbres de décision), des tableaux de décision, les pièges, 9 à 10 questions flash et les sources. 26 fiches au total. Les liens sont en tête de chaque fiche de topic, section « Fiches détaillées par sujet ». Usage conseillé : lire la fiche de topic, puis la fiche détaillée de chaque sujet raté au diagnostic ou à l'examen blanc.

| Topic | Fiches détaillées |
|---|---|
| [1. Identités et gouvernance (20–25 %)](topics/01-identites-gouvernance.md) | 4 : Entra ID, Azure RBAC, gouvernance, coûts |
| [2. Stockage (15–20 %)](topics/02-stockage.md) | 3 : accès, compte, données |
| [3. Compute (20–25 %)](topics/03-compute.md) | 4 : ARM et Bicep, VM, conteneurs, App Service |
| [4. Réseau virtuel (15–20 %)](topics/04-reseau.md) | 8 : VNet et sous-réseaux, peering, UDR, NSG/ASG, accès privé, DNS, Load Balancer, Network Watcher |
| [5. Monitoring et sauvegarde (10–15 %)](topics/05-monitoring-sauvegarde.md) | 7 : Azure Monitor, alertes, insights et réseau, coffres, restauration, Site Recovery, rapports et alertes backup |

## Révision et entraînement
- [Examen blanc](examen-blanc.md) : 50 questions selon les pondérations officielles (QCM, choix multiples, séries oui/non, étude de cas, ordonnancement, code à compléter), avec corrigé et explications sourcées
- [Fiche de synthèse](fiche-synthese.md) : les principes en une page, les réflexes, la carte des chiffres, les retraits et renommages, les commandes et les pièges, à relire à J-2
- [Révision express J-1](revision-express.md) : une page à relire la veille
- [Stickers](stickers.md) : un post-it par topic, ce qu'il faut apprendre et ne pas oublier
- [Glossaire](glossaire.md) : les termes de l'examen par domaine
