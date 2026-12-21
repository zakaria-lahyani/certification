# Migration des données non structurées — AZ-305
> Fiche détaillée du sujet « Fichiers » de la mind map de [05 — Infrastructure : migrations et réseau](../05-infra-migration-reseau.md). Domaine officiel : **Design infrastructure solutions (30–35 %)** → *Design migrations* → « Recommend a solution for migrating unstructured data ».

## L'essentiel en 5 lignes
- **Azure Storage Mover** : service **managé** de migration de partages **SMB/NFS** (NAS, serveurs de fichiers) et d'objets (**AWS S3** → Blob ; GCS, OCI, S3 compatible), typiquement **> 1 To** ou des **millions de fichiers**, one-shot ou synchro incrémentale, une seule ressource pour tous les partages.
- **AzCopy** : outil en ligne de commande pour des copies scriptées ponctuelles ou incrémentales, petit à moyen volume (**souvent < 1 To par job**), et copies service à service dans Azure.
- **Azure Data Box** (hors ligne) : appareils **120 To** ou **525 To** utiles (next-gen, interfaces jusqu'à **100 GbE**, import et export), idéal **> 40 To** avec peu ou pas de réseau ; **Data Box Disk** = 1 à 5 SSD de 8 To (**~35 To** utiles par commande), import seulement ; **Data Box Heavy retirée**.
- **Azure File Sync** : garde un **Windows Server** on-prem comme **cache** d'un partage Azure Files (**cloud tiering**, synchro multi-sites) : c'est un outil **hybride**, pas un accélérateur de transfert.
- Calcul : `temps = volume (bits) ÷ débit utile (bit/s)` ; **1 To ≈ 22 h à 100 Mbit/s**, ≈ 2,2 h à 1 Gbit/s. Si le délai est dépassé → **Data Box** pour le gros du volume, puis **delta** en ligne par Storage Mover ou AzCopy.

## Démarche de migration (guide Azure Storage)
1. **Assessment** : inventaire des sources (partages SMB, volumes NFS, espaces objets), types de données, accès, taux de changement, tolérance au downtime, exigences de sécurité et de conformité.
2. **Target selection** : Azure Files, Blob Storage / ADLS Gen2, Azure NetApp Files, disques managés (voir [05 — Non structuré](../02-stockage-donnees/05-non-structure.md)).
3. **Planning** : online ou offline, lift-and-shift possible ou non, taux de changement et tiering, besoin hybride, réplication ou sauvegarde/restauration comme stratégie.
4. **Choix des outils** (tableau ci-dessous).
5. **Exécution** : copie initiale en masse, plusieurs **synchronisations incrémentales**, puis **cutover**.

Facteurs de durée : volume total **et distribution des tailles de fichiers** (beaucoup de petits fichiers = plus lent ; les regrouper en .tar/.zip si possible).

## Storage Mover NAS
### Ce que fait le service
- Service **entièrement managé**, orchestration et suivi centralisés dans Azure : une ressource Storage Mover gère des migrations depuis des partages situés partout dans le monde.
- Ressources : **storage mover** → **projets** (un par charge) → **job definitions** (source, cible, paramètres) ; **endpoints** source et cible.
- **Agent-based** (VM agent près de la source) ou **agentless** (sans VM ; exige une connectivité **privée** vers la source et des identifiants SMB dans **Key Vault**).
- Fidélité : pour SMB, conserve arborescence, horodatages, **ACL**, attributs ; copie **metadata-only** possible (préparer les permissions, dry-run).
- Synchronisation **incrémentale** : ne transfère que les différences (et seulement les métadonnées si seules les permissions ont changé) → idéal pour le **rattrapage après Data Box**.

### Couples source → cible supportés
| Source | Cible | Mode |
|---|---|---|
| SMB 2.x / 3.x | Azure file share (SMB) | Agent ou agentless |
| SMB 2.x / 3.x | Blob container (FNS ou HNS / ADLS Gen2) | Agent ou agentless |
| NFS 3 / 4 | Azure file share NFS 4.1 | Agent ou agentless (preview) |
| NFS 3 / 4 | Blob container | Agent ou agentless (preview) |
| **AWS S3** | Blob container | Agentless (Glacier à restaurer d'abord) |
| AWS FSx for Windows (SMB), Google Cloud Storage, S3 compatible on-prem | Azure Files / Blob | Preview |
| OCI Object Storage | Blob | Agentless |
| Blob → Blob (autre compte, abonnement, région, **tenant**) ; Azure Files → Azure Files (preview) | Intra-Azure | Agentless |

- Non supporté : sources **SMB 1.x**, partages Azure Files NFS depuis une source SMB.
- Alternative hybride citée par la doc : **Azure File Sync** si l'on veut garder un accès et un cache on-prem.

## Data Box hors ligne
### La famille en décembre 2026
| Appareil | Capacité utile | Interfaces | Sens | Remarques |
|---|---|---|---|---|
| **Data Box Disk** | 8 To par disque (~7 utiles), **1 à 5 disques** → 40 To bruts, **~35 To utiles** par commande | USB 3.x / SATA 3 | **Import uniquement** | BitLocker AES 128 (logiciel) ou SED AES 256 (matériel) ; jusqu'à 430 Mo/s |
| **Data Box next-gen** | **120 To** (150 bruts) ou **525 To** (600 bruts) | 2 × 10 GbE + **2 × 100 GbE** (QSFP28) | **Import et export** | ~7 Go/s en SMB Direct/RDMA ; RAID 5 ; TPM 2.0 |
| Data Box 80 To (ancienne génération) | 80 To | 1/10 GbE | Import et export | Retirée progressivement là où la next-gen arrive |
| **Data Box Heavy** | — | — | — | **Retirée**, plus commandable |

- Seuil indicatif : Data Box est « idéale au-delà de **40 To** » quand la connectivité est nulle ou limitée.
- Sécurité : données chiffrées **AES 256** en permanence, déverrouillage par mot de passe fourni par le portail, effacement **NIST 800-88r1** après l'upload.
- Flux import : **commander** → recevoir → **copier** (SMB/NFS, ou *data copy service* qui lit directement le NAS) → **renvoyer** → upload automatique dans le compte cible.
- Cibles : Blob (block/page), Azure Files, ADLS, disques managés, niveaux d'accès directement.
- **Upload inter-régions** : l'appareil reste dans le pays d'origine, mais les données peuvent aller vers une région d'un autre pays, sans surcoût (import seulement).
- Usages : migration ponctuelle, **seeding** initial puis delta en ligne, uploads périodiques (sites isolés), **export** pour DR ou sortie d'Azure.
- Intégré au hub [Azure Migrate](02-azure-migrate.md) ; partenaires de sauvegarde (Commvault, Veeam) pour amorcer un dépôt.

### Seeding + delta : la combinaison officielle
| Phase | Outil | Volume |
|---|---|---|
| Copie initiale | **Data Box** (expédition) | Le gros du volume |
| Rattrapage des changements pendant le transport | **Storage Mover** (recommandé) ou AzCopy | Le delta |
| Hybride durable | **Azure File Sync** sur le partage Azure Files | — |

## File Sync cache local
### Fonctionnement
1. Déployer un **Storage Sync Service** dans Azure.
2. Installer l'**agent Azure File Sync** sur un ou plusieurs **Windows Server**.
3. Enregistrer chaque serveur auprès du Storage Sync Service.
4. Créer un **sync group** : un **cloud endpoint** (le partage Azure Files) + des **server endpoints** (dossiers sur les serveurs).
5. Les fichiers se synchronisent ; activer le **cloud tiering** pour libérer de l'espace local.

### Atouts
- **Cloud tiering** : seuls les fichiers fréquemment utilisés restent en cache local ; l'espace de noms complet reste visible ; les fichiers hiérarchisés sont rappelés à l'accès.
- **Multi-site** : autant de caches que nécessaire ; les changements transitent par le partage Azure, sans connexion entre serveurs.
- **Reprise** : un nouveau Windows Server + l'agent → l'espace de noms redescend d'Azure.
- **Sauvegarde côté cloud** : Azure Backup des partages Azure Files (snapshots).
- **Migration en arrière-plan** sans interrompre les utilisateurs, permissions conservées.

### Limites de conception
- La source doit être un **Windows Server** (pas un NAS) ; pour un NAS → Storage Mover vers Azure Files, puis File Sync en agence si besoin de cache.
- Passe par le **même lien réseau** : ne résout pas un problème de bande passante pour la copie initiale (on peut amorcer avec Data Box).
- Le guide la recommande pour une migration ponctuelle **seulement si File Sync est déjà déployé et configuré**.

## Un To un jour
### La formule
`temps (s) = volume (octets) × 8 ÷ débit utile (bit/s)`, avec **1 To = 10¹² octets = 8 × 10¹² bits** (unités décimales des fournisseurs).

| Débit utile | Temps pour 1 To |
|---|---|
| 100 Mbit/s | 8×10¹² ÷ 10⁸ = 80 000 s ≈ **22 h** |
| 200 Mbit/s | ≈ 11 h |
| 500 Mbit/s | ≈ 4,4 h |
| 1 Gbit/s | ≈ **2,2 h** |
| 10 Gbit/s | ≈ 13 min |

- Appliquer un **taux d'utilisation** réaliste (souvent 70–80 %) : le lien sert aussi la production.
- Ne pas confondre **octets (o, B)** et **bits (b)** : un facteur 8.

### Exemples pas à pas
**50 To, lien 300 Mbit/s utilisé à 80 %, délai 10 jours**
1. Volume : 50 × 8×10¹² = 4×10¹⁴ bits.
2. Débit utile : 0,8 × 300×10⁶ = 2,4×10⁸ bit/s.
3. Temps : 4×10¹⁴ ÷ 2,4×10⁸ ≈ 1,67×10⁶ s ≈ **19 jours** > 10 → **Data Box 120 To** puis delta en ligne.

**40 To, lien dédié 500 Mbit/s, 70 % utilisable**
1. 40 × 8×10¹² = 3,2×10¹⁴ bits ; 0,7 × 5×10⁸ = 3,5×10⁸ bit/s.
2. 3,2×10¹⁴ ÷ 3,5×10⁸ ≈ 914 000 s ≈ **10,6 jours** (7,4 jours si l'on oublie les 70 %).

**300 To, 100 Mbit/s, 3 semaines**
- 300 × 22 h ≈ 6 600 h ≈ **275 jours** → **Data Box 525 To** (ou trois 120 To).

**Delta après Data Box** : 2 % de 80 To = 1,6 To ; à 140 Mbit/s utiles : 1,28×10¹³ ÷ 1,4×10⁸ ≈ 91 000 s ≈ **25 h**.

## AzCopy et les autres outils
### AzCopy
```bash
# Authentification Entra ID (ou jeton SAS dans l'URL)
azcopy login

# Copie récursive d'un dossier local vers un conteneur Blob
azcopy copy "/mnt/partage/projets" "https://compte.blob.core.windows.net/projets" --recursive

# Synchronisation incrémentale (ne copie que les différences)
azcopy sync "/mnt/partage/projets" "https://compte.blob.core.windows.net/projets" --recursive

# Copie service à service dans Azure (backbone, pas de transit par le client)
azcopy copy "https://src.blob.core.windows.net/c?<SAS>" "https://dst.blob.core.windows.net/c?<SAS>" --recursive
```
- Toujours en **HTTPS REST** ; scriptable (filtres, métadonnées) ; S3 → Blob et GCS → Blob possibles (typiquement < 1 To) ; pas conçu pour des millions de fichiers.

### Panorama des outils
| Besoin | Outil |
|---|---|
| Migration managée de NAS SMB/NFS, > 1 To, millions de fichiers, one-shot ou continue ; S3 → Blob | **Azure Storage Mover** |
| Copie scriptée, petit/moyen volume, service à service | **AzCopy** (aussi robocopy, rsync) |
| Garder le serveur Windows comme cache, multi-sites | **Azure File Sync** |
| Ingestion **continue** vers Blob avec cache local (appliance virtuelle, NFS/SMB) | **Azure Data Box Gateway** |
| Gros volume, bande passante insuffisante, sites isolés | **Azure Data Box** / Data Box Disk |
| Copie intégrée à un pipeline de données planifié | **Azure Data Factory** (voir [08 — Intégration et analyse](../02-stockage-donnees/08-integration-analyse.md)) |
| Copie ponctuelle avec interface graphique | **Azure Storage Explorer** |
| VMs et leurs disques | **Azure Migrate** |
| Archives sur bandes | Guide de migration des bandes, partenaires (Tape Ark) |
| Cibles non natives (Azure NetApp Files, Lustre), tiering avancé | Partenaires ISV (Komprise, Cirata, Data Dynamics, Atempo) |

## Cas d'énoncé résolus
| Énoncé | Raisonnement | Réponse |
|---|---|---|
| 5 To sur un NAS SMB, lien 500 Mbit/s, une semaine de délai | 5 × 22 h ÷ 5 ≈ 22 h de transfert → tient largement | **Storage Mover** (ou AzCopy si scripté ponctuel) |
| 200 To, lien 1 Gbit/s partagé, deux semaines | 200 × 2,2 h ≈ 440 h ≈ 18 jours à pleine vitesse → délai dépassé | **Data Box** (seeding) puis **delta** en ligne |
| 30 To dans une agence sans réseau correct, import seul | Volume sous les 40 To, pas d'export | **Data Box Disk** (jusqu'à ~35 To par commande) |
| Les utilisateurs d'agence doivent garder un accès local rapide après la migration | Besoin hybride, pas de transfert ponctuel | **Azure File Sync** + cloud tiering |
| Bucket **AWS S3** de plusieurs dizaines de To vers Blob | Cloud à cloud, managé | **Storage Mover** (S3 → Blob) |
| Copie quotidienne de fichiers dans un pipeline ETL | Orchestration et planification | **Azure Data Factory** |

- Toujours vérifier aussi la **cible** : partage SMB/NFS conservé → **Azure Files** ; objets, data lake, archivage → **Blob Storage** (hiérarchique si analytique) ; performances NAS d'entreprise → **Azure NetApp Files** (voir [Stockage non structuré](../02-stockage-donnees/05-non-structure.md)).
- Le débit **utile** est rarement le débit nominal du lien : partage avec la production, latence, petits fichiers ; prévoir une marge.
- Le délai de livraison et de retour d'un Data Box compte aussi dans le calendrier : il ne bat le réseau que si le volume est vraiment important ou le lien vraiment faible.

## Tableaux de comparaison / de décision
| | Storage Mover | AzCopy | File Sync | Data Box |
|---|---|---|---|---|
| Nature | Service managé | Outil CLI | Synchro hybride | Transfert physique |
| Réseau requis | Oui | Oui | Oui | Non (expédition) |
| Volume typique | > 1 To, millions de fichiers | < 1 To par job | Tout volume, en continu | > 40 To |
| Source | NAS SMB/NFS, Windows/Linux, S3, autres clouds | Local, SMB/NFS montés, S3, Azure | **Windows Server** | Tout ce qui se copie sur l'appareil |
| Après migration | Source vidée | — | **Serveur conservé** en cache | — |

## Pièges d'examen
- **AzCopy pour des dizaines de To** sur un lien lent : faire le calcul ; au-delà du délai → **Data Box**.
- **File Sync pour accélérer** une migration : il passe par le même lien ; c'est un outil hybride.
- **File Sync depuis un NAS** : la source doit être un Windows Server → Storage Mover.
- **Data Box Disk pour 80 To** : max ~35 To par commande → Data Box 120 To.
- **Data Box Heavy** : retirée → Data Box next-gen 525 To.
- **Data Box Disk pour exporter** des données d'Azure : import seulement → Data Box.
- Oublier le **delta** des fichiers modifiés pendant le transport de la Data Box.
- Confondre bits et octets (« 100 Mo/s » ≠ « 100 Mbit/s ») : facteur 8.
- Oublier le **taux d'utilisation** du lien (70–80 %) dans un calcul.
- **Storage Mover** confondu avec **File Sync** : « File Sync garde le serveur, Storage Mover le vide ».

## Questions flash
1. Quel outil managé pour migrer un NAS SMB de 30 To et 20 millions de fichiers vers Azure Files ?
<details><summary>Réponse</summary>

**Azure Storage Mover**.
</details>

2. Capacités utiles des Data Box next-gen ?
<details><summary>Réponse</summary>

**120 To** et **525 To**.
</details>

3. Capacité maximale d'une commande Data Box Disk ?
<details><summary>Réponse</summary>

**5 disques de 8 To** → environ **35 To** utiles ; import seulement.
</details>

4. Combien de temps pour transférer 1 To à 100 Mbit/s ?
<details><summary>Réponse</summary>

Environ **22 heures** (8×10¹² ÷ 10⁸ = 80 000 s).
</details>

5. Que faire des fichiers modifiés pendant le transport d'une Data Box ?
<details><summary>Réponse</summary>

Une **synchronisation delta en ligne** avec **Storage Mover** (ou AzCopy sync) avant le cutover.
</details>

6. Dix agences veulent un accès local rapide aux fichiers les plus utilisés d'un partage Azure. Solution ?
<details><summary>Réponse</summary>

**Azure File Sync** avec **cloud tiering** sur un Windows Server par agence.
</details>

7. Quel outil pour copier ponctuellement 300 Go entre deux comptes de stockage par script ?
<details><summary>Réponse</summary>

**AzCopy** (copie service à service).
</details>

8. 60 To en 10 jours sur 100 Mbit/s : le réseau suffit-il ?
<details><summary>Réponse</summary>

Non : 60 × 8×10¹² ÷ 10⁸ ≈ 4,8×10⁶ s ≈ **56 jours** → **Data Box**.
</details>

9. Quel outil pour migrer des objets AWS S3 vers Blob de façon managée ?
<details><summary>Réponse</summary>

**Azure Storage Mover** (agentless) ; AzCopy pour un petit volume scripté.
</details>

10. Quel appareil supporte l'export de données d'Azure vers l'on-prem ?
<details><summary>Réponse</summary>

**Azure Data Box** (import et export) ; Data Box Disk ne fait que de l'import.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/storage/common/storage-migration-overview — étapes, tableau des outils par scénario, seuils > 1 To / < 1 To, Data Box + Storage Mover
- https://learn.microsoft.com/en-us/azure/storage-mover/service-overview — Storage Mover : sources/cibles, agent ou agentless, rattrapage après Data Box
- https://learn.microsoft.com/en-us/azure/databox/data-box-overview — 120 / 525 To, > 40 To, 100 GbE, import/export, Heavy retirée, AES 256, NIST
- https://learn.microsoft.com/en-us/azure/databox/data-box-disk-overview — 8 To par disque, 5 disques, ~35 To, import seulement
- https://learn.microsoft.com/en-us/azure/storage/file-sync/file-sync-introduction — File Sync, cloud tiering, multi-site, sync group
- https://learn.microsoft.com/en-us/azure/storage/common/storage-use-azcopy-v10 — AzCopy
