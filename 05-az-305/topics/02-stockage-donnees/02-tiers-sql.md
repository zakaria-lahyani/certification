# Tiers SQL : modèle d'achat, service tier et compute tier — AZ-305
> Fiche détaillée du sujet « Tiers SQL » de la mind map de [02 — Stockage des données](../02-stockage-donnees.md). Domaine officiel : **Design data storage solutions (20–25 %)** — *Recommend a database service tier and compute tier*.

## L'essentiel en 5 lignes
- Principe : le service tier fixe la performance (GP, BC, Hyperscale), le compute tier la facturation (provisionné ou serverless) ; vCore ouvre tout.
- DTU groupe CPU, mémoire et IO, sans AHB, réservation ni serverless ; vCore sépare compute et stockage et reste le modèle recommandé.
- General Purpose : stockage distant, 5–10 ms ; Business Critical : SSD local, 1–2 ms, 4 nœuds dont un lisible gratuit, environ 2,7× le prix.
- Hyperscale, tier par défaut du neuf : jusqu'à 128 TB, 0 à 4 réplicas HA, 30 named replicas, pas de licence SQL donc pas d'AHB.
- Serverless : base single en GP ou Hyperscale, facturée à la seconde, auto-pause dès 15 min en GP ; jamais en BC, DTU ou pool.

## Modèles d'achat : DTU ou vCore, Hybrid Benefit et réservations
### DTU ou vCore ?

| Critère | DTU | vCore |
|---|---|---|
| Unité | DTU (mélange CPU, mémoire, lectures, écritures) ; eDTU en pool | vCore + mémoire + stockage séparés |
| Tiers | Basic, Standard, Premium | General Purpose, Business Critical, Hyperscale |
| Choix du matériel | Non | Oui (standard-series Gen5, premium-series, memory optimized, DC-series) |
| **Azure Hybrid Benefit** | **Non** | Oui (sauf nouvelles bases Hyperscale) |
| **Réservations** | **Non** | Oui (« only available for vCore ») |
| Serverless / Hyperscale | Non | Oui |
| Stockage | Inclus dans le prix | Facturé à part (max configuré ; Hyperscale : alloué) |
| Pour qui | « simple, preconfigured resource options », budget fixe | « flexibility, control, and transparency », migrations |
| Conversion | DTU ↔ vCore en ligne, sans arrêt de l'application | |

### Les tiers DTU

| | Basic | Standard | Premium |
|---|---|---|---|
| DTU max (single) | 5 | 3 000 | 4 000 |
| Stockage max | 2 GB | 1 TB | 4 TB |
| Latence IO | 5 ms lecture, 10 ms écriture | 5 ms / 10 ms | **2 ms** |
| IOPS | 1–4 par DTU | 1–4 par DTU | > 25 par DTU |
| Rétention PITR | 1–7 jours | 1–35 jours | 1–35 jours |
| Columnstore | Non | S3 et plus | Oui |
| In-Memory OLTP | Non | Non | Oui |
| Read scale-out | Non | Non | **Oui** |
| Zone redundancy | Non | Non | **Oui** |

- Basic, S0, S1, S2 : moins d'un vCore ; Basic, S0, S1 sur stockage HDD → dev/test.
- `avg_dtu_percent = MAX(avg_cpu_percent, avg_data_io_percent, avg_log_write_percent)`.

### Azure Hybrid Benefit et réservations
- **AHB** : réutiliser des licences SQL Server (avec Software Assurance) pour ne payer que le compute de base. Disponible sur SQL Database vCore, Managed Instance et SQL Server on VM ; **pas** sur DTU, **pas** sur les abonnements dev/test.
- **Hyperscale** : « no SQL software license fee » ; depuis décembre 2023, AHB indisponible pour les **nouvelles** bases Hyperscale ; les bases Hyperscale provisionnées existantes pouvaient le garder jusqu'en **décembre 2026**.
- **Réservations** (1 ou 3 ans) : sur le compute vCore (SQL DB, MI), cumulables avec AHB.
- Paramètre CLI : `--license-type BasePrice` (AHB) ou `LicenseIncluded`.

## Business Critical : la latence la plus faible
### Architecture
- Cluster de **4 nœuds** (1 primaire + 3 secondaires), compute et **SSD local** sur chaque nœud, réplication de type Always On AG.
- **Read scale-out gratuit** : un réplica secondaire lisible (`ApplicationIntent=ReadOnly`), activé par défaut.
- Bascule rapide : un secondaire devient primaire immédiatement, sans rejouer le log.
- **In-Memory OLTP** supporté (BC et Premium uniquement).

### Quand le recommander

| Exigence de l'énoncé | Pourquoi BC |
|---|---|
| « Low I/O latency », 1–2 ms en moyenne | SSD local |
| Rapports sur un réplica gratuit | 1 read replica inclus |
| Récupération rapide après panne | Secondaires chauds |
| **RPO 5 s / RTO 30 s** garantis en géo | BC + active geo-replication (garantie sur 100 % des heures déployées) |
| Tables mémoire (In-Memory OLTP) | Non disponible en GP |

### Ce que BC ne fait pas
- **Pas de serverless**.
- Taille max **4 TB** (comme GP) : au-delà → Hyperscale.
- Prix ≈ **2,7×** GP ; stockage plus cher par GB.

## General Purpose : le tier économique
- Compute **stateless** + fichiers de base sur stockage distant (Blob premium) ; nœuds de secours en attente ; failover avec cache froid.
- 2–128 vCores, 1 GB–4 TB, **320 IOPS par vCore** (16 000 max), latence **5–10 ms**.
- **Zone-redundant HA** disponible ; pas de réplica lisible (→ geo-replica si besoin de lecture).
- Provisionné ou **serverless**.

## Hyperscale : jusqu'à 128 TB
### Architecture
- Compute découplé du stockage : **page servers** (avec cache SSD local), service de log, stockage durable ; le compute ne garde que les pages chaudes (**buffer pool** + **RBPEX**, resilient buffer pool extension).
- Stockage alloué automatiquement de **10 GB à 128 TB**, facturé à l'**alloué** (pas de max à configurer, pas de facturation du log).
- Scale du compute en **minutes**, sans copie de données.
- Sauvegardes **par snapshots de fichiers**, quasi instantanées, sans impact IO ; restauration et copie « in minutes rather than hours or days ».

### Réplicas Hyperscale

| Type | Nombre | Rôle |
|---|---|---|
| **HA replicas** | 0 à 4 | Basculement et lecture (même compute que le primaire) |
| **Named replicas** | Jusqu'à **30** | Lecture isolée, taille de compute propre, autre logical server possible, droits différents |
| **Geo-replicas** | Via geo-replication | DR et lecture dans une autre région |

### Limites à connaître
- Restauration croisée impossible : pas de restore non-Hyperscale → Hyperscale, ni l'inverse (les sauvegardes d'avant migration restent restaurables vers un tier non-Hyperscale pendant leur rétention).
- **Reverse migration** vers **General Purpose** seulement, **dans les 45 jours** ; pour aller vers BC : GP d'abord, puis changement de tier.
- In-Memory OLTP partiel : types de tables mémoire, variables de table, modules compilés ; **pas de tables mémoire** (durables ou non). Une base Premium/BC qui contient des objets In-Memory ne peut pas migrer en l'état.
- Pas de `DBCC CHECKDB` (→ `DBCC CHECKTABLE`).
- Pas utilisable comme **job database** d'elastic jobs ni comme hub Data Sync.
- Hyperscale n'existe **que pour SQL Database**, pas pour Managed Instance.
- Matériel premium-series / memory optimized : pas de serverless, régions limitées.
- Geo-restore seulement si la redondance de sauvegarde est géo (RA-GRS).

## Serverless : auto-scaling et auto-pause
### Paramètres

| Paramètre | Valeurs | Défaut |
|---|---|---|
| Min vCores | Dépend du max | **0,5** |
| Max vCores | Jusqu'à 80 (standard-series) | — |
| Auto-pause (GP) | **15 min** à **10 080 min** (7 jours), `-1` = désactivé | 60 min |
| Auto-pause (Hyperscale) | **60 min** à 10 080 min, `-1` = désactivé ; **preview** | 60 min |
| Mémoire | Jusqu'à **24 GB par vCore**, 240 GB max | — |

### Facturation
- Compute facturé **à la seconde** selon vCores et mémoire réellement utilisés, avec un **plancher** = min vCores et min mémoire.
- En pause : **compute à zéro**, seul le stockage est facturé.
- Le prix unitaire du vCore est **plus élevé** en serverless qu'en provisionné : rentable seulement si l'usage moyen est faible.

### Serverless ou provisionné ?

| Serverless | Provisionné |
|---|---|
| Base **single**, usage **intermittent et imprévisible**, moyenne basse | Usage régulier, moyenne élevée |
| Base neuve sans historique, taille difficile à estimer | Charge connue |
| Accepte un délai de **reprise** après pause (→ **retry logic** obligatoire) | Ne tolère aucun délai de reprise |
| Scale automatique | Scale manuel |
| — | **Plusieurs** bases intermittentes → **elastic pool** |

### Ce qui empêche ou complique l'auto-pause
Ces fonctions empêchent l'auto-pause (la base reste en ligne, l'auto-scaling continue) : dans ce cas, désactiver l'auto-pause.
- **Géo-réplication** : active geo-replication et failover groups.
- **Rétention longue terme** (LTR).
- **Alias DNS** créé sur le logical server.
- Base de synchronisation de **SQL Data Sync** (les bases hub et membres, elles, peuvent se mettre en pause).
- **Job database** des elastic jobs (une base ciblée par les jobs peut, elle, se mettre en pause).

La reprise prend en général moins d'une minute ; la première connexion reçoit l'erreur **40613** → retry logic.

## Matériel (hardware configuration)

| Configuration | Usage | Particularités |
|---|---|---|
| **Standard-series (Gen5)** | Défaut, équilibré | Seul matériel du serverless |
| **Premium-series** | CPU plus rapide, plus de vCores (Hyperscale jusqu'à 192) | Régions limitées |
| **Premium-series memory optimized** | 10,2 GB par vCore | Hyperscale, régions limitées |
| **DC-series** | Always Encrypted avec enclaves **Intel SGX** | Provisionné seulement, pas de zone redundancy ; **SGX en fin de support le 31/10/2027** |
| Fsv2-series | — | **Retiré le 1er octobre 2026** |

## Synthèse Managed Instance
MI n'a que le modèle vCore : **General Purpose**, **Next-gen General Purpose** (Elastic SAN, 32 TB, 500 bases, IOPS au-delà du quota gratuit facturées) et **Business Critical** (1 réplica lisible). Ni serverless, ni Hyperscale, mais **stop/start** en GP. Détails dans [Relationnel](01-relationnel.md).

## Exemples CLI et Bicep (approfondissement)

Syntaxe utile pour un lab, hors du périmètre d'AZ-305 (l'examen ne teste pas la syntaxe).

**Activer Azure Hybrid Benefit sur une base**

```bash
az sql db update -g rg-data -s sql-app01 -n db-orders --license-type BasePrice
```

**Convertir une base en Hyperscale avec 2 réplicas HA**

```bash
# Convertir en Hyperscale avec 2 réplicas HA
az sql db update -g rg-data -s sql-app01 -n db-orders \
  --edition Hyperscale --family Gen5 --capacity 8 --ha-replicas 2
```

**Créer une base serverless avec auto-pause**

```bash
az sql db create -g rg-dev -s sql-dev01 -n db-proto \
  --edition GeneralPurpose --compute-model Serverless --family Gen5 \
  --capacity 4 --min-capacity 0.5 --auto-pause-delay 60
```

## Tableaux de comparaison / de décision
### Les trois tiers vCore de SQL Database

| | General Purpose | Business Critical | Hyperscale |
|---|---|---|---|
| Best for | Budget, charges courantes | OLTP, faible latence IO, résilience | Défaut recommandé pour le neuf (OLTP et HTAP) |
| vCores | 2–128 | 2–128 | 2–192 |
| Stockage | 1 GB–4 TB distant | 1 GB–4 TB SSD local | 10 GB–128 TB découplé |
| IOPS max | 16 000 | 327 680 | 544 000 (SSD local), effectif selon cache |
| Mémoire / vCore | 5,1 GB | 5,1 GB | 5,1 ou 10,2 GB |
| Réplicas | 1, pas de lecture | 3 + 1 lisible | 0–4 HA lisibles + 30 named |
| Zone redundancy | Oui | Oui | Oui (choix à la création) |
| In-Memory OLTP | Non | Oui | Partiel |
| Serverless | Oui | **Non** | Oui (auto-pause preview) |
| AHB | Oui | Oui | **Non** (nouvelles bases) |
| PITR / LTR | 1–35 j (7 par défaut) / 10 ans | Idem | Idem |

### Exigence → tier

| Exigence | Choix |
|---|---|
| Petite base simple, budget mensuel fixe | DTU Basic/Standard |
| Réutiliser des licences SQL Server | vCore GP ou BC + **AHB** (+ réservation) |
| Latence 1–2 ms, In-Memory OLTP, lecture gratuite | **Business Critical** |
| Base > 4 TB, restauration rapide quelle que soit la taille | **Hyperscale** |
| Isoler des rapports lourds avec leur propre compute | Hyperscale **named replicas** |
| Base de dev utilisée quelques heures par jour | **Serverless GP** |
| Base intermittente **et** latence minimale | Contradiction : BC n'a pas de serverless, choisir la contrainte prioritaire |
| Plusieurs bases intermittentes | **Elastic pool** provisionné |

## Pièges d'examen
- **DTU + AHB** ou **DTU + réservation** : impossible.
- **Nouvelle base Hyperscale + AHB** : impossible (pas de licence SQL facturée).
- **Serverless en Business Critical**, **en DTU** ou **en elastic pool** : n'existe pas.
- **Auto-pause Hyperscale** présentée comme GA : elle est en **preview** ; GP est GA.
- **Read scale-out en General Purpose** : non.
- **Hyperscale → Business Critical** directement : non, passer par GP dans les 45 jours.
- **Restaurer un backup GP dans une base Hyperscale** : impossible.
- **BC pour une base de 10 TB** : BC plafonne à 4 TB.
- **Serverless sans retry logic** : la reprise après pause produit des erreurs de connexion transitoires prévisibles.
- **DC-series** pour un nouveau projet avec enclaves : préférer **VBS** sur standard-series.

## Questions flash
1. Quels avantages tarifaires sont réservés au modèle vCore ?
<details><summary>Réponse</summary>

**Azure Hybrid Benefit** et les **réservations** (plus serverless et Hyperscale).
</details>

2. Latence IO moyenne de General Purpose et de Business Critical ?
<details><summary>Réponse</summary>

GP **5–10 ms** ; BC **1–2 ms**.
</details>

3. Combien de named replicas et de réplicas HA pour une base Hyperscale ?
<details><summary>Réponse</summary>

Jusqu'à **30** named replicas et **0 à 4** réplicas HA.
</details>

4. Délai minimal d'auto-pause en General Purpose serverless ? En Hyperscale ?
<details><summary>Réponse</summary>

**15 minutes** en GP (GA) ; **60 minutes** en Hyperscale (preview). Défaut 60 minutes dans les deux cas.
</details>

5. Pourquoi Business Critical coûte-t-il environ 2,7 fois General Purpose ?
<details><summary>Réponse</summary>

Trois réplicas HA supplémentaires sont alloués automatiquement (et le stockage SSD local est plus cher).
</details>

6. Une base migrée en Hyperscale il y a 30 jours doit revenir en Business Critical. Comment ?
<details><summary>Réponse</summary>

Reverse migration vers **General Purpose** (possible dans les 45 jours), puis changement de tier vers BC.
</details>

7. Quelle garantie RPO/RTO offre Business Critical avec active geo-replication ?
<details><summary>Réponse</summary>

**RPO 5 s**, **RTO 30 s**, sur 100 % des heures déployées.
</details>

8. Un DTU Premium P1 supporte-t-il la zone redundancy ? Et Standard S3 ?
<details><summary>Réponse</summary>

Premium **oui** ; Basic et Standard **non**.
</details>

9. Sur quel matériel le serverless est-il disponible ?
<details><summary>Réponse</summary>

**Standard-series (Gen5)** uniquement.
</details>

10. Comment est facturé le stockage Hyperscale ?
<details><summary>Réponse</summary>

À l'**espace alloué** (minimum 10 GB), pas au maximum configuré ; le log n'est pas facturé.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/azure-sql/database/purchasing-models — DTU vs vCore, vCore recommandé, conversion en ligne, 2,7×
- https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tiers-dtu — Basic/Standard/Premium, DTU max, stockage, latences, formule avg_dtu_percent
- https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tiers-sql-database-vcore — tableau GP/BC/Hyperscale, AHB Hyperscale (déc. 2023, déc. 2026), RPO 5 s / RTO 30 s, matériel, DC-series SGX 31/10/2027, Fsv2 retiré le 01/10/2026
- https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tier-hyperscale — 128 TB, 30 named replicas, 0–4 HA, snapshots, 45 jours, limitations (In-Memory, CHECKDB, restore)
- https://learn.microsoft.com/en-us/azure/azure-sql/database/serverless-tier-overview — tiers supportés, auto-pause GP/Hyperscale, facturation à la seconde, scénarios
- https://learn.microsoft.com/en-us/azure/azure-sql/database/serverless-tier-auto-pause-resume — fonctions qui empêchent l'auto-pause, reprise en moins d'une minute, erreur 40613
- https://learn.microsoft.com/en-us/azure/azure-sql/database/high-availability-sla-local-zone-redundancy — zone redundancy par tier (Basic/Standard non)
- https://learn.microsoft.com/en-us/azure/azure-sql/database/read-scale-out — read scale-out par tier
- https://learn.microsoft.com/en-us/azure/azure-sql/managed-instance/service-tiers-managed-instance-vcore — tiers MI
