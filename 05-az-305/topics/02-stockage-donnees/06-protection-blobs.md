# Protection et durabilité des blobs — AZ-305
> Fiche détaillée du sujet « Protection blobs » de la mind map de [02 — Stockage des données](../02-stockage-donnees.md). Domaine officiel : **Design data storage solutions (20–25 %)** — *Recommend a data solution for protection and durability* (bloc semi-structuré / non structuré).

## L'essentiel en 5 lignes
- Principe : une parade par menace (erreur, corruption, admin malveillant, sinistre) : soft delete, PITR, WORM verrouillé, copie hors du compte.
- Socle Microsoft : resource lock, container soft delete et blob soft delete (1 à 365 jours) ; versioning en plus contre les écrasements.
- Point-in-time restore : versioning, change feed et soft delete requis ; block blobs Hot ou Cool, GPv2 standard ; jamais sur HNS.
- WORM : time-based retention (jusqu'à 146 000 jours) ou legal hold ; seule une politique verrouillée satisfait SEC 17a-4(f), prolongeable mais jamais raccourcie.
- Hors du compte : Azure Backup vaulted (10 ans) ; object replication, impossible sur HNS ; CMK et Defender for Storage complètent.

## Carte des menaces et des parades

| Menace | Parade | Disponible avec HNS (ADLS Gen2) |
|---|---|---|
| Suppression du compte ou changement de configuration | **Resource lock** (CanNotDelete / ReadOnly) | Oui |
| Suppression d'un conteneur | **Container soft delete** | Oui |
| Suppression d'un blob | **Blob soft delete** | Oui |
| Écrasement d'un blob | **Versioning** (ou snapshot manuel) | **Non** |
| Corruption d'un ensemble de blobs (bug applicatif, ransomware) | **Point-in-time restore** | **Non** |
| Suppression ou modification par un admin malveillant, conformité | **Immutable storage locked** | Conteneur oui, version non |
| Perte du compte ou de la région, sauvegarde hors du compte | **Azure Backup vaulted** | Oui |
| Copie asynchrone vers un autre compte / une autre région | **Object replication** | **Non** (AzCopy, Data Factory ou GZRS à la place) |
| Clé compromise, exigence « nos clés » | **CMK** + infrastructure encryption | Oui |
| Malware déposé dans un conteneur | **Defender for Storage** (malware scanning) | — |

## Soft delete et versioning
### Blob soft delete
- Conserve les blobs (et versions/snapshots) supprimés pendant **1 à 365 jours** ; Microsoft recommande au moins **7 jours**.
- Sur un compte **sans versioning**, protège aussi l'écrasement (snapshot soft-deleted) ; **avec versioning**, l'écrasement crée une version et soft delete protège les suppressions de versions.
- **Undelete** restaure toutes les versions soft-deleted d'un blob mais ne remet pas une ancienne version en version courante (il faut la copier).
- HNS : soft delete supporté pour fichiers et répertoires, mais protège les **suppressions seulement**, pas les écrasements.
- Ne protège pas contre un admin : il peut désactiver la fonction ou attendre l'expiration.

### Container soft delete
- **1 à 365 jours**, défaut **7 jours**.
- Restaure le conteneur entier (blobs, versions, snapshots), sous son **nom d'origine** ; ne restaure pas un blob isolé dans un conteneur vivant.
- Supporté avec HNS (il faut connaître le nom exact du conteneur).

### Versioning
- Chaque écriture ou suppression conserve la version précédente → protège **écrasements et suppressions** de blobs.
- Ne protège **pas** la suppression du conteneur ou du compte (→ container soft delete, resource lock).
- Coût : chaque version est facturée ; « Microsoft recommends maintaining fewer than 1,000 versions per blob » → règle de **lifecycle** pour supprimer ou tierer les anciennes versions.
- **Non supporté sur HNS**.
- Prérequis du PITR, de l'object replication et du WORM au niveau version.

## Point-in-time restore (pas sur HNS)
- **Point-in-time restore** : restaure l'état des **block blobs** d'un compte ou de plages de préfixes (jusqu'à **10 plages lexicographiques** par restauration) à une date donnée.
- Prérequis, dans cet ordre : **soft delete**, **change feed**, **versioning**.
- Comptes **general-purpose v2 standard** uniquement ; données en **Hot et Cool** seulement (Archive non restauré).
- Rétention PITR **au moins un jour de moins** que la rétention du soft delete (soft delete 7 jours → PITR 1 à 6 jours).
- **Non supporté** : comptes HNS, comptes avec **version-level immutability**, restauration de **conteneurs supprimés** (→ container soft delete).
- Une seule restauration à la fois par compte ; restaurer au-delà de 90 jours est déconseillé si le taux de modification est élevé.
- Cas d'examen : « une application a corrompu des milliers de blobs hier à 14 h, revenir à 13 h 55 ».

## Immuabilité WORM : politiques verrouillées
### Deux politiques, deux portées

| Politique | Durée | Usage |
|---|---|---|
| **Time-based retention** | **1 à 146 000 jours** (400 ans) | Rétention réglementaire connue (7 ans = 2 557 jours) |
| **Legal hold** | Jusqu'à levée explicite ; un ou plusieurs **tags** alphanumériques | Enquête, litige, durée inconnue |

| Portée | Prérequis | HNS |
|---|---|---|
| **Container-level WORM** | — | **Supporté** |
| **Version-level WORM** | **Versioning** | **Non supporté** |

### Locked ou unlocked

| | Unlocked | Locked |
|---|---|---|
| Modifier / supprimer la politique | Oui | **Non** |
| Prolonger | Oui | Oui (**5 fois max** au niveau conteneur ; illimité au niveau version) |
| Raccourcir | Oui | **Jamais** |
| Conformité SEC 17a-4(f), CFTC, FINRA | **Non** (test) | **Oui** (évaluée par Cohasset) |
| Suppression du compte | — | **Bloquée** tant qu'un conteneur porte un legal hold ou une politique locked |

- Le WORM protège contre **tout le monde**, y compris le propriétaire de l'abonnement : on peut créer et lire, pas modifier ni supprimer avant la fin de la rétention.
- Compatible avec **tous les tiers** (Hot à Archive) et **toutes les redondances**.
- Incompatible avec le **point-in-time restore** (au niveau version) et le **last access time tracking**.
- Journaux sous WORM : **allowProtectedAppendWrites** autorise l'ajout de nouveaux blocs à un **append blob** d'un conteneur protégé (rien n'est modifié ni supprimé) ; **allowProtectedAppendWritesAll** étend ce droit aux block blobs (API Data Lake, Data Factory). Réglable tant que la politique n'est pas verrouillée, figé ensuite.
- Bon ordre : activer le **soft delete avant** l'immuabilité, poser un **resource lock**, puis verrouiller la politique après validation.

### Ce qui n'est pas du WORM

| Fonction | Pourquoi ce n'est pas suffisant |
|---|---|
| Soft delete | Un admin peut le désactiver ; 365 jours max |
| Versioning | Les versions peuvent être supprimées |
| PITR | Dépend du versioning et du soft delete |
| Resource lock | Protège la ressource ARM, pas les données ; un Owner peut le retirer |
| Politique unlocked | Supprimable |

## Copies hors du compte
### Object replication
- Copie **asynchrone** de block blobs d'un compte source vers un compte destination (même région ou autre région).
- Prérequis : **change feed** sur la source, **versioning** sur source et destination ; comptes GPv2 ou premium block blob, **même type** des deux côtés.
- Jusqu'à **1 000 règles** par politique ; une source vers **deux destinations** au plus.
- **Priority replication** : « 99.0% of objects within 15 minutes » quand source et destination sont sur le même continent, avec SLA.
- Non compatible avec le **customer-managed failover** des comptes source et destination.
- **Non supporté sur les comptes HNS** (ADLS Gen2) ni pour les blobs écrits par les API Data Lake ; un lac se copie avec AzCopy, Data Factory ou une redondance géo.
- Pas de snapshots répliqués ; un blob passé en **Archive** (source ou destination) n'est plus répliqué.
- Usages : copie de lecture proche des utilisateurs, séparation dev/prod, minimiser la latence, copie vers un compte en autre région sans GRS.

### Azure Backup for blobs

| | Operational backup | Vaulted backup |
|---|---|---|
| Où sont les données | Dans le compte source (basé sur PITR) | **Backup vault** (hors du compte) |
| Rétention | Jusqu'à **360 jours** | Jusqu'à **10 ans** |
| Protège contre | Corruption, suppression accidentelle | Suppression du compte, ransomware, admin malveillant (avec immutabilité/soft delete du coffre) |

Coffres, immutabilité et MUA : [AZ-104 coffres](../../../04-az-104/topics/05-monitoring-sauvegarde/04-coffres.md) ; stratégie de continuité : [Continuité non structurée](../03-continuite/05-non-structure.md).

## Chiffrement et détection
- Chiffrement au repos **toujours actif** (AES 256), clés gérées par Microsoft par défaut.
- **Customer-managed keys** : Key Vault ou Managed HSM avec **soft delete + purge protection**, clé RSA / RSA-HSM **2048, 3072 ou 4096**, identité managée avec **get, wrapKey, unwrapKey** ; clé désactivée → opérations en **403 Forbidden** jusqu'à réactivation.
- **Infrastructure encryption** (double chiffrement) : choix **à la création** du compte uniquement (ou par encryption scope).
- **Encryption scopes** : clés différentes par conteneur ou par blob (multi-tenant).
- **Defender for Storage** : surveillance d'activité, détection de menaces sur données sensibles, **malware scanning** à l'upload (plafond par défaut de 10 000 GB scannés par mois et par compte, nouveau plan), réponse automatisée via Event Grid.
- Détails de configuration : [AZ-104 comptes](../../../04-az-104/topics/02-stockage/02-compte.md).

## Configurations de référence

| Profil de compte | Réglages recommandés |
|---|---|
| Documents applicatifs (GPv2, sans HNS) | Resource lock, container soft delete 14 j, blob soft delete 14 j, versioning + lifecycle sur les versions, PITR 13 j, Azure Backup vaulted pour la copie hors compte |
| Data lake ADLS Gen2 | Resource lock, container et blob soft delete, ZRS, Azure Backup vaulted ; pas de versioning ni de PITR ; WORM seulement au niveau conteneur si exigé |
| Archives réglementaires | Compte dédié sans HNS, GRS, soft delete puis **time-based retention locked** au niveau conteneur, lifecycle vers Archive, resource lock |
| Données multi-tenant sensibles | CMK par encryption scope, Defender for Storage, private endpoint, accès par Entra ID (pas de clé partagée) |

## Exemples CLI et Bicep (approfondissement)

Syntaxe utile pour un lab, hors du périmètre d'AZ-305 (l'examen ne teste pas la syntaxe).

**Activer versioning, change feed et soft delete**

```bash
az storage account blob-service-properties update -g rg-docs -n stdocsprod \
  --enable-versioning true --enable-change-feed true \
  --enable-delete-retention true --delete-retention-days 14 \
  --enable-container-delete-retention true --container-delete-retention-days 14
```

**Activer puis lancer un point-in-time restore**

```bash
az storage account blob-service-properties update -g rg-docs -n stdocsprod \
  --enable-restore-policy true --restore-days 6
az storage blob restore -g rg-docs --account-name stdocsprod \
  --time-to-restore 2026-12-20T13:55:00Z --blob-range container1/ container1/zzz
```

**Créer et verrouiller une politique WORM de 7 ans, poser un legal hold**

```bash
# Politique de 7 ans au niveau conteneur, puis verrouillage
az storage container immutability-policy create -g rg-arch --account-name starchlegal \
  -c invoices --period 2557
etag=$(az storage container immutability-policy show -g rg-arch --account-name starchlegal \
  -c invoices --query etag -o tsv)
az storage container immutability-policy lock -g rg-arch --account-name starchlegal \
  -c invoices --if-match $etag
# Legal hold pour une enquête
az storage container legal-hold set -g rg-arch --account-name starchlegal -c invoices --tags case2027
```

**Protection d'un compte de documents (Bicep)**

```bicep
// stDocs : compte de stockage GPv2 déclaré dans le même fichier
resource blobSvc 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  name: '${stDocs.name}/default'
  properties: {
    isVersioningEnabled: true
    changeFeed: { enabled: true }
    deleteRetentionPolicy: { enabled: true, days: 14 }
    containerDeleteRetentionPolicy: { enabled: true, days: 14 }
    restorePolicy: { enabled: true, days: 13 }
  }
}
```

## Tableaux de comparaison / de décision

| Exigence | Solution |
|---|---|
| Récupérer un blob supprimé par erreur | Blob soft delete |
| Récupérer une version écrasée | Versioning |
| Récupérer un conteneur supprimé | Container soft delete |
| Revenir à l'état d'hier à 13 h 55 (block blobs) | Point-in-time restore (pas sur HNS) |
| Conserver 7 ans, non supprimable même par un admin | Time-based retention **locked** au niveau conteneur |
| Conservation de durée inconnue (litige) | **Legal hold** |
| Rétentions différentes par document | **Version-level WORM** (pas sur HNS) |
| Lac ADLS Gen2 avec exigence WORM | **Container-level WORM** |
| Sauvegarde hors du compte, 10 ans | **Azure Backup vaulted** |
| Copie asynchrone vers un autre compte (sans HNS) | **Object replication** |
| Empêcher la suppression du compte | **Resource lock CanNotDelete** (+ WORM locked) |
| Révoquer l'accès aux données | **CMK** désactivée |
| Détecter un malware déposé | **Defender for Storage** |

## Pièges d'examen
- **WORM unlocked** pour la conformité SEC 17a-4(f) : non, il faut **locked**.
- **Soft delete de 365 jours** pour une rétention légale de 7 ans : insuffisant et désactivable.
- **PITR sur ADLS Gen2** : non supporté.
- **PITR + version-level immutability** : incompatibles.
- **PITR pour un conteneur supprimé** : non, container soft delete.
- **Version-level WORM sur HNS** : pas supporté, utiliser le niveau conteneur.
- **Object replication sur HNS** : non supporté.
- **Raccourcir une politique locked** : impossible (seulement prolonger, 5 fois au niveau conteneur).
- **Archive + WORM** : compatible ; le blocage vient de la redondance (Archive interdit en ZRS/GZRS), pas de l'immuabilité.
- **Resource lock = protection des données** : non, seulement de la ressource.
- **Infrastructure encryption après coup** : impossible sur un compte existant.

## Questions flash
1. Quels sont les trois prérequis du point-in-time restore ?
<details><summary>Réponse</summary>

**Blob soft delete**, **change feed**, **versioning**.
</details>

2. Plage de rétention du blob soft delete ?
<details><summary>Réponse</summary>

**1 à 365 jours** (7 jours minimum recommandés).
</details>

3. Durée maximale d'une time-based retention policy ?
<details><summary>Réponse</summary>

**146 000 jours** (400 ans) ; minimum 1 jour.
</details>

4. Combien de fois peut-on prolonger une politique locked au niveau conteneur ?
<details><summary>Réponse</summary>

**5 fois** (jamais la raccourcir ni la supprimer).
</details>

5. Quelle portée d'immuabilité est possible sur ADLS Gen2 ?
<details><summary>Réponse</summary>

**Container-level** uniquement.
</details>

6. Quelle fonction pour une conservation liée à un litige de durée inconnue ?
<details><summary>Réponse</summary>

**Legal hold** (tags), levé explicitement à la fin du litige.
</details>

7. Quels tiers le PITR restaure-t-il ?
<details><summary>Réponse</summary>

**Hot et Cool** seulement.
</details>

8. Rétention maximale d'Azure Backup vaulted pour les blobs ?
<details><summary>Réponse</summary>

Jusqu'à **10 ans** (operational backup : 360 jours).
</details>

9. Prérequis de l'object replication ?
<details><summary>Réponse</summary>

**Change feed** sur la source, **versioning** sur source et destination.
</details>

10. Combien de versions par blob Microsoft recommande-t-il de ne pas dépasser ?
<details><summary>Réponse</summary>

**1 000** (nettoyer avec le lifecycle management).
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/storage/blobs/data-protection-overview — configuration recommandée, tableau scénario → fonction, support HNS
- https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-blob-overview — 1–365 jours, versioning, HNS
- https://learn.microsoft.com/en-us/azure/storage/blobs/soft-delete-container-overview — 1–365 jours, défaut 7, nom d'origine
- https://learn.microsoft.com/en-us/azure/storage/blobs/versioning-overview — protection, < 1 000 versions, HNS non supporté
- https://learn.microsoft.com/en-us/azure/storage/blobs/point-in-time-restore-overview — prérequis, GPv2 standard, Hot/Cool, HNS, immutabilité, conteneurs supprimés, 10 plages
- https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-storage-overview — portées, politiques, 146 000 jours, 5 prolongations, conformité, tiers et redondances, HNS, suppression de compte
- https://learn.microsoft.com/en-us/azure/storage/blobs/object-replication-overview — prérequis, 1 000 règles, 2 destinations, priority replication, HNS non supporté, Archive
- https://learn.microsoft.com/en-us/azure/storage/blobs/storage-feature-support-in-storage-accounts — matrice HNS : object replication, versioning, PITR, version-level WORM non supportés
- https://learn.microsoft.com/en-us/azure/storage/blobs/immutable-container-level-worm-policies — allowProtectedAppendWrites et allowProtectedAppendWritesAll
- https://learn.microsoft.com/en-us/azure/backup/blob-backup-overview — operational vs vaulted, 360 jours, 10 ans
- https://learn.microsoft.com/en-us/azure/storage/common/customer-managed-keys-overview — CMK, prérequis du coffre, 403
- https://learn.microsoft.com/en-us/azure/storage/common/infrastructure-encryption-enable — double chiffrement à la création
- https://learn.microsoft.com/en-us/azure/defender-for-cloud/defender-for-storage-introduction — fonctions de Defender for Storage
