# Redondance du stockage — AZ-305
> Fiche détaillée du sujet « Redondance » de la mind map de [02 — Stockage des données](../02-stockage-donnees.md). Domaine officiel : **Design data storage solutions (20–25 %)** — *Recommend a solution for storing unstructured data* et *Recommend a data storage solution to balance features, performance, and costs* (choix de la redondance).

## L'essentiel en 5 lignes
- Principe : on choisit la redondance selon la panne à survivre : disque (LRS), zone (ZRS), région (GRS), zone et région (GZRS).
- Durabilité : LRS 11 neuf, ZRS 12, géo 16 ; la copie secondaire est asynchrone et toujours LRS, même en GZRS.
- Le préfixe RA- permet de lire le secondaire à tout moment ; sans RA, il faut un failover. Azure Files n'offre jamais de RA.
- Archive n'existe qu'en LRS, GRS et RA-GRS ; Smart tier exige au contraire ZRS, GZRS ou RA-GZRS.
- Unplanned failover : perte possible après la Last Sync Time et compte converti en LRS ; planned failover : sans perte, le compte reste géo.

## Les six options

| Option | Réplication primaire | Copie secondaire | Durabilité annuelle | Survit à | Lecture secondaire |
|---|---|---|---|---|---|
| **LRS** | 3 copies, 1 datacenter, synchrone | — | ≥ 99,999999999 % (11 neuf) | Disque, nœud, rack | — |
| **ZRS** | 3 zones, synchrone | — | ≥ 99,9999999999 % (12 neuf) | Perte d'une zone (lecture et écriture continuent) | — |
| **GRS** | LRS | LRS dans la région secondaire, **asynchrone** | ≥ 16 neuf | Perte de la région | Après failover |
| **RA-GRS** | LRS | Idem | ≥ 16 neuf | Région | **Toujours** |
| **GZRS** | ZRS | LRS dans la région secondaire, asynchrone | ≥ 16 neuf | Zone **et** région | Après failover |
| **RA-GZRS** | ZRS | Idem | ≥ 16 neuf | Zone et région | **Toujours** |

### Lecture des sigles
- **L** = Local, **Z** = Zones, **G** = Géo, **RA** = Read Access (lecture à tout moment).
- La région secondaire est la **région appairée** ; elle n'est pas choisie librement pour GRS/GZRS.
- La copie secondaire est toujours **LRS** (même en GZRS) : après un failover, on perd la redondance zonale tant qu'on ne reconfigure pas.

## ZRS : haute disponibilité zonale, sans Archive
### ZRS : la haute disponibilité régionale
- Les écritures sont confirmées après réplication **synchrone** dans **trois zones** : une panne de zone n'interrompt ni lectures ni écritures.
- Recommandé pour : **data lakes ADLS Gen2**, **Azure Files** critiques, applications qui doivent rester disponibles pendant une panne de zone, **résidence stricte** (aucune copie hors région).
- Prérequis de **Smart tier** (ZRS, GZRS, RA-GZRS).

### Pourquoi « sans Archive »
- Le tier **Archive** n'est pas supporté en **ZRS, GZRS, RA-GZRS** : « LRS, GRS, and RA-GRS only ».
- Conséquence de conception : un compte qui doit être **zonal** ET archiver → séparer en **deux comptes** (un ZRS/GZRS chaud, un LRS/GRS d'archive), ou se contenter de **Cold** (en ligne, supporté en ZRS).
- Un compte avec des données Archive ne peut pas être converti en ZRS sans réhydrater (migration manuelle).

### Arbre de décision

| Question | Oui | Non |
|---|---|---|
| Les données sont-elles reconstituables, coût minimal ? | **LRS** | Question 2 |
| Doit-on survivre à une panne de **zone** sans interruption ? | Question 3 | Question 4 |
| Doit-on aussi survivre à une panne de **région** ? | **GZRS** (RA-GZRS si lecture pendant la panne) | **ZRS** |
| Doit-on survivre à une panne de **région** ? | **GRS** (RA-GRS si lecture pendant la panne) | **LRS** |
| Archive requis ? | Exclure ZRS/GZRS/RA-GZRS | — |
| Données interdites hors de la région ? | **ZRS** ou **LRS** seulement | — |

## Lecture du secondaire : le préfixe RA-
### Fonctionnement
- Endpoint secondaire : `https://<compte>-secondary.blob.core.windows.net` (idem pour queue et table ; pas de lecture secondaire pour Azure Files).
- Les données y sont **éventuellement cohérentes** : la réplication est asynchrone, une lecture peut retourner une donnée plus ancienne que le primaire.
- **Last Sync Time** (propriété du compte) : « the most recent time at which data from the primary region was also written to the secondary region ». Les écritures postérieures peuvent être perdues en cas de failover non planifié.
- Conception d'application : lire sur le secondaire quand le primaire échoue (pattern de retry vers le secondaire), ou servir des lectures géographiquement proches.

### Geo priority replication
- Option qui garantit un **RPO ≤ 15 minutes** pour les **block blobs** (SLA de réplication).
- À citer quand l'énoncé exige un RPO géo **garanti** ; sans elle, la réplication est asynchrone sans engagement chiffré.
- Ne pas confondre avec la **priority replication** de l'object replication (99 % des objets en 15 minutes, même continent).

## Failover du compte

| | Planned failover | Unplanned (customer-managed) failover |
|---|---|---|
| Quand | Test de DR, migration, la région primaire fonctionne | Région primaire indisponible |
| Perte de données | **Aucune attendue** | **Possible** (écritures après la Last Sync Time) |
| Redondance après | Le compte reste géo (**GRS**), rôles inversés | Compte converti en **LRS** ; copie de l'ancien primaire supprimée |
| HNS | Supporté | Supporté |

- Non supporté : comptes avec **object replication** (source ou destination) pour le failover géré par le client, comptes **premium block blobs**.
- Après un unplanned failover, il faut **reconfigurer** la géo-redondance (et le compte LRS issu d'un failover ne peut pas être converti directement en ZRS/GZRS).
- **Microsoft-managed failover** : déclenché par Microsoft seulement dans des circonstances extrêmes, pour une **région entière** (jamais pour un compte isolé) ; ne pas en faire un plan de DR, utiliser le failover géré par le client.
- Détails procéduraux : [AZ-104 comptes](../../../04-az-104/topics/02-stockage/02-compte.md) ; stratégie de continuité : [Continuité non structurée](../03-continuite/05-non-structure.md).

## Changer de redondance

| Changement | Méthode | Remarques |
|---|---|---|
| Ajouter / retirer la géo ou le RA (LRS ↔ GRS, GRS ↔ RA-GRS, ZRS ↔ GZRS) | **Switch** de SKU | Simple modification de configuration |
| Ajouter / retirer les zones (LRS ↔ ZRS, GRS ↔ GZRS) | **Conversion** (en place) | Pas de SLA de durée, démarre en général sous **72 h**, pas de perte ; attendre **24 h** entre deux conversions zonales |
| LRS → GZRS | Deux étapes | — |
| Changer de région, compte premium block blob, données Archive à conserver | **Migration manuelle** (AzCopy, object replication…) | — |

- Conversion bloquée si **NFSv3** est activé sur Blob ou si des partages **NFSv4.1** Azure Files ont des endpoints publics.

## Redondance par service

| Service | Options | À retenir |
|---|---|---|
| Blob GPv2 | Les six | Archive : LRS/GRS/RA-GRS ; Smart tier : ZRS/GZRS/RA-GZRS |
| ADLS Gen2 | Les six | ZRS recommandé pour un lac |
| Premium block blobs | LRS, ZRS | Pas de géo, pas de conversion |
| Azure Files SMB HDD | LRS, ZRS, GRS, GZRS | **Pas de RA** |
| Azure Files SSD | LRS, ZRS | — |
| Azure Files NFS HDD (preview) | LRS | — |
| Managed disks | LRS ou ZRS selon le type (**Ultra : LRS** seulement) | DR régional → Azure Site Recovery |
| Elastic SAN | LRS, ZRS | — |
| Sauvegardes Azure SQL Database | LRS, ZRS, GRS | Geo-restore seulement si sauvegardes géo |
| Sauvegardes SQL Managed Instance | LRS, ZRS, GRS, **GZRS** | — |
| Azure SQL Database (compute) | Zone redundancy : GP, BC, Hyperscale, Premium ; **pas** Basic ni Standard | Hyperscale : à la création |
| Cosmos DB | Zones par région + multi-région | 99,999 % en lecture multi-région ; en écriture seulement avec multi-region writes |

Bases de données : [Relationnel](01-relationnel.md), [Cosmos DB](04-cosmos-db.md). HA et zones en général : [Haute disponibilité](../03-continuite/06-ha.md).

## Coût relatif et compromis
- **LRS** est l'option « lowest-cost » ; chaque niveau ajouté (zones, géo, lecture RA) augmente le prix (ordre détaillé : voir Points non confirmés).
- Réactiver la géo-redondance après un unplanned failover **facture la re-réplication** vers la nouvelle région secondaire (et impose de réhydrater les blobs Archive).
- **LRS** suffit pour : données reconstituables, copies de travail, données déjà répliquées ailleurs (ex. object replication), environnements de test.
- **ZRS** pour la HA sans sortir de la région ; **GZRS** pour les données critiques qui doivent survivre aux deux types de pannes.

## Scénarios de conception

| Scénario | Redondance | Justification |
|---|---|---|
| Site web statique et images produits, lecture mondiale, tolère des données un peu anciennes pendant une panne | **RA-GZRS** | Zone + région, lectures servies par le secondaire sans attendre le failover |
| Data lake de production (Spark, Delta) en Europe, résidence UE stricte | **ZRS** (ADLS Gen2) | HA zonale, aucune copie hors de la région ; DR par recalcul ou copie contrôlée |
| Archives légales 7 ans en WORM, rarement lues, coût minimal | **GRS** + Archive | Archive interdit en ZRS/GZRS ; copie régionale pour la durabilité |
| Fichiers temporaires d'un traitement batch, reconstituables | **LRS** | Le moins cher |
| Partage Azure Files SMB critique, panne de zone tolérée sans interruption | **ZRS** (SSD ou HDD) | Pas de RA possible pour Files |
| Sauvegardes Azure SQL Database avec exigence de geo-restore | Sauvegardes **GRS** | Geo-restore impossible sans copie géo |
| Disques de VM SQL dans deux zones | Disques **ZRS** (Premium SSD) ou deux VM zonales avec AG | Ultra Disk ne fait pas de ZRS |

### Exemple : quelle perte en cas de sinistre ?
- Compte GRS, Last Sync Time = 10 h 42, panne de la région primaire à 10 h 55, unplanned failover à 11 h 30.
- Les écritures entre **10 h 42 et 10 h 55** peuvent être perdues (RPO effectif ≈ 13 min) ; l'indisponibilité en écriture dure de 10 h 55 jusqu'à la fin du failover.
- Avec RA-GRS, les **lectures** reprennent dès 10 h 55 sur l'endpoint secondaire (données de 10 h 42) ; avec Geo priority replication, l'écart est garanti ≤ 15 min pour les block blobs.
- Après le failover : compte **LRS** dans l'ancienne région secondaire → réactiver GRS (nouvelle copie initiale à facturer et attendre).

### Points de vigilance côté application
- Une application qui lit sur l'endpoint `-secondary` doit **tolérer des données anciennes** (cohérence éventuelle) et ne jamais y écrire.
- Surveiller la **Last Sync Time** pour décider d'un failover et estimer la perte.
- Après un failover, les endpoints DNS du compte pointent vers la nouvelle région : les chaînes de connexion ne changent pas, mais les **private endpoints** et règles réseau de la région secondaire doivent exister à l'avance.
- Tester le DR avec un **planned failover** (sans perte) plutôt qu'avec un unplanned.
- Combiner redondance et **protection des données** : la réplication recopie aussi les suppressions et les corruptions ; soft delete, versioning et WORM restent nécessaires ([Protection des blobs](06-protection-blobs.md)).

## Exemples CLI et Bicep (approfondissement)

Syntaxe utile pour un lab, hors du périmètre d'AZ-305 (l'examen ne teste pas la syntaxe).

**Lire la Last Sync Time**

```bash
az storage account show -g rg-web -n stwebprod --expand geoReplicationStats \
  --query "geoReplicationStats.{status:status, lastSync:lastSyncTime}"
```

**Passer un compte en RA-GRS**

```bash
az storage account update -g rg-web -n stwebprod --sku Standard_RAGRS
```

**Compte ADLS Gen2 en ZRS (Bicep)**

```bicep
resource lake 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'stlakeprodweu01'
  location: 'westeurope'
  kind: 'StorageV2'
  sku: { name: 'Standard_ZRS' }
  properties: {
    isHnsEnabled: true
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
  }
}
```

## Tableaux de comparaison / de décision

| Exigence de l'énoncé | Choix |
|---|---|
| « Minimize cost », données reconstituables | **LRS** |
| « Remain available if a datacenter / zone fails » | **ZRS** |
| « Data must not leave the region » + HA | **ZRS** |
| « Survive a regional outage » | **GRS** (ou GZRS) |
| « Read from the secondary during an outage without failover » | **RA-GRS** / **RA-GZRS** |
| Zone + région + lecture secondaire permanente | **RA-GZRS** |
| Archivage au coût minimal avec protection régionale | **GRS** + Archive |
| Smart tier | ZRS / GZRS / RA-GZRS |
| RPO géo garanti de 15 min | **Geo priority replication** |
| Azure Files lisible pendant une panne régionale | Impossible en RA → failover ou solution applicative |

## Pièges d'examen
- **GRS = lecture du secondaire à tout moment** : faux, il faut le préfixe **RA**.
- **Archive en ZRS / GZRS / RA-GZRS** : non supporté.
- **Smart tier en LRS ou GRS** : non, redondance zonale requise.
- **ZRS protège d'une panne régionale** : non, seulement d'une panne de zone.
- **GZRS : la copie secondaire est zonale** : non, elle est LRS.
- **Unplanned failover sans perte** : faux, perte des écritures après la Last Sync Time et compte converti en LRS.
- **Azure Files RA-GRS** : pas de lecture secondaire.
- **Premium block blobs en GRS** : seulement LRS ou ZRS.
- **Choisir la région secondaire de GRS** : c'est la région appairée.
- **Résidence stricte avec GRS** : la copie part dans la région appairée ; utiliser ZRS ou LRS.

## Questions flash
1. Durabilité annuelle de LRS, ZRS, GRS ?
<details><summary>Réponse</summary>

Au moins **11**, **12** et **16 neuf**.
</details>

2. Quelles redondances excluent le tier Archive ?
<details><summary>Réponse</summary>

**ZRS, GZRS, RA-GZRS**.
</details>

3. Différence entre GRS et RA-GRS ?
<details><summary>Réponse</summary>

RA-GRS permet de **lire le secondaire à tout moment** ; GRS seulement après un failover.
</details>

4. Que mesure la Last Sync Time ?
<details><summary>Réponse</summary>

Le dernier instant où toutes les écritures du primaire étaient aussi dans le secondaire : borne de la perte possible.
</details>

5. Quel RPO garantit la Geo priority replication ?
<details><summary>Réponse</summary>

**≤ 15 minutes** pour les block blobs.
</details>

6. Que devient un compte après un unplanned failover ?
<details><summary>Réponse</summary>

Il est converti en **LRS** dans la nouvelle région primaire ; il faut reconfigurer la géo-redondance.
</details>

7. Azure Files supporte-t-il RA-GZRS ?
<details><summary>Réponse</summary>

**Non** (ni RA-GRS) : pas de lecture sur le secondaire.
</details>

8. Comment passer de LRS à ZRS ?
<details><summary>Réponse</summary>

Par une **conversion** (démarre en général sous 72 h, sans perte, sans SLA de durée), ou par migration manuelle.
</details>

9. Quelle redondance pour des données qui ne doivent jamais quitter la région mais rester disponibles en cas de panne de zone ?
<details><summary>Réponse</summary>

**ZRS**.
</details>

10. Quelles redondances pour un compte premium block blobs ?
<details><summary>Réponse</summary>

**LRS** ou **ZRS** uniquement.
</details>

## Points non confirmés
- Ordre de prix supposé : LRS < ZRS < GRS < RA-GRS ≈ GZRS < RA-GZRS. Il n'est pas écrit sur les pages consultées ; à contrôler dans la grille tarifaire de la région.
- La réplication géo (GRS, GZRS) serait facturée en plus du stockage (transfert de données de géo-réplication). La page DR ne le confirme que pour la re-réplication après un failover.

## Sources
- https://learn.microsoft.com/en-us/azure/storage/common/storage-redundancy — options, durabilité, synchrone/asynchrone, geo priority replication, Azure Files sans RA, Archive
- https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview — Archive : LRS, GRS, RA-GRS seulement
- https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-smart — Smart tier en ZRS/GZRS/RA-GZRS
- https://learn.microsoft.com/en-us/azure/storage/common/storage-disaster-recovery-guidance — planned vs unplanned failover, Microsoft-managed failover, Last Sync Time, LRS après failover, coût de re-réplication
- https://learn.microsoft.com/en-us/azure/storage/common/redundancy-migration — switch, conversion, 72 h, 24 h, migration manuelle
- https://learn.microsoft.com/en-us/azure/storage/common/storage-account-overview — redondances par type de compte
- https://learn.microsoft.com/en-us/azure/storage/files/storage-files-planning — redondance Azure Files
- https://learn.microsoft.com/en-us/azure/virtual-machines/disks-types — Ultra Disk sans ZRS
- https://learn.microsoft.com/en-us/azure/storage/blobs/object-replication-overview — priority replication de l'object replication
- https://learn.microsoft.com/en-us/azure/azure-sql/database/features-comparison — redondance des sauvegardes SQL DB / MI
- https://learn.microsoft.com/en-us/azure/azure-sql/database/high-availability-sla-local-zone-redundancy — zone redundancy par tier SQL
