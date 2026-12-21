# Continuité d'activité — 15–20 %
> AZ-305 · [Programme](../README.md) · [Suivi](../suivi.md)

> Guide d'étude vérifié le 20/12/2026 : compétences **au 17 avril 2026**, inchangées (page mise à jour le 30/11/2026, change log « Minor » sur le seul profil d'audience). Domaine 3 = 4 bullets « backup and disaster recovery » + 3 bullets « high availability ».

## Fiches détaillées par sujet

- [Objectifs de continuité : RPO, RTO, SLA composite](03-continuite/01-objectifs.md) — RPO/RTO, HA vs DR vs sauvegarde, modèles multi-région, cinq calculs de SLA composite pas à pas, paires de régions, FMA et exercices de DR
- [Azure Site Recovery](03-continuite/02-site-recovery.md) — A2A (cache, points de récupération, matrice), zone-to-zone, appliance modernisée VMware, Hyper-V, recovery plans, test failover, SLA, ASR vs Backup
- [Azure Backup](03-continuite/03-azure-backup.md) — Recovery Services vault vs Backup vault, Standard vs Enhanced, Disk Backup, soft delete, immutable vault, MUA, CRR, MARS/MABS/DPM
- [Sauvegarde et reprise des bases de données](03-continuite/04-bases-de-donnees.md) — PITR, LTR, failover groups et listeners, active geo-replication, geo-restore, PostgreSQL, Cosmos DB continuous vs periodic
- [Protection des données non structurées](03-continuite/05-non-structure.md) — soft delete, versioning, PITR de blobs, operational vs vaulted, ADLS et Azure Files, redondance ≠ sauvegarde, immutabilité, failover client
- [Haute disponibilité](03-continuite/06-ha.md) — VMs et zones, VMSS Flexible, App Service zone-redundant, SQL zone-redundant, Cosmos DB multi-région, RA-GZRS, routage global

## Ce qu'il faut maîtriser

### Les notions qui pilotent tout (Well-Architected, pilier Reliability)
- **RPO** (Recovery Point Objective) = perte de données maximale acceptable, mesurée en temps → choix de la **fréquence** de sauvegarde ou du mode de **réplication** (synchrone = RPO 0, asynchrone = RPO > 0).
- **RTO** (Recovery Time Objective) = durée maximale d'indisponibilité acceptable → **restaurer** (lent) ou **basculer** (rapide).
- **SLA** = contrat Microsoft (crédits de service) ; **SLO** = ton objectif interne ; **MTTR / MTBF** = temps moyen de réparation / entre pannes.
- **HA** (même région, zones) ≠ **DR** (autre région) ≠ **Backup** (retour dans le passé : suppression, corruption, ransomware, rétention légale). Un design complet combine souvent les trois.
- **Failure mode analysis (FMA)** (WAF RE:03) : décomposer la charge en flux critiques → lister dépendances (fortes/faibles) → pour chaque composant, évaluer les modes de panne (zone, région, service, DDoS, mauvaise config, erreur humaine, maintenance, surcharge) → probabilité, **blast radius**, détection, mitigation (redondance ou **mode dégradé**).
- **Tiers de criticité** (WAF RE:09) : classer les charges (*mission-critical*, *business-critical*, *business operational*…) → chaque tier a son RPO/RTO, son budget et son **ordre de reprise** (bases avant les apps).
- **DR drills** : test failover, exercices sur table, drills en prod ; plan de **failback** distinct du plan de failover.

Règle de décision :
- Suppression accidentelle, corruption, ransomware, rétention légale → **Backup** (points de restauration, immuabilité).
- Panne de zone → **availability zones** / services **zone-redundant**.
- Panne de région avec RTO de minutes → **réplication + failover** (Site Recovery, failover groups, Cosmos multi-région, GZRS).
- Panne de région, RTO de plusieurs heures acceptable et **coût minimal** → **restauration géo** (geo-restore, Cross Region Restore).

### Régions : pairs et non appariées
- **Region pair** (ex. West Europe ↔ North Europe) : mises à jour **séquentielles**, région **prioritaire** à la reprise lors d'une panne géographique, résidence des données (même géographie, sauf exceptions comme Brazil South → South Central US).
- Services qui **dépendent** du pair : **GRS/GZRS** du stockage, geo-restore SQL / PostgreSQL (geo-redundant backup), Cross Region Restore d'Azure Backup, backups périodiques Cosmos DB.
- Beaucoup de régions récentes sont **non appariées** (Italy North, Poland Central, Spain Central, Israel Central, Mexico Central…) : elles misent sur les **zones** ; pour le DR, choisir des services qui répliquent vers **n'importe quelle région** (ASR, failover groups, Cosmos DB, object replication).
- Certaines régions paires sont **à accès restreint** (France South, Germany North, Norway West, Switzerland West…).
- Déployer dans un pair ne donne **aucun** DR automatique ; ne jamais compter sur un failover géré par Microsoft.

### Reprise après sinistre Azure et hybride (Site Recovery)

| Scénario | Solution |
|---|---|
| VM Azure → autre région Azure, RTO faible | **Azure Site Recovery (ASR)** Azure-to-Azure (presque toute région cible, appairée ou non) |
| VM zonale → autre zone de la même région | ASR **zone-to-zone** (limitations, pour une app qui tourne dans une seule zone) |
| VMware / serveurs physiques on-prem → Azure | ASR **modernized** : **Azure Site Recovery replication appliance** + Mobility service sur chaque VM |
| Hyper-V on-prem → Azure | **ASR** (avec ou sans VMM) |
| Orchestrer l'ordre de démarrage multi-tiers, scripts, runbooks, pauses manuelles | **Recovery plans** ASR |
| Tester le DR sans impact sur la prod | **Test failover** dans un VNet isolé |
| Retour à la normale | **Re-protect** puis **failback** |

- L'expérience **classic** VMware/physique (configuration server) n'est plus supportée depuis **mars 2026** : toute nouvelle protection passe par l'appliance modernisée.
- Points de récupération **crash-consistent toutes les 5 min** (non modifiable) ; **app-consistent** (VSS) toutes les 1 à 12 h si activé (désactivé par défaut) ; rétention des points 1 jour par défaut, **15 jours max**.
- **Multi-VM consistency** (replication group) : points cohérents entre plusieurs VMs (coût en performance).
- ASR = **DR** (basculer), pas un remplacement du **Backup** (rétention longue, retour arrière sur corruption). Les deux coexistent.
- Pas de compute payé dans la région cible avant le failover → profil **active-passive cold/warm standby** économique.
- RTO ASR : l'SLA Site Recovery annonce un RTO de **2 h** par instance protégée (à vérifier sur la page SLA for Online Services).
- Pour une **migration**, on recommande **Azure Migrate** (renommé **Azure Catalyst** en novembre 2026), pas ASR.
- **Confidential VMs** : **pas de support ASR** (et Azure Backup en preview seulement) → prévoir le DR par redéploiement IaC + réplication des données.

### Sauvegarde du compute (Azure Backup)

**Deux types de coffres**

| Coffre | Protège |
|---|---|
| **Recovery Services vault** | VMs Azure, SQL Server / SAP HANA dans une VM, Azure Files, agent **MARS**, **MABS**/DPM ; héberge aussi **ASR** |
| **Backup vault** | **Azure Disks**, **Blobs** (vaulted), **ADLS** (vaulted), Azure Database for **PostgreSQL** flexible (LTR), **AKS**, Cosmos DB |

**VM : Standard vs Enhanced policy**

| | Standard | Enhanced |
|---|---|---|
| Fréquence | 1/jour | Jusqu'à **toutes les 4 h** (4, 6, 8, 12, 24 h) |
| Instant restore (snapshots) | 1–5 jours | **1–30 jours**, snapshots en **ZRS** |
| Trusted Launch, Premium SSD v2, Ultra Disk | Trusted Launch seulement via CLI/PS/API récents ; pas Ultra ni Premium SSD v2 | **Oui** |
| Retour arrière | — | Enhanced → Standard **impossible** (migration Standard → Enhanced possible, aller simple) |

**Autres options**
- **SQL Server dans une VM** : sauvegarde *workload* SQL (logs fréquents, RPO ~15 min), pas la simple sauvegarde de VM.
- **Azure Disk Backup** (Backup vault) : snapshots incrémentaux **crash-consistent**, plusieurs par jour → un disque, pas une VM complète app-consistent.
- **Cross Region Restore (CRR)** : coffre en **GRS** + CRR activé → restaurer dans la **région appairée** à tout moment (drill compris), sans attendre une déclaration de panne. Redondance du coffre : LRS / ZRS / GRS.
- **On-prem** : **MARS agent** (fichiers, dossiers, état système Windows, sans serveur) ou **MABS** (Hyper-V, VMware, SQL, SharePoint, Exchange…, nécessite un serveur de sauvegarde).
- Vue centralisée : **Resiliency** (ex-Backup center / Business Continuity Center).

**Sécurité des sauvegardes (anti-ransomware)**
- **Soft delete** : imposé par défaut dans les régions publiques (non désactivable), **14 jours gratuits**, extensible jusqu'à **180 jours** ; s'applique aussi au coffre supprimé.
- **Immutable vault** : *Disabled* → *Enabled* (réversible) → **Enabled and locked** (irréversible, stockage WORM) ; bloque la suppression des points et la réduction de rétention. Ne couvre pas les sauvegardes **opérationnelles** (blobs, files, disks).
- **Multi-user authorization (MUA)** : opérations critiques protégées par un **Resource Guard**, idéalement dans un autre abonnement/tenant.
- Chiffrement **CMK**, RBAC (Backup Operator / Contributor), private endpoints.

### Sauvegarde des bases de données

**Azure SQL Database / Managed Instance** (sauvegardes automatiques : full hebdo, différentielle toutes les 12 ou 24 h, log toutes les 5–10 min)

| Besoin | Fonction | RPO / RTO indicatifs |
|---|---|---|
| Revenir à un instant précis (erreur humaine) | **PITR** : rétention 1–35 jours (7 par défaut ; Basic : 7 max) | Restauration en **nouvelle** base ; RPO ≈ 5–10 min |
| Rétention réglementaire de plusieurs années | **LTR** : full backups conservées jusqu'à **10 ans** (politique W/M/Y + WeekOfYear), immuables possibles | — |
| Restaurer une base supprimée | PITR (si le serveur existe) ou LTR (même si le serveur est supprimé) | — |
| Panne régionale, coût minimal | **Geo-restore** depuis backups géo-redondants (GRS/GZRS) | Minutes à heures |
| Panne régionale, une base, plusieurs réplicas lisibles, même région possible | **Active geo-replication** (SQL Database uniquement) | RTO < 60 s, RPO ≥ 0 (asynchrone) |
| Panne régionale, **plusieurs bases ensemble**, **connection string inchangée** | **Failover groups** (SQL Database **et** Managed Instance) | RTO < 60 s, RPO ≥ 0 |

- Le nom « **auto-failover groups** » est devenu « **failover groups** » dans la doc.
- Failover groups = **listeners** `<fog>.database.windows.net` (read-write) et `<fog>.secondary.database.windows.net` (read-only), TTL DNS 30 s → pas de modification de l'app.
- Politique **customer-managed** (recommandée) : tu déclenches la bascule. **Microsoft-managed** : seulement pour une panne régionale massive, grace period ≥ **1 h**, tous les groupes de la région basculent → RTO ≥ 1 h.
- **Failover** (planifié, sans perte, primaire accessible) vs **forced failover** (perte possible, primaire inaccessible).
- Active geo-replication : jusqu'à 4 secondaires, même région possible ; **pas** de bascule groupée ni d'endpoint stable. Failover groups : secondaire dans une **autre** région (plusieurs secondaires = preview).
- Secondaire réservé au DR → **license-free standby replica** (vCore) pour réduire le coût (non lisible).
- Le secondaire créé par un failover group n'est **pas** zone-redundant par défaut (sauf Hyperscale) : l'activer après.
- Configurer la **même politique LTR** sur le secondaire (pas de coût tant qu'il reste secondaire).
- Redondance du **stockage des backups** : LRS, ZRS, GRS (défaut), GZRS. Résidence stricte → LRS/ZRS, mais alors **pas de geo-restore**.
- **SQL MI** : PITR 1–35 j, LTR 10 ans, failover groups ; **pas** d'active geo-replication.
- **SQL Server on VM** : Azure Backup (workload SQL) ou backup natif vers URL ; DR via **Always On AG** multi-région ou ASR.

**Azure Database for PostgreSQL flexible server**
- Backups auto (snapshots + WAL), PITR **7 à 35 jours**, RPO jusqu'à ~5 min ; stockage ZRS (ou LRS si pas de zones).
- **Geo-redundant backup** (choix à la création seulement) → geo-restore vers la région appairée, RPO jusqu'à **1 h** ; sinon **geo-replicas** (n'importe quelle région) + virtual endpoints.
- Au-delà de 35 jours : **LTR via Azure Backup** (Backup vault) jusqu'à **10 ans**.
- HA : **zone-redundant** (standby dans une autre zone) ou same-zone.

**Cosmos DB**

| | Continuous backup | Periodic backup |
|---|---|---|
| Restauration | Self-service, à la seconde, portail/CLI/PS/ARM | **Ticket au support** |
| Fenêtre | Tiers **7 jours** (stockage gratuit), **30 jours**, **35 jours** | Défaut : toutes les **4 h**, 2 copies gardées (intervalle et rétention configurables) |
| Cible | Nouveau compte, ou compte existant (bases/conteneurs supprimés) | Nouveau compte |
| Coût | Restauration toujours facturée ; stockage facturé en 30/35 j | 2 copies gratuites |
| Limites | Pas d'API Cassandra ; ne restaure pas firewall/RBAC/régions | Backups en GRS vers la région appairée |

- Passer de periodic à continuous est possible (migration à sens unique, à vérifier pour le retour).

### Sauvegarde des données non structurées

| Besoin | Fonction |
|---|---|
| Récupérer un blob/conteneur supprimé | **Soft delete** blob / container |
| Revenir à une version précédente après écrasement | **Versioning** |
| Remettre des block blobs à un instant T | **Point-in-time restore** (s'appuie sur soft delete + versioning + change feed) |
| Backup **local** au compte, géré, continu | Azure Backup **operational** (blobs) : PITR jusqu'à **360 jours** + **delete lock** sur le compte |
| Backup **hors compte**, survit à la suppression du compte, rétention longue | Azure Backup **vaulted** (Backup vault) : quotidien/hebdo, jusqu'à **10 ans**, restauration vers **un autre** compte |
| ADLS Gen2 (HNS) | **Vaulted backup ADLS** (Backup vault, 10 ans, régions limitées) ; failover planifié/non planifié supporté |
| Copie asynchrone vers un autre compte/région | **Object replication** (block blobs ; ≠ backup) |
| Conformité WORM (« ne pas modifier ni supprimer pendant N ans ») | **Immutability policies** (time-based / legal hold) |
| Azure Files | **Share snapshots** + Azure Backup (**snapshot** tier ou **vaulted** tier hors compte, CRR) ; soft delete des partages |

- Les nouvelles politiques de backup blob incluent toujours le **vaulted** (operational seul n'est plus créable).
- La **redondance (GRS…) n'est pas une sauvegarde** : une suppression ou un chiffrement par ransomware est répliqué.

**Redondance du stockage et failover**

| Exigence | Choix |
|---|---|
| Coût minimal, données reconstructibles | **LRS** (3 copies, 1 datacenter) |
| Survivre à une panne de zone, données dans la région | **ZRS** |
| Survivre à une panne de région | **GRS** (LRS + copie async dans le pair) |
| Région + zone | **GZRS** |
| Lire pendant la panne régionale | **RA-GRS / RA-GZRS** (RA-GZRS = recommandation Microsoft pour la dispo max) |

- **Customer-managed planned failover** : les deux régions disponibles (drill, ouragan annoncé) → **sans perte**, la géo-redondance est conservée.
- **Customer-managed (unplanned) failover** : primaire indisponible → perte possible (voir **Last Sync Time**), compte converti en **LRS** dans la nouvelle région, géo à réactiver (coût de re-réplication) ; durée typique < 1 h.
- **Microsoft-managed failover** : région entière, cas extrêmes uniquement → ne pas s'en servir comme plan.
- Pas de failover client : comptes premium block blobs, comptes avec **object replication** (source/destination) pour le failover planifié, NFSv3, cloud endpoints **Azure File Sync**.

### Haute disponibilité du compute

| Option | Protège contre | SLA VM (SLA for Online Services) |
|---|---|---|
| VM unique, tous disques Premium SSD / Premium SSD v2 / Ultra | Panne matérielle (redémarrage) | 99,9 % |
| **Availability set** (fault/update domains) | Panne de rack, maintenance | 99,95 % |
| **≥ 2 VMs sur ≥ 2 availability zones** | Perte d'un datacenter/zone | 99,99 % |
| Multi-région + Front Door / Traffic Manager + ASR | Perte de région | Selon architecture |

- **VMSS Flexible** réparti sur les zones + Load Balancer Standard / Application Gateway v2 zone-redundant = HA scalable (recommandé plutôt qu'availability sets pour du neuf).
- Une VM **zonale** seule n'est **pas** résiliente à la panne de sa zone (zone resilience for VMs = preview).
- PaaS : activer la **zone redundancy** (App Service, AKS, Container Apps, Functions Premium/Flex…) plutôt que gérer des VMs.
- **App Service** : zone redundancy sur **Premium v2 à v4** (ASE v3 / Isolated v2 : zone redundancy aussi, à vérifier sur la page de fiabilité ASE), **minimum 2 instances**, pas de surcoût par instance (mais 2 instances facturées au minimum), activable sur un plan existant si son *scale unit* le supporte, sinon redéployer sur un nouveau plan. App Service est **mono-région** : multi-région = plans dans 2 régions + Front Door/Traffic Manager + réplication des données. Backups App Service dès **Basic** ; les backups de bases liées ne seront plus supportés après le **31/03/2028**.
- Multi-région **actif-passif** → **Traffic Manager / Front Door** en routage **priorité** ; **actif-actif** → **Front Door** (HTTP, global) ou **cross-region Load Balancer** (L4).

**Stratégies multi-région (WAF : active-passive cold / warm standby)**

| Stratégie | Région secondaire | RTO | RPO | Coût |
|---|---|---|---|---|
| **Active-active** | Pleine capacité, sert du trafic | ~0 (reroutage) | ~0 à minutes (selon réplication) | €€€€ |
| **Active-passive warm standby** | Infra pré-déployée à capacité réduite, données répliquées | Minutes | Secondes–minutes | €€€ |
| **Pilot light** (terme non WAF ≈ warm minimal) | Seules les données répliquées + cœur minimal ; compute éteint/ASR | Dizaines de min–1 h | Minutes | €€ |
| **Active-passive cold standby** | Rien ou presque ; redéploiement IaC + restauration de backups | Heures | Heures (dernier backup) | € |

### Haute disponibilité du relationnel

| Besoin | Solution |
|---|---|
| Survivre à une panne de zone, RPO 0 | **Zone-redundant** SQL Database : General Purpose, Business Critical, Hyperscale (vCore) et Premium (DTU) — **pas** Basic/Standard ; RTO typiquement < 30 s |
| Zone redundancy sans surcoût | **Business Critical / Premium** (réplicas existants répartis sur les zones) |
| Lectures à décharger | Business Critical : **read scale-out** gratuit (jusqu'à 3 secondaires, quorum) |
| Survivre à une panne de région | **Failover groups** (ou active geo-replication) |
| SQL MI | Zone redundancy (GP/BC) + **failover group** |
| SQL on VM | **Always On availability groups** sur VMs en zones + réplica asynchrone dans une autre région |

### HA du semi-structuré et non structuré

| Besoin | Solution |
|---|---|
| Cosmos DB, panne de zone | **Availability zones** (zone redundancy) sur chaque région du compte |
| Cosmos DB, panne de région, lectures locales | **Multi-région** (1 région d'écriture) + **service-managed failover** (peut prendre ≥ 1 h → **forced failover / region offline** plus rapide) ou **per-partition automatic failover (PPAF)** |
| Cosmos DB, écritures locales partout, RTO quasi nul | **Multi-region writes** (hub region, conflits : last-writer-wins par défaut ou custom) ; **Strong impossible** |
| Storage, panne de zone | **ZRS** |
| Storage, panne de région + lecture continue | **RA-GZRS** (failover client pour reprendre l'écriture) |

**RPO Cosmos DB en cas de panne régionale (≥ 2 régions)** : **Strong = 0** ; **Bounded staleness = K/T** (minimum 100 000 opérations ou 300 s) ; **Session / Consistent prefix / Eventual < 15 min**.

**SLA Cosmos DB** (SLA for Online Services, à revérifier) : 1 région 99,99 % ; 1 région + zones 99,995 % ; multi-région 99,999 % en lecture ; multi-region writes 99,999 % lecture et écriture.

### Tableau maître : exigence RPO/RTO → solution

| Exigence | Solution type | RPO / RTO typiques | Coût |
|---|---|---|---|
| Panne de zone, RPO 0, RTO secondes | Services **zone-redundant** (SQL ZR, ZRS, Cosmos AZ, VMSS zones) | RPO 0 / RTO < 30 s (SQL) | € à €€ (BC ZR sans surcoût) |
| Panne de région, RTO ~0, écritures partout | **Active-active** : Front Door + Cosmos multi-region writes | RPO 0–15 min selon cohérence / RTO ~0 | €€€€ |
| Base SQL, RTO < 1 min, RPO secondes | **Failover groups** / active geo-replication | RPO ≥ 0 / RTO < 60 s | €€€ (standby license-free pour réduire) |
| VMs, RPO minutes, RTO < 1–2 h | **ASR** Azure-to-Azure ou on-prem → Azure | Crash-consistent / 5 min / RTO minutes–2 h | €€ (licence par instance + stockage, compute payé au failover) |
| PaaS DB, RPO ~1 h, RTO heures | **Geo-restore** (SQL, PostgreSQL geo-redundant backup) | RPO minutes–1 h / RTO minutes–heures | € |
| VMs, RPO 4–24 h, RTO heures | **Azure Backup** (Enhanced 4 h / Standard 24 h) + **CRR** | RPO 4–24 h / RTO heures | € |
| Stockage, panne de région | **GRS/GZRS** + failover client | RPO = Last Sync Time / RTO < 1 h typique | €–€€ |
| Conformité 7–10 ans | **LTR** SQL, **vaulted** backup, immutable vault, immutability policies | n/a | € (archive) |

### Décision : Backup vs ASR vs geo-replication vs failover groups

| Critère | Azure Backup | ASR | Active geo-replication | Failover groups |
|---|---|---|---|---|
| Cible | VMs, disques, fichiers, SQL/HANA VM, blobs | VMs (Azure, VMware, Hyper-V, physique) | 1 base SQL Database | Groupe de bases SQL DB ou MI |
| Protège contre | Suppression, corruption, ransomware, rétention | Panne de région / site | Panne de région | Panne de région |
| RPO | Heures (4–24 h VM, ~15 min SQL VM) | Minutes | Secondes (async) | Secondes (async) |
| RTO | Heures | Minutes–2 h | < 60 s | < 60 s |
| Endpoint stable | n/a | Non (DNS/Front Door à prévoir) | Non | **Oui** (listeners) |
| Rétention longue | **Oui** (jusqu'à 99 ans VM, 10 ans blobs) | Non (15 j max de points) | Non | Non |

### Décision : options Cosmos DB multi-région

| Option | Écritures | RPO région | RTO région | Coût / remarque |
|---|---|---|---|---|
| 1 région + AZ | 1 région | Perte possible si désastre irréversible | Attente du service | Le moins cher, 99,995 % |
| Multi-région, 1 écriture, service-managed failover | 1 région | Selon cohérence | Peut dépasser 1 h (forced failover plus rapide) | RU × régions |
| Multi-région + PPAF | 1 région | Selon cohérence | Automatique par partition | RU × régions |
| Multi-region writes | Toutes | < 15 min (pas de Strong) | ~0, routage SDK | Le plus cher, gestion des conflits |

### Calculs de SLA composites (méthode d'examen)
- **En série** (chaque composant est requis) : multiplier les SLA. Le composite est **inférieur** au plus faible.
- **En redondance** (N instances indépendantes, une suffit) : `1 − (1 − SLA)^N`.
- **Multi-région** : calculer la pile d'une région `R`, puis `1 − (1 − R)²`, puis multiplier par les composants **globaux** en série (Front Door, Traffic Manager, DNS).
- Repère d'indisponibilité par mois : 99,9 % ≈ 43 min ; 99,95 % ≈ 22 min ; 99,99 % ≈ 4,3 min ; 99,999 % ≈ 26 s.

**Calcul 1 — série** : Front Door 99,99 % → App Service 99,95 % → SQL Database 99,99 %
`0,9999 × 0,9995 × 0,9999 = 0,99930` → **99,93 %** (≈ 30 min/mois). Plus faible que chaque maillon.

**Calcul 2 — redondance dans un tier** : Load Balancer 99,99 % → VMs → SQL 99,99 %
- 1 VM à 99,9 % : `0,9999 × 0,999 × 0,9999 = 0,99880` → **99,88 %**.
- 2 VMs à 99,9 % (supposées indépendantes) : tier VM = `1 − 0,001² = 0,999999` ; composite `0,9999 × 0,999999 × 0,9999 = 0,99980` → **99,98 %**. Le maillon faible devient le LB et la base.

**Calcul 3 — multi-région** : chaque région = App Service 99,95 % × SQL 99,99 % = `0,99940` ; deux régions : `1 − (0,00060)² = 0,99999964` ; × Front Door 99,99 % → `0,99990` → **≈ 99,99 %**. Le point d'entrée global plafonne le résultat.

### Mots-clés → réponse (domaine continuité)

| Mot-clé dans l'énoncé | Réponse probable |
|---|---|
| « accidental deletion », « ransomware », « previous version » | Soft delete, versioning, Azure Backup, immutable vault — **pas** GRS |
| « retain for 7 years », « compliance », « audit » | **LTR** (SQL), **vaulted** backup, **immutability policy** (blob WORM) |
| « several databases fail over together », « no connection string change » | **Failover group** |
| « readable secondary in the same region », « up to four secondaries » | **Active geo-replication** |
| « SQL Managed Instance » + « another region » | **Failover group** (seule option) |
| « minimize cost » + « RTO hours » | **Geo-restore**, Azure Backup + CRR, cold standby |
| « on-premises VMware/Hyper-V/physical » + « fail over to Azure » | **ASR** (replication appliance modernisée) |
| « startup order », « scripts during failover » | **Recovery plan** |
| « test DR without affecting production » | **Test failover** (VNet isolé) / planned failover storage |
| « files and folders on-premises », « no backup server » | **MARS agent** |
| « Hyper-V/VMware/SQL/Exchange on-prem, centralized » | **MABS** |
| « backup every 4 hours », « Trusted Launch », « Ultra Disk » | **Enhanced policy** |
| « restore in the secondary region at any time » | **Cross Region Restore** (coffre GRS) |
| « nobody can delete backups, irreversible » | **Immutable vault locked** |
| « second approval for critical backup operations » | **MUA + Resource Guard** |
| « datacenter failure », « zone failure » | **Availability zones**, ZRS, zone-redundant SQL |
| « rack failure », « planned maintenance » (VM legacy) | **Availability set** |
| « read during regional outage » | **RA-GRS / RA-GZRS** |
| « data must stay in the region » + zone failure | **ZRS** (pas GRS) |
| « write in multiple regions », « lowest write latency worldwide » | Cosmos **multi-region writes** |
| « RPO 0 » + Cosmos multi-région | **Strong** (1 région d'écriture) |
| « point in time restore » Cosmos, « self-service » | **Continuous backup** |
| « RTO under 60 seconds » SQL | Failover group / geo-replication |
| « zone failure » + SQL « no extra cost » | **Business Critical zone-redundant** |

## Mind map
```mermaid
mindmap
  root((Continuité))
    Objectifs
      RPO perte de données
      RTO durée interruption
      HA DR Backup
      SLA composite multiplier
    Site Recovery
      Azure vers Azure
      Appliance modernisée VMware
      Recovery plans
      Test failover isolé
    Azure Backup
      Recovery Services vault
      Backup vault
      Enhanced toutes les 4h
      Immuable plus MUA
      Cross Region Restore
    Bases de données
      PITR 1 à 35 jours
      LTR 10 ans
      Failover groups listener
      Geo-restore économique
      Cosmos continu 7 30 35
    Non structuré
      Soft delete versioning
      Blob operational vs vaulted
      Redondance pas backup
      Failover client GRS
    HA
      VM zones 99.99
      VMSS Flexible zones
      SQL zone-redundant
      Cosmos multi-région
      RA-GZRS lecture continue
```

## Cheat codes
- **« RPO = Perte, RTO = Temps »** → P comme Point (dans le passé), T comme Temps d'arrêt.
- **« Backup remonte le temps, Site Recovery change de lieu. »**
- **« Failover Group = Groupe + même adresse »** → plusieurs bases, listener inchangé, marche aussi pour MI.
- **« Geo-replication = Solo, et SQL DB seulement »** → base par base, jusqu'à 4 réplicas, même région possible, pas pour MI.
- **« 7 – 35 – 10 »** → PITR 7 j par défaut, 35 j max, LTR 10 ans (SQL **et** PostgreSQL via Azure Backup).
- **« Cosmos 7-30-35 »** → continuous backup : 7 j gratuit, 30 ou 35 j payants ; periodic = 4 h, 2 copies, ticket support.
- **« 9-95-99 »** → VM seule 99,9 %, availability set 99,95 %, zones 99,99 %.
- **« Série = multiplier, redondance = 1 − produit des échecs »**.
- **« Redondance ≠ Sauvegarde »** → une suppression est répliquée partout.
- **« RS vault pour les Anciens, Backup vault pour les Nouveaux »** → VM/SQL/Files/MARS/ASR vs Disks/Blobs/ADLS/AKS/PostgreSQL.
- **« Coût minimal + RTO en heures → restaurer ; RTO en minutes → répliquer. »**
- **« 5 minutes ASR »** → crash-consistent toutes les 5 min, points gardés 15 j max.
- **« Unplanned = LRS »** → après un failover client non planifié, le compte redevient LRS.

## Pièges d'examen
- **GRS comme réponse à « suppression accidentelle »** : faux, il faut soft delete / versioning / Backup.
- **Active geo-replication pour Managed Instance** : non supporté → **failover groups**.
- **« Connection string inchangée »** → failover groups, pas active geo-replication.
- **Microsoft-managed failover policy** pour un RTO court : faux, grace period ≥ 1 h et bascule de toute la région → **customer-managed**.
- **ASR pour une rétention de 7 ans** : faux, ASR garde 15 j de points max → Azure Backup / LTR / vaulted.
- **Availability set vs zones** : « panne d'un datacenter entier » → zones ; l'availability set protège seulement dans un datacenter.
- **Une VM zonale = HA** : faux, il faut ≥ 2 instances dans ≥ 2 zones.
- **Azure Disk Backup** pour une VM avec appli : crash-consistent seulement ; VM complète app-consistent → sauvegarde de VM.
- **Geo-restore + stockage de backup LRS/ZRS** : impossible, geo-restore exige un stockage de backup géo-redondant.
- **PostgreSQL geo-redundant backup activé après création** : impossible, choix à la création seulement.
- **Cosmos Strong + multi-region writes** : combinaison impossible.
- **Cosmos session consistency pour un RPO de 5 min** : non garanti (RPO < 15 min) → bounded staleness avec T = 300 s (minimum autorisé en multi-région) ou strong.
- **Cosmos periodic backup pour une restauration self-service à la seconde** : faux, c'est **continuous**.
- **Zone redundancy en SQL Standard/Basic (DTU)** : non supportée → General Purpose vCore ou Premium/BC.
- **Soft delete = immuabilité** : non ; soft delete expire (14–180 j), seul l'**immutable vault locked** empêche la suppression avant échéance.
- **Failover client non planifié = sans perte** : faux, perte depuis le Last Sync Time et passage en LRS ; le **planned failover** est sans perte.
- **SLA composite** : en série, le total est **plus bas** que le plus faible maillon ; ajouter de la redondance n'aide que le tier concerné.
- **Region pair obligatoire pour le DR** : faux, ASR, failover groups et Cosmos DB fonctionnent entre régions non appariées.
- **App Service zone-redundant en Standard** : non → Premium v2/v3/v4 (minimum 2 instances). **ASR pour une confidential VM** : non supporté.

## Exercice d'architecture

**Durée : 45–60 min.** Lis l'énoncé, prends tes décisions par écrit, puis compare avec la solution.

### Étude de cas : Fabrikam Freight

**Contexte.** Fabrikam Freight (transport et logistique, 3 000 employés) exploite toutes ses charges dans **West Europe**. Le CTO veut un plan de continuité validé avant l'audit annuel. Région secondaire autorisée : **North Europe** (région appairée). Les données doivent rester dans l'UE.

**Charges existantes**

| Charge | Composants | Criticité |
|---|---|---|
| **Order Platform** (prise de commande, suivi client) | 6 VMs Windows (API web stateless) derrière un Load Balancer ; **Azure SQL Database** (3 bases sur un même serveur logique, vCore Business Critical) ; **Azure Cosmos DB for NoSQL** (événements de suivi des colis, 2 To, cohérence Session, 1 région) | **Tier 1** : RPO **5 min**, RTO **1 h** |
| **Fleet Maintenance** (appli métier interne) | 4 VMs (dont 2 Trusted Launch) avec une appli maison et SQL Server 2022 installé dans une VM | **Tier 2** : RPO **24 h**, RTO **24 h** |
| **Archive documentaire** | 400 To de bons de livraison scannés dans un compte **Blob Storage** (LRS), lus moins d'une fois par an | Archive |

**Exigences**
1. Order Platform doit survivre à la **perte d'un datacenter** de West Europe **sans intervention manuelle**.
2. Order Platform doit pouvoir être relancé dans North Europe en cas de **panne régionale** dans le respect du tier 1.
3. Les sauvegardes des bases de commandes doivent être conservées **7 ans** (réglementation) et ne doivent pas pouvoir être supprimées, même par un administrateur compromis.
4. Les documents archivés doivent être conservés **7 ans** en mode non modifiable et survivre à une panne régionale.
5. Fleet Maintenance : **coût minimal** ; aucune VM ne doit tourner en permanence dans North Europe pour cette charge.
6. Une restauration d'une base Cosmos DB à un instant précis (erreur de déploiement) doit être possible **sans ticket au support** sur les 30 derniers jours.
7. Les applications ne doivent pas changer de chaîne de connexion SQL après une bascule régionale.
8. **Minimiser les coûts** chaque fois que plusieurs solutions satisfont une exigence.

**Questions (décisions à prendre)**
- **D1.** HA intra-région du tier web de l'Order Platform.
- **D2.** DR régional du tier web de l'Order Platform.
- **D3.** HA et DR des 3 bases Azure SQL Database.
- **D4.** Rétention 7 ans des bases de commandes.
- **D5.** HA, DR et backup de Cosmos DB (attention au RPO de 5 min).
- **D6.** Protection de Fleet Maintenance (VMs + SQL Server dans la VM).
- **D7.** Protection de l'archive documentaire.
- **D8.** Sécurisation des sauvegardes contre la suppression malveillante.
- **Calcul.** SLA composite du chemin critique de l'Order Platform en région primaire, avec les valeurs fournies : Front Door 99,99 % ; Load Balancer Standard 99,99 % ; VMs sur ≥ 2 zones 99,99 % ; SQL Database Business Critical zone-redundant 99,995 % ; Cosmos DB multi-région 99,999 %. L'objectif métier est 99,95 %. Est-il atteint ?

<details><summary>Solution détaillée</summary>

**D1 — VMSS Flexible réparti sur 3 zones + Load Balancer Standard zone-redundant.**
- Pourquoi : le tier web est stateless, les zones protègent contre la perte d'un datacenter avec un basculement automatique via les sondes du LB (exigence 1), SLA 99,99 %.
- Pourquoi pas un **availability set** : protège seulement contre une panne de rack dans un datacenter.
- Pourquoi pas **ASR zone-to-zone** : bascule manuelle et RTO de minutes, pas « sans intervention ».

**D2 — Azure Site Recovery Azure-to-Azure vers North Europe + recovery plan, et Azure Front Door (routage priorité) devant les deux régions.**
- Pourquoi : RPO en minutes (points crash-consistent toutes les 5 min), RTO compatible avec 1 h, aucun compute payé avant le failover (profil warm/pilot light économique). Le recovery plan ordonne le démarrage et lance les scripts (mise à jour de l'origine Front Door). Comme le tier est stateless, une alternative valable est un **VMSS à 0 instance pré-déployé par IaC** dans North Europe et monté en charge au failover.
- Pourquoi pas **active-active** : double le compute permanent, contraire à l'exigence 8.
- Pourquoi pas **Azure Backup + CRR** : RTO de plusieurs heures, RPO de 4–24 h → hors tier 1.

**D3 — SQL Database Business Critical zone-redundant + failover group (politique customer-managed) vers North Europe ; secondaire en license-free standby replica si aucune lecture n'y est faite.**
- Pourquoi : zone redundancy sans surcoût en Business Critical (RPO 0, RTO < 30 s) ; le failover group bascule les **3 bases ensemble** avec des listeners stables (exigence 7), RTO < 60 s et RPO de quelques secondes ≤ 5 min. Activer la zone redundancy sur le secondaire après création.
- Pourquoi pas **active geo-replication** : base par base, la chaîne de connexion change.
- Pourquoi pas **geo-restore** : RTO et RPO de minutes à heures, pas garanti sous 1 h / 5 min.
- Pourquoi pas la politique **Microsoft-managed** : grace period ≥ 1 h et décision hors de ton contrôle.

**D4 — Long-term retention (LTR) Azure SQL, par ex. W=4, M=12, Y=7, backups LTR immuables ; même politique LTR sur le secondaire du failover group.**
- Pourquoi : LTR garde jusqu'à 10 ans des full backups, à bas coût, survit même à la suppression du serveur ; l'immuabilité LTR répond à « ne doit pas pouvoir être supprimé ».
- Pourquoi pas **PITR** : 35 jours max.
- Pourquoi pas **ASR** : 15 jours de points max, ce n'est pas une sauvegarde.

**D5 — Cosmos DB : ajouter North Europe (1 région d'écriture), zone redundancy dans chaque région, service-managed failover (ou PPAF) avec procédure de forced failover ; passer en cohérence Bounded staleness avec T = 300 s ; continuous backup 30 jours.**
- Pourquoi : la cohérence **Session** donne un RPO régional < 15 min, donc **pas garanti à 5 min** ; Bounded staleness réglé au minimum autorisé en multi-région (T = 300 s, K = 100 000) borne le RPO à 5 min (Strong donnerait RPO 0 mais avec plus de latence d'écriture). Les zones couvrent l'exigence 1. Continuous 30 j = restauration self-service à la seconde (exigence 6).
- Pourquoi pas **multi-region writes** : Strong impossible, coût plus élevé, RTO ~0 non exigé.
- Pourquoi pas **periodic backup** : restauration par ticket au support.
- Pourquoi pas **continuous 7 jours** (gratuit) : fenêtre trop courte pour 30 jours.

**D6 — Azure Backup dans un Recovery Services vault GRS avec Cross Region Restore : politique Standard (1/jour) pour les VMs classiques, Enhanced pour les 2 VMs Trusted Launch ; sauvegarde workload SQL Server in VM pour la base.**
- Pourquoi : RPO 24 h et RTO 24 h satisfaits par une restauration ; CRR permet de restaurer dans North Europe sans VM permanente (exigence 5) ; Trusted Launch passe par l'Enhanced policy (portail) ; le backup workload SQL donne des restaurations cohérentes au niveau transactionnel.
- Pourquoi pas **ASR** : licence par instance et réplication continue, inutile pour un RPO de 24 h.
- Pourquoi pas **MABS** : il faudrait gérer un serveur de sauvegarde pour des VMs déjà dans Azure.

**D7 — Archive : passer le compte en GRS, lifecycle management vers le tier Cold/Archive, time-based immutability policy de 7 ans (WORM) sur le conteneur, soft delete activé.**
- Pourquoi : l'immuabilité WORM répond à « non modifiable 7 ans » ; GRS protège contre la panne régionale au moindre coût (pas besoin de RA : lecture rarissime) ; les tiers froids réduisent fortement le coût de 400 To.
- Pourquoi pas **RA-GZRS** : plus cher, la lecture pendant une panne n'est pas exigée.
- Pourquoi pas **vaulted backup** seul : une seconde copie de 400 To dans le coffre double le coût de stockage, sans apporter le WORM sur les données sources.
- Pourquoi pas **LRS** actuel : ne survit pas à une panne régionale.

**D8 — Immutable vault *Enabled and locked* sur les coffres + multi-user authorization (Resource Guard dans un abonnement séparé géré par l'équipe sécurité) ; soft delete porté à 30–180 jours.**
- Pourquoi : le verrouillage est irréversible et bloque suppression et réduction de rétention ; MUA ajoute une approbation tierce pour les opérations critiques ; le soft delete couvre les erreurs.
- Pourquoi pas un **resource lock** seul : un administrateur Owner peut le retirer et il ne protège pas les points de restauration.

**Calcul SLA (chemin série en région primaire)**
`0,9999 (Front Door) × 0,9999 (LB) × 0,9999 (VMs zones) × 0,99995 (SQL BC ZR) × 0,99999 (Cosmos)`
= `0,99970 × 0,99995 × 0,99999` ≈ **0,99964 → 99,96 %**, soit environ **16 min** d'indisponibilité par mois.
→ L'objectif de 99,95 % est **atteint**. Le maillon limitant est le cumul des trois composants à 99,99 % ; ajouter la région North Europe (D2) améliore la disponibilité réelle mais le SLA contractuel d'ASR ne s'additionne pas comme une redondance active.

</details>

## Questions d'entraînement

**Q1.** *(Skill : Recommend a recovery solution for Azure and hybrid workloads that meets recovery objectives)*
Contoso has 120 VMware VMs on-premises. In a disaster, the VMs must run in Azure within 2 hours, with no more than 15 minutes of data loss. The database tier must start before the web tier. What should you recommend?
- A. Azure Backup with the MARS agent and a restore runbook
- B. Azure Site Recovery with the replication appliance and a recovery plan
- C. Azure Migrate server migration with a scheduled cutover
- D. Microsoft Azure Backup Server (MABS) with Cross Region Restore

<details><summary>Réponse</summary>

**B.** ASR réplique en continu (points toutes les 5 min, RPO en minutes) via l'appliance modernisée, et le **recovery plan** ordonne le démarrage (groupes, scripts). A : MARS protège fichiers et dossiers, pas des VMs entières, et un restore ne tient pas 2 h pour 120 VMs. C : Azure Migrate sert à migrer une fois, pas à faire du DR répétable avec failback. D : MABS sauvegarde (RPO de l'ordre de la journée) et CRR concerne les coffres Azure, pas un DR on-prem → Azure.
</details>

**Q2.** *(Skill : Recommend a backup and recovery solution for databases)*
You have 25 Azure SQL databases on one logical server. They must fail over together to another region during an outage, and the application connection strings must not change. You need to minimize administrative effort. What should you use?
- A. Active geo-replication for each database
- B. A failover group with a customer-managed failover policy
- C. Geo-restore from geo-redundant backup storage
- D. Zone-redundant configuration on each database

<details><summary>Réponse</summary>

**B.** Le failover group bascule un ensemble de bases et fournit des **listeners** stables. La politique customer-managed est la recommandation Microsoft. A : base par base, pas d'endpoint stable, 25 bascules à piloter. C : RTO en heures et nouveau nom de serveur. D : protège contre une panne de **zone**, pas de région.
</details>

**Q3.** *(Skill : Recommend a backup and recovery solution for unstructured data)*
A storage account contains block blobs. You must (1) restore any blob to its state at any point in the last 14 days, (2) protect the data if the storage account itself is deleted by a compromised administrator, and (3) keep monthly copies for 5 years. Which two actions should you perform? Each correct answer presents part of the solution.
- A. Configure Azure Backup operational backup with a 14-day retention
- B. Configure Azure Backup vaulted backup with a monthly retention rule of 5 years
- C. Change the redundancy to GZRS
- D. Create a lifecycle management rule that moves blobs to Archive after 30 days
- E. Enable Azure Site Recovery for the storage account

<details><summary>Réponse</summary>

**A et B.** L'operational backup gère le point-in-time restore local (et pose un delete lock). Le vaulted backup copie les données **hors du compte** dans un Backup vault, ce qui protège contre la suppression du compte, avec une rétention jusqu'à 10 ans. Une même politique peut combiner les deux. C : la redondance réplique aussi les suppressions, ce n'est pas une sauvegarde. D : le tiering réduit le coût mais ne crée aucune copie. E : ASR protège des VMs, pas des comptes de stockage.
</details>

**Q4.** *(Skill : Recommend a backup and recovery solution for databases)*
An Azure Cosmos DB for NoSQL account uses periodic backup. Developers must be able to restore a deleted container to any second within the last 30 days without opening a support request. You need to minimize cost. What should you configure?
- A. Periodic backup with a 1-hour interval and 720-hour retention
- B. Continuous backup, 7-day tier
- C. Continuous backup, 30-day tier
- D. A second region with multi-region writes

<details><summary>Réponse</summary>

**C.** Le continuous backup permet une restauration self-service à la seconde ; le tier 30 jours couvre la fenêtre (35 j fonctionnerait aussi mais sans intérêt ici). A : periodic exige un **ticket au support** et n'est pas à la seconde. B : 7 jours ne couvre pas 30 jours (c'est pourtant le seul tier au stockage gratuit). D : la réplication propage la suppression, ce n'est pas une sauvegarde.
</details>

**Série Oui/Non (Q5 à Q7)** — *(Skill : Recommend a high availability solution for relational data)*
*Your company runs an Azure SQL Database in West Europe. The database must remain available during a regional outage with an RTO of less than one hour. The application must not be reconfigured after failover.*

**Q5.** Solution : You configure geo-redundant backup storage and plan to use geo-restore. Does this meet the goal?

<details><summary>Réponse</summary>

**Non.** Le geo-restore a un RTO de minutes à **heures** (non garanti < 1 h) et crée une base sur un autre serveur, donc un autre nom : l'application doit être reconfigurée.
</details>

**Q6.** Solution : You add the database to a failover group with a customer-managed failover policy and update the application to use the read-write listener. Does this meet the goal?

<details><summary>Réponse</summary>

**Oui.** RTO < 60 s, et le listener `<fog>.database.windows.net` suit le primaire après bascule : aucune reconfiguration (la modification initiale de la chaîne vers le listener se fait avant l'incident).
</details>

**Q7.** Solution : You create an active geo-replication secondary in North Europe. Does this meet the goal?

<details><summary>Réponse</summary>

**Non.** Le RTO est respecté (< 60 s), mais la geo-replication n'a pas d'endpoint stable : après bascule, l'application doit pointer vers le serveur secondaire.
</details>

**Q8.** *(Skill : Recommend a high availability solution for compute)*
A web application is deployed active-active in two regions. Each region runs an App Service plan with a 99.95% SLA. Traffic enters through Azure Front Door (99.99%). Both regions use the same Azure Cosmos DB account configured with multi-region writes (99.999%). Assume independent failures. What is the composite SLA?
- A. 99.94%
- B. 99.98%
- C. 99.989%
- D. 99.9999%

<details><summary>Réponse</summary>

**C.** Tier web redondant : `1 − (1 − 0,9995)² = 1 − 0,00000025 = 0,99999975`. Série avec Front Door et Cosmos : `0,9999 × 0,99999975 × 0,99999 ≈ 0,99989` → **99,989 %**. A : calcul en série d'une seule région sans redondance. B : distracteur, aucun calcul cohérent ne donne cette valeur. D : oubli de Front Door et de Cosmos, qui restent en **série**.
</details>

**Q9.** *(Skill : Recommend a backup and recovery solution for compute)*
Match each requirement to the most appropriate solution. Each solution can be used once, more than once, or not at all.

| Requirement |
|---|
| 1. Restore an Azure VM to its state from yesterday after a corrupted update |
| 2. Fail over Azure VMs to another region with an RTO of 1 hour |
| 3. Keep a storage account readable during a regional outage |
| 4. Keep Azure SQL Database backups for 7 years |
| 5. Back up files on an on-premises Windows file server without deploying a backup server |

Solutions : Azure Backup (VM backup) · Azure Site Recovery · RA-GZRS · Long-term retention · MARS agent · MABS · GZRS · Point-in-time restore

<details><summary>Réponse</summary>

1 → **Azure Backup (VM backup)** : retour dans le passé, app-consistent. 2 → **Azure Site Recovery** : réplication continue et failover régional. 3 → **RA-GZRS** : lecture sur le secondaire (GZRS seul n'offre pas la lecture avant le failover). 4 → **Long-term retention** (PITR plafonne à 35 j). 5 → **MARS agent** : fichiers et dossiers sans serveur intermédiaire (MABS exige un serveur de sauvegarde). Non utilisés : MABS, GZRS, Point-in-time restore.
</details>

**Q10.** *(Skill : Recommend a high availability solution for compute)*
A stateless line-of-business application runs on VMs. It must survive the failure of a datacenter within the region, scale automatically, and minimize administrative effort. What should you recommend?
- A. Two VMs in an availability set behind a Basic Load Balancer
- B. A Virtual Machine Scale Set in Flexible orchestration mode spread across availability zones, behind a zone-redundant Standard Load Balancer
- C. A single VM with Premium SSD disks and Azure Site Recovery zone-to-zone replication
- D. Two zonal VMs in the same availability zone with a proximity placement group

<details><summary>Réponse</summary>

**B.** Le VMSS Flexible réparti sur les zones survit à la perte d'une zone (datacenter), autoscale nativement et le LB Standard zone-redundant reroute sans intervention. A : l'availability set reste dans un datacenter, et le Basic LB est retiré. C : une VM unique + ASR = bascule manuelle, pas de scaling. D : même zone = même point de panne.
</details>

**Q11.** *(Skill : Recommend a backup and recovery solution for compute)*
After a ransomware incident, your security team requires that no one, including vault owners, can delete recovery points or reduce retention before the recovery points expire. The setting itself must not be reversible. What should you configure on the Recovery Services vault?
- A. Soft delete with a 180-day retention
- B. Multi-user authorization with a Resource Guard
- C. Immutable vault, enabled and locked
- D. A CanNotDelete resource lock on the vault

<details><summary>Réponse</summary>

**C.** L'immuabilité verrouillée est **irréversible** (WORM) et bloque suppression et réduction de rétention. A : le soft delete retarde la suppression mais les données disparaissent à l'échéance. B : MUA ajoute une approbation, mais un approbateur complice peut autoriser l'action et la configuration est réversible. D : un Owner peut retirer le lock, et il ne protège pas les points de restauration eux-mêmes.
</details>

**Q12.** *(Skill : Recommend a high availability solution for relational data)*
You are migrating an on-premises SQL Server instance that uses SQL Agent jobs and cross-database queries to Azure SQL Managed Instance. The solution must survive a zone failure and a regional outage, and provide a readable secondary in another region. Which two features should you include? Each correct answer presents part of the solution.
- A. Zone-redundant configuration for the managed instance
- B. Active geo-replication to a secondary region
- C. A failover group with a secondary managed instance in another region
- D. Long-term retention backups
- E. Azure Site Recovery for the managed instance

<details><summary>Réponse</summary>

**A et C.** La zone redundancy (General Purpose ou Business Critical) couvre la panne de zone ; le **failover group** est la seule option de geo-DR de SQL MI et fournit un listener read-only sur le secondaire. B : active geo-replication **n'existe pas** pour Managed Instance. D : LTR sert à la rétention, pas à la disponibilité. E : ASR protège des VMs, pas un service PaaS.
</details>

## Auto-test
1. 40 VMs on-prem VMware doivent pouvoir redémarrer dans Azure en moins d'une heure en cas de sinistre, avec un ordre de démarrage précis.
<details><summary>Réponse</summary><b>Azure Site Recovery</b> VMware → Azure (appliance de réplication modernisée) + <b>recovery plan</b> pour l'ordre et les scripts.</details>

2. 12 bases Azure SQL Database doivent basculer ensemble dans une autre région sans modifier les applications.
<details><summary>Réponse</summary><b>Failover group</b> (listener read-write inchangé), politique customer-managed.</details>

3. Une base doit être conservée 7 ans pour l'audit, coût minimal.
<details><summary>Réponse</summary><b>Long-term retention (LTR)</b> d'Azure SQL (jusqu'à 10 ans), éventuellement immuable.</details>

4. Une app sur VMs doit survivre à la perte d'un datacenter de la région, SLA 99,99 %.
<details><summary>Réponse</summary>VMs (VMSS Flexible) réparties sur <b>availability zones</b> (≥ 2 VMs sur ≥ 2 zones) + Load Balancer Standard zone-redundant.</details>

5. Un compte Storage doit rester lisible pendant une panne régionale et survivre à une panne de zone.
<details><summary>Réponse</summary><b>RA-GZRS</b>.</details>

## Sources
- Guide d'étude AZ-305 : https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305
- WAF, objectifs de fiabilité (RPO, RTO, SLO composite) : https://learn.microsoft.com/en-us/azure/well-architected/reliability/metrics
- WAF, disaster recovery : https://learn.microsoft.com/en-us/azure/well-architected/reliability/disaster-recovery
- WAF, failure mode analysis : https://learn.microsoft.com/en-us/azure/well-architected/reliability/failure-mode-analysis
- Region pairs et régions non appariées : https://learn.microsoft.com/en-us/azure/reliability/regions-paired
- ASR Azure-to-Azure : https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-architecture
- ASR VMware/physique modernisé : https://learn.microsoft.com/en-us/azure/site-recovery/vmware-azure-architecture-modernized
- Fin de l'expérience classic ASR : https://learn.microsoft.com/en-us/azure/site-recovery/vmware-physical-azure-classic-deprecation
- Azure Backup Enhanced policy : https://learn.microsoft.com/en-us/azure/backup/backup-azure-vms-enhanced-policy
- Backup vault : https://learn.microsoft.com/en-us/azure/backup/backup-vault-overview
- Soft delete (secure by default) : https://learn.microsoft.com/en-us/azure/backup/secure-by-default
- Immutable vault : https://learn.microsoft.com/en-us/azure/backup/backup-azure-immutable-vault-concept
- Backup des blobs : https://learn.microsoft.com/en-us/azure/backup/blob-backup-overview
- Backup ADLS : https://learn.microsoft.com/en-us/azure/backup/azure-data-lake-storage-backup-overview
- Backup Azure Files : https://learn.microsoft.com/en-us/azure/backup/azure-file-share-backup-overview
- Azure SQL, continuité (RPO/RTO) : https://learn.microsoft.com/en-us/azure/azure-sql/database/business-continuity-high-availability-disaster-recover-hadr-overview
- Azure SQL, failover groups : https://learn.microsoft.com/en-us/azure/azure-sql/database/failover-group-sql-db
- Azure SQL, LTR : https://learn.microsoft.com/en-us/azure/azure-sql/database/long-term-retention-overview
- Azure SQL, zone redundancy : https://learn.microsoft.com/en-us/azure/azure-sql/database/high-availability-sla-local-zone-redundancy
- PostgreSQL flexible, backup/restore : https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/concepts-backup-restore
- Cosmos DB continuous backup : https://learn.microsoft.com/en-us/azure/cosmos-db/continuous-backup-restore-introduction
- Cosmos DB periodic backup : https://learn.microsoft.com/en-us/azure/cosmos-db/periodic-backup-restore-introduction
- Fiabilité Cosmos DB (RPO par cohérence, failover) : https://learn.microsoft.com/en-us/azure/reliability/reliability-cosmos-db-nosql
- Cosmos DB multi-region writes : https://learn.microsoft.com/en-us/azure/cosmos-db/multi-region-writes
- Storage, DR et failover : https://learn.microsoft.com/en-us/azure/storage/common/storage-disaster-recovery-guidance
- Disponibilité des VMs : https://learn.microsoft.com/en-us/azure/virtual-machines/availability
- Fiabilité d'App Service (zones, minimum 2 instances, multi-région) : https://learn.microsoft.com/en-us/azure/reliability/reliability-app-service
- Confidential VMs (limites : pas d'ASR) : https://learn.microsoft.com/en-us/azure/confidential-computing/confidential-vm-overview
- Fiabilité des VMs : https://learn.microsoft.com/en-us/azure/reliability/reliability-virtual-machines
- SLA (valeurs de SLA citées) : https://www.microsoft.com/licensing/docs/view/Service-Level-Agreements-SLA-for-Online-Services
