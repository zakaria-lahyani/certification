# Continuité d'activité — 15–20 %
> AZ-305 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-03)

> Guide d'étude vérifié le 20/12/2026 : compétences **au 17 avril 2026**, inchangées (page mise à jour le 30/11/2026, change log « Minor » sur le seul profil d'audience). Domaine 3 = 4 bullets « backup and disaster recovery » + 3 bullets « high availability ».

## Le principe
- **En une phrase :** on choisit la protection d'après la menace (zone, région ou erreur dans le temps) et d'après la perte et l'arrêt tolérés (RPO, RTO), au moindre coût.
- **L'image à retenir :** une maison. La HA est le groupe électrogène (le courant revient tout seul), le DR la résidence secondaire (on déménage), la sauvegarde l'album photo (on revient en arrière).
- **La question à se poser à l'examen :** « Contre quoi protège-t-on (une zone, une région ou une erreur), et combien de minutes de données et d'arrêt l'énoncé accepte-t-il ? »

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Suppression, corruption, ransomware, « previous version » | **Backup**, soft delete, versioning (la réplication recopie l'erreur) |
| Perte d'un datacenter, RPO 0, sans intervention | **Availability zones**, services zone-redundant (copie synchrone, bascule automatique) |
| VMs Azure vers une autre région, RTO d'environ 1 h | **ASR Azure-to-Azure** + recovery plan (réplication continue, bascule orchestrée) |
| VMware, Hyper-V ou serveurs physiques vers Azure | **ASR**, appliance de réplication modernisée (le classic est retiré) |
| Plusieurs bases SQL ensemble, chaîne de connexion inchangée | **Failover group** (listeners stables, Managed Instance compris) |
| Une seule base SQL, secondaire lisible, même région possible | **Active geo-replication** (SQL Database seulement) |
| Coût minimal, RTO de plusieurs heures accepté | **Geo-restore**, Azure Backup + CRR, cold standby (restaurer plutôt que répliquer) |
| Conserver 7 à 10 ans pour l'audit | **LTR** SQL, **vaulted** backup, immutabilité WORM (le PITR plafonne à 35 j) |
| Personne ne doit pouvoir supprimer les sauvegardes, de façon irréversible | **Immutable vault locked** (+ MUA pour une seconde approbation) |
| Cosmos DB restauré à la seconde, sans ticket au support | **Continuous backup** (le periodic passe par le support) |
| Cosmos DB, écritures dans toutes les régions | **Multi-region writes** (jamais avec la cohérence Strong) |
| Stockage lisible pendant une panne régionale | **RA-GZRS** (lecture sur le secondaire sans bascule) |
| VMs avec un SLA de 99,99 % | **≥ 2 VMs sur ≥ 2 zones** (VMSS Flexible + LB Standard zone-redundant) |
| Composants en série ou redondants | **Multiplier** les SLA en série ; `1 − (1 − SLA)^N` pour N copies |

## Fiches détaillées par sujet

- [Objectifs de continuité : RPO, RTO, SLA composite](03-continuite/01-objectifs.md) — RPO/RTO, HA vs DR vs sauvegarde, modèles multi-région, cinq calculs de SLA composite pas à pas, paires de régions, FMA et exercices de DR
- [Azure Site Recovery](03-continuite/02-site-recovery.md) — A2A (cache, points de récupération, matrice), zone-to-zone, appliance modernisée VMware, Hyper-V, recovery plans, test failover, SLA, ASR vs Backup
- [Azure Backup](03-continuite/03-azure-backup.md) — Recovery Services vault vs Backup vault, Standard vs Enhanced, Disk Backup, soft delete, immutable vault, MUA, CRR, MARS/MABS/DPM
- [Sauvegarde et reprise des bases de données](03-continuite/04-bases-de-donnees.md) — PITR, LTR, failover groups et listeners, active geo-replication, geo-restore, PostgreSQL, Cosmos DB continuous vs periodic
- [Protection des données non structurées](03-continuite/05-non-structure.md) — soft delete, versioning, PITR de blobs, operational vs vaulted, ADLS et Azure Files, redondance ≠ sauvegarde, immutabilité, failover client
- [Haute disponibilité](03-continuite/06-ha.md) — VMs et zones, VMSS Flexible, App Service zone-redundant, SQL zone-redundant, Cosmos DB multi-région, RA-GZRS, routage global

## Ce qu'il faut maîtriser

### Les notions qui pilotent tout (Well-Architected, pilier Reliability)
- **RPO** = perte de données maximale acceptable (en temps) → fréquence de sauvegarde ou mode de réplication (synchrone = RPO 0, asynchrone = RPO > 0). **RTO** = durée d'arrêt maximale acceptable → **restaurer** (lent) ou **basculer** (rapide).
- **SLA** = contrat Microsoft (crédits) ; **SLO** = objectif interne ; **MTTR / MTBF** = temps moyen de réparation / entre pannes.
- **HA** (même région, zones) ≠ **DR** (autre région) ≠ **Backup** (retour dans le passé). Un design complet combine souvent les trois.
- **FMA** (RE:03), **tiers de criticité** (RE:09, chacun avec son RPO/RTO et son ordre de reprise : bases avant applis) et **DR drills** (test failover, tabletop, failback distinct) : détail dans [Objectifs](03-continuite/01-objectifs.md).
- Règle de décision : erreur dans le temps → **Backup** ; panne de zone → **zones** ; panne de région et RTO de minutes → **réplication + failover** ; RTO de plusieurs heures et coût minimal → **restauration géo** (geo-restore, CRR).

### Régions : paires et non appariées
- **Region pair** (ex. West Europe ↔ North Europe) : mises à jour **séquentielles**, région **prioritaire** à la reprise, même géographie (sauf exceptions comme Brazil South → South Central US). En dépendent : GRS/GZRS, geo-restore SQL et PostgreSQL, Cross Region Restore, backups périodiques Cosmos DB.
- Régions **non appariées** (Italy North, Poland Central, Spain Central…) : elles misent sur les **zones** ; pour le DR, prendre des services qui répliquent vers **n'importe quelle région** (ASR, failover groups, Cosmos DB, object replication). Certaines régions de paire sont **à accès restreint** (France South, Germany North…).
- Déployer dans un pair ne donne **aucun** DR automatique ; ne jamais compter sur un failover géré par Microsoft.

### Reprise après sinistre Azure et hybride (Site Recovery)

| Scénario | Solution |
|---|---|
| VM Azure → autre région Azure, RTO faible | **ASR Azure-to-Azure** (toute région cible, appairée ou non) |
| VM zonale → autre zone de la même région | ASR **zone-to-zone** (résidence stricte ; ne couvre pas la panne régionale) |
| VMware / serveurs physiques on-prem → Azure | ASR **modernisé** : appliance de réplication + Mobility service sur chaque VM |
| Hyper-V on-prem → Azure | **ASR** (avec ou sans VMM) |
| Ordre de démarrage multi-tiers, scripts, runbooks, pauses manuelles | **Recovery plans** |
| Tester le DR sans impact sur la prod | **Test failover** dans un VNet isolé |
| Retour à la normale | **Re-protect** puis **failback** |

- Points **crash-consistent toutes les 5 min** (non modifiable), **app-consistent** en option ; rétention 1 jour par défaut, **15 jours max**. **SLA de RTO : 1 heure**.
- ASR = **DR** (basculer), pas un **Backup** (rétention longue, retour avant une corruption) : les deux coexistent. Aucun compute payé dans la cible avant la bascule.
- Expérience **classic** VMware (configuration server) retirée en **mars 2026**. **Confidential VMs** : pas d'ASR. Migration ponctuelle → **Azure Migrate**, renommé **Azure Catalyst** en novembre 2026. Détail : [Site Recovery](03-continuite/02-site-recovery.md).

### Sauvegarde du compute (Azure Backup)
- **Recovery Services vault** : VMs, SQL/SAP HANA dans une VM, Azure Files, MARS, MABS/DPM, et ASR. **Backup vault** : Disks, Blobs, ADLS, PostgreSQL (LTR), AKS, Cosmos DB.
- Politique VM **Standard** (1/jour) ou **Enhanced** (toutes les 4 h au mieux, instant restore jusqu'à 30 j, obligatoire pour Premium SSD v2 / Ultra, aller simple depuis Standard).
- **SQL Server dans une VM** : sauvegarde *workload* (logs toutes les 15 min). **Azure Disk Backup** : crash-consistent, un disque, pas une VM app-consistent.
- **CRR** : coffre GRS → restaurer dans la **région appairée** à tout moment. **On-prem** : **MARS** (fichiers, sans serveur) ou **MABS** (applications, avec serveur).
- **Anti-ransomware** : soft delete imposé (14 j gratuits, jusqu'à 180), **immutable vault** (*Enabled and locked* = irréversible, ne couvre pas les sauvegardes operational), **MUA** avec un Resource Guard tenu par une autre équipe. Détail : [Azure Backup](03-continuite/03-azure-backup.md).

### Sauvegarde des bases de données

| Besoin (Azure SQL) | Fonction | RPO / RTO indicatifs |
|---|---|---|
| Revenir à un instant précis | **PITR** : 1–35 jours (7 par défaut), dans une **nouvelle** base | RPO ≈ 5–10 min |
| Rétention de plusieurs années | **LTR** : jusqu'à **10 ans**, immuable possible, survit au serveur | — |
| Panne régionale, coût minimal | **Geo-restore** (stockage de backup GRS/GZRS obligatoire) | Minutes à heures |
| Panne régionale, une base, secondaires lisibles | **Active geo-replication** (SQL Database seulement, 4 secondaires) | RTO < 60 s, RPO ≥ 0 |
| Panne régionale, **plusieurs bases**, **connection string inchangée** | **Failover groups** (SQL Database **et** MI) | RTO < 60 s, RPO ≥ 0 |

- Failover groups : listeners `<fog>.database.windows.net` et `<fog>.secondary.database.windows.net` ; politique **customer-managed** recommandée (Microsoft-managed = grace period ≥ 1 h). Secondaire de DR seul → **standby replica** sans licence.
- **PostgreSQL flexible** : PITR 7–35 j ; **geo-redundant backup** à la création seulement (RPO jusqu'à 1 h) ; LTR 10 ans via Azure Backup.
- **Cosmos DB** : **continuous** (à la seconde, self-service, tiers 7 j gratuit / 30 j / 35 j, pas Cassandra) ou **periodic** (toutes les 4 h, 2 copies, restauration par **ticket au support**). Le passage de periodic à continuous est **irréversible** : impossible de revenir en periodic ; seul le changement de tier continu reste libre. Détail : [Bases de données](03-continuite/04-bases-de-donnees.md).

### Sauvegarde des données non structurées
- **Soft delete** (blob, conteneur) rattrape une suppression ; **versioning** un écrasement ; **PITR de blobs** remet des block blobs à un instant T.
- Azure Backup **operational** (dans le compte, PITR jusqu'à 360 j) vs **vaulted** (Backup vault, 10 ans, restauration vers **un autre** compte, survit à la suppression du compte). Les nouvelles politiques incluent toujours le vaulted. **ADLS Gen2** → vaulted seulement.
- **Azure Files** : share snapshots + Azure Backup (snapshot tier ou vault-standard tier). **Object replication** = copie asynchrone, pas une sauvegarde. **WORM** = immutability policies (time-based, legal hold).
- **La redondance n'est pas une sauvegarde** : LRS < ZRS < GRS < GZRS ; **RA-** ajoute la lecture du secondaire.
- Failover client **planifié** = sans perte, géo-redondance conservée ; **non planifié** = perte depuis le **Last Sync Time**, compte en **LRS**. Microsoft-managed = cas extrêmes, jamais un plan. Détail : [Non structuré](03-continuite/05-non-structure.md).

### Haute disponibilité du compute

- SLA VM : VM unique tous disques Premium SSD / Premium SSD v2 / Ultra **99,9 %** (panne matérielle) ; **availability set** **99,95 %** (rack, maintenance) ; **≥ 2 VMs sur ≥ 2 zones** **99,99 %** (perte d'un datacenter) ; perte de région → multi-région + Front Door / Traffic Manager + ASR.
- **VMSS Flexible** multi-zones + LB Standard / Application Gateway v2 zone-redundant = HA scalable recommandée. Une VM **zonale** seule n'est **pas** résiliente à la panne de sa zone.
- PaaS : activer la **zone redundancy** (App Service, AKS, Container Apps, Functions…). **App Service** : Premium v2 à v4, **minimum 2 instances** (ASE v3 : Isolated v2 ou v4) ; service mono-région, donc multi-région = 2 plans + Front Door/Traffic Manager.
- Multi-région **actif-passif** → Front Door / Traffic Manager en routage **priorité** ; **actif-actif** → **Front Door** (HTTP) ou **Load Balancer global** (L4). Détail : [HA](03-continuite/06-ha.md).

- **Stratégies multi-région** : active-active (RTO ~0, €€€€) > warm standby (minutes, €€€) > pilot light (dizaines de minutes à 1 h, €€) > cold standby (heures, €). Tableau complet dans [Objectifs](03-continuite/01-objectifs.md#modèles-de-déploiement-multi-région-waf-re05-et-re09).

### Haute disponibilité des données

| Besoin | Solution |
|---|---|
| SQL, panne de zone, RPO 0 | **Zone-redundant** (GP, BC, Hyperscale, Premium ; **pas** Basic/Standard), RTO < 30 s ; **sans surcoût en BC/Premium** |
| SQL, panne de région | **Failover groups** (ou active geo-replication) ; SQL MI : zone redundancy + failover group |
| SQL Server dans une VM | **Always On AG** sur VMs en zones + réplica asynchrone dans une autre région |
| Cosmos DB, panne de zone | **Zones** dans chaque région du compte |
| Cosmos DB, panne de région | **Multi-région** + service-managed failover (≥ 1 h possible) → **forced failover** ou **PPAF** plus rapides |
| Cosmos DB, écritures partout, RTO quasi nul | **Multi-region writes** (conflits : last-writer-wins par défaut) ; **Strong impossible** |
| Storage, panne de zone / de région + lecture | **ZRS** / **RA-GZRS** (failover client pour écrire) |

- **RPO Cosmos DB en panne régionale** : Strong = 0 ; Bounded staleness = K/T (min. 100 000 opérations ou 300 s) ; Session / Consistent prefix / Eventual < 15 min.
- **SLA Cosmos DB** : 1 région 99,99 % ; + zones 99,995 % ; multi-région à 1 région d'écriture : 99,999 % en lecture, 99,99 % en écriture (99,995 % avec zones) ; multi-region writes : 99,999 % en lecture et en écriture.

### Tableau maître : exigence RPO/RTO → solution

| Exigence | Solution type | RPO / RTO typiques | Coût |
|---|---|---|---|
| Panne de zone, RPO 0, RTO secondes | Services **zone-redundant** (SQL ZR, ZRS, Cosmos AZ, VMSS zones) | RPO 0 / RTO < 30 s (SQL) | € à €€ (BC ZR sans surcoût) |
| Panne de région, RTO ~0, écritures partout | **Active-active** : Front Door + Cosmos multi-region writes | RPO 0–15 min selon cohérence / RTO ~0 | €€€€ |
| Base SQL, RTO < 1 min, RPO secondes | **Failover groups** / active geo-replication | RPO ≥ 0 / RTO < 60 s | €€€ (standby license-free pour réduire) |
| VMs, RPO minutes, RTO ≤ 1 h | **ASR** Azure-to-Azure ou on-prem → Azure | Crash-consistent 5 min / RTO minutes (SLA 1 h) | €€ (licence par instance + stockage, compute payé au failover) |
| PaaS DB, RPO d'environ 1 h ou plus, RTO heures | **Geo-restore** (SQL, PostgreSQL geo-redundant backup) | RPO minutes–heures (PostgreSQL ≤ 1 h) / RTO minutes–heures | € |
| VMs, RPO 4–24 h, RTO heures | **Azure Backup** (Enhanced 4 h / Standard 24 h) + **CRR** | RPO 4–24 h / RTO heures | € |
| Stockage, panne de région | **GRS/GZRS** + failover client | RPO = Last Sync Time / RTO < 1 h typique | €–€€ |
| Conformité 7–10 ans | **LTR** SQL, **vaulted** backup, immutable vault, immutability policies | n/a | € (archive) |

### Décision : Backup vs ASR vs geo-replication vs failover groups

| Critère | Azure Backup | ASR | Active geo-replication | Failover groups |
|---|---|---|---|---|
| Cible | VMs, disques, fichiers, SQL/HANA VM, blobs | VMs (Azure, VMware, Hyper-V, physique) | 1 base SQL Database | Groupe de bases SQL DB ou MI |
| Protège contre | Suppression, corruption, ransomware, rétention | Panne de région / site | Panne de région | Panne de région |
| RPO | Heures (4–24 h VM, ~15 min SQL VM) | Minutes | Secondes (async) | Secondes (async) |
| RTO | Heures | Minutes (SLA 1 h) | < 60 s | < 60 s |
| Endpoint stable | n/a | Non (DNS/Front Door à prévoir) | Non | **Oui** (listeners) |
| Rétention longue | **Oui** (jusqu'à 99 ans VM, 10 ans blobs) | Non (15 j max de points) | Non | Non |

### Calculs de SLA composites (méthode d'examen)
- **En série** (chaque composant est requis) : multiplier les SLA ; le composite est **inférieur** au plus faible.
- **En redondance** (N instances indépendantes, une suffit) : `1 − (1 − SLA)^N`, puis multiplier par ce qui reste en série.
- **Multi-région** : pile d'une région `R`, puis `1 − (1 − R)²`, puis × composants **globaux** (Front Door, Traffic Manager) : le point d'entrée global plafonne le résultat.
- Exemple : Front Door 99,99 % × App Service 99,95 % × SQL 99,99 % = **99,93 %** (≈ 30 min/mois). Cinq calculs pas à pas dans [Objectifs](03-continuite/01-objectifs.md#sla-composite--calculer-pas-à-pas).

### Mots-clés → réponse (domaine continuité)

Complète l'arbre de décision du début de fiche (les cas qui y figurent ne sont pas répétés).

| Mot-clé dans l'énoncé | Réponse probable |
|---|---|
| « SQL Managed Instance » + « another region » | **Failover group** (seule option) |
| « startup order », « scripts during failover » | **Recovery plan** |
| « test DR without affecting production » | **Test failover** (VNet isolé) / planned failover storage |
| « files and folders on-premises », « no backup server » | **MARS agent** |
| « Hyper-V/VMware/SQL/Exchange on-prem, centralized » | **MABS** |
| « backup every 4 hours », « Trusted Launch », « Ultra Disk » | **Enhanced policy** |
| « restore in the secondary region at any time » | **Cross Region Restore** (coffre GRS) |
| « second approval for critical backup operations » | **MUA + Resource Guard** |
| « rack failure », « planned maintenance » (VM legacy) | **Availability set** |
| « data must stay in the region » + zone failure | **ZRS** (pas GRS) |
| « RPO 0 » + Cosmos multi-région | **Strong** (1 région d'écriture) |
| « zone failure » + SQL « no extra cost » | **Business Critical zone-redundant** |

## Mind map
```mermaid
mindmap
  root((Continuité))
    Objectifs
      RPO perte de données
      RTO durée interruption
      HA DR Backup distincts
      SLA série multiplier
    Site Recovery
      Azure vers Azure
      Appliance modernisée VMware
      Recovery plans ordonnés
      Test failover isolé
    Azure Backup
      Recovery Services vault
      Backup vault
      Enhanced toutes les 4 h
      Immuable plus MUA
      Cross Region Restore
    Bases de données
      PITR 1 à 35 jours
      LTR 10 ans
      Failover groups listener
      Geo-restore économique
      Cosmos continu à la seconde
    Non structuré
      Soft delete versioning
      Blob operational vs vaulted
      Redondance pas backup
      Failover client GRS
    HA
      VM sur 2 zones SLA 99,99
      VMSS Flexible zones
      SQL zone-redundant
      Cosmos multi-région
      RA-GZRS lecture continue
```

## Cheat codes
- **« RPO = Perte, RTO = Temps »**
  P comme Perte de données (le Point dans le passé où l'on revient), T comme Temps d'arrêt.
- **« Backup remonte le temps, Site Recovery change de lieu. »**
  La sauvegarde ramène avant l'erreur ; ASR relance la même machine ailleurs.
- **« Un miroir copie aussi tes erreurs. »**
  Redondance ≠ sauvegarde : GRS, geo-replication et object replication répliquent la suppression.
- **« Failover Group = Groupe + même adresse »**
  Plusieurs bases basculent ensemble, le listener ne change pas, et cela marche aussi pour Managed Instance.
- **« Geo-replication joue en solo »**
  Base par base, jusqu'à 4 secondaires lisibles, même région possible, SQL Database seulement.
- **« Série = multiplier, redondance = 1 − produit des échecs »**
  En série on multiplie les disponibilités ; en parallèle on multiplie les probabilités de panne.
- **« RTO en heures → restaurer ; RTO en minutes → répliquer. »**
  Geo-restore, CRR et cold standby coûtent peu ; failover groups, ASR et multi-région coûtent plus mais basculent vite.
- **« Non planifié = LRS »**
  Après un failover client non planifié, le compte de stockage redevient LRS et perd ce qui suit le Last Sync Time.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 43 min / 22 min / 4,3 min / 26 s | Indisponibilité mensuelle à 99,9 / 99,95 / 99,99 / 99,999 % | `(1 − SLA) × 43 200 min` |
| 99,9 / 99,95 / 99,99 % | VM seule Premium / availability set / ≥ 2 VMs sur ≥ 2 zones | Rack → set, datacenter → zones |
| 5 min | Points crash-consistent ASR (non modifiable) | — |
| 1 h | SLA de RTO d'ASR ; fréquence app-consistent minimale | — |
| 1 j / 15 j | Rétention des points ASR par défaut / maximum | ASR n'est pas une archive |
| 100 | Instances protégées par recovery plan | — |
| Mars 2026 | Fin de l'expérience classic ASR (configuration server) | — |
| Novembre 2026 | Azure Migrate renommé Azure Catalyst | — |
| 4, 6, 8, 12, 24 h | Fréquences de la politique Enhanced (RPO minimal 4 h) | Standard = 1 par jour |
| 1–5 j / 1–30 j | Instant restore Standard / Enhanced | — |
| 14 j → 180 j | Soft delete Azure Backup : gratuit / maximum | — |
| 99 ans | Rétention maximale d'une sauvegarde de VM | — |
| 15 min | Logs SQL Server dans une VM (Azure Backup) | — |
| 3 par jour | Sauvegardes MARS | — |
| 5–10 min | Sauvegardes de log Azure SQL (RPO du PITR) | — |
| 1–35 j, 7 par défaut | PITR Azure SQL (Basic : 7 max) | — |
| 10 ans | LTR SQL, LTR PostgreSQL via Azure Backup, vaulted blob et ADLS | — |
| < 30 s, RPO 0 | SQL zone-redundant en panne de zone | — |
| < 60 s | Failover group / active geo-replication | — |
| ≥ 1 h | Grace period de la politique Microsoft-managed | Toujours préférer customer-managed |
| 4 | Secondaires d'active geo-replication | — |
| 30 s | TTL DNS des listeners de failover group | — |
| 7–35 j ; 1 h | PITR PostgreSQL flexible ; RPO du geo-redundant backup | — |
| 7 / 30 / 35 j | Tiers Cosmos continuous (7 j sans coût de stockage) | — |
| 4 h, 2 copies | Cosmos periodic par défaut | — |
| 100 000 ops / 300 s | Bounded staleness minimal en multi-région (RPO borné) | — |
| < 15 min | RPO Cosmos en Session, Consistent prefix, Eventual | — |
| ~3 min | Bascule PPAF de Cosmos DB | — |
| 99,99 / 99,995 / 99,999 % | Cosmos 1 région / + zones / multi-région (lecture) ; l'écriture n'atteint 99,999 % qu'en multi-region writes | Chaque étage ajoute un demi-neuf |
| 360 j | Operational backup des blobs | — |
| 2 instances | Minimum d'un App Service plan zone-redundant | — |
| 31/03/2028 | Fin de la sauvegarde des bases liées App Service | — |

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
- **Cosmos periodic backup pour une restauration self-service à la seconde** : faux, c'est **continuous**. Et le retour de continuous vers periodic est impossible.
- **Zone redundancy en SQL Standard/Basic (DTU)** : non supportée → General Purpose vCore ou Premium/BC.
- **Soft delete = immuabilité** : non ; soft delete expire (14–180 j), seul l'**immutable vault locked** empêche la suppression avant échéance.
- **Failover client non planifié = sans perte** : faux, perte depuis le Last Sync Time et passage en LRS ; le **planned failover** est sans perte.
- **SLA composite** : en série, le total est **plus bas** que le plus faible maillon ; ajouter de la redondance n'aide que le tier concerné.
- **Region pair obligatoire pour le DR** : faux, ASR, failover groups et Cosmos DB fonctionnent entre régions non appariées.
- **App Service zone-redundant en Standard** : non → Premium v2/v3/v4 (minimum 2 instances). **ASR pour une confidential VM** : non supporté.
- **Recovery Services vault pour des disques ou des blobs** : faux, ils vont dans un **Backup vault** (Azure Files, lui, reste dans un Recovery Services vault).

## Exercice d'architecture

**Durée : 45–60 min.** Lis l'énoncé, prends tes décisions par écrit, puis compare avec la solution.

### Étude de cas : Fabrikam Freight

**Contexte.** Fabrikam Freight (transport et logistique, 3 000 employés) exploite toutes ses charges dans **West Europe**. Le CTO veut un plan de continuité validé avant l'audit annuel. Région secondaire autorisée : **North Europe** (région appairée). Les données doivent rester dans l'UE.

**Charges existantes**

| Charge | Composants | Criticité |
|---|---|---|
| **Order Platform** (prise de commande, suivi client) | Tier web, SQL et Cosmos DB (détail ci-dessous) | **Tier 1** : RPO **5 min**, RTO **1 h** |
| **Fleet Maintenance** (appli métier interne) | 4 VMs (dont 2 Trusted Launch) avec une appli maison et SQL Server 2022 installé dans une VM | **Tier 2** : RPO **24 h**, RTO **24 h** |
| **Archive documentaire** | 400 To de bons de livraison scannés dans un compte **Blob Storage** (LRS), lus moins d'une fois par an | Archive |

Composants de l'Order Platform :
- **Tier web** : 6 VMs Windows (API web stateless) derrière un Load Balancer.
- **Azure SQL Database** : 3 bases sur un même serveur logique, vCore Business Critical.
- **Azure Cosmos DB for NoSQL** : événements de suivi des colis, 2 To, cohérence Session, 1 région.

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
- **Calcul.** SLA composite du chemin critique de l'Order Platform en région primaire, avec les valeurs fournies : Front Door 99,99 % ; Load Balancer Standard 99,99 % ; VMs sur ≥ 2 zones 99,99 % ; SQL Database Business Critical zone-redundant 99,995 % ; Cosmos DB multi-région à une région d'écriture, avec zones : 99,999 % en lecture, 99,995 % en écriture. L'objectif métier est 99,95 %. Est-il atteint ?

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
`0,9999 (Front Door) × 0,9999 (LB) × 0,9999 (VMs zones) × 0,99995 (SQL BC ZR) × 0,99995 (Cosmos, écriture)`
= `0,99970 × 0,99995 × 0,99995` ≈ **0,99960 → 99,96 %**, soit environ **17 min** d'indisponibilité par mois.
Le chemin critique **écrit** des événements : avec une seule région d'écriture, c'est le SLA d'écriture de Cosmos DB (99,995 % avec zones) qui compte, pas le 99,999 % de lecture.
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
