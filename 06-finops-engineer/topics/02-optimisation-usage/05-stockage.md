# Stockage : tiers, formats, rétention — FinOps Certified Engineer
> Fiche détaillée du sujet « Stockage » de la mind map de [02 — Optimiser l'usage](../02-optimisation-usage.md). Domaine officiel : **Optimizations** (côté usage ; capability **Usage Optimization**, activités *Waste reduction* et définition des politiques de rétention par Engineering).

## L'essentiel en 5 lignes
- Tiers Blob Azure : **Hot** (aucune durée minimale) · **Cool 30 j** · **Cold 90 j** · **Archive 180 j**, hors ligne, réhydratation **jusqu'à 15 h** (priorité standard) ; plus c'est froid, moins le Go stocké coûte et **plus lecture, transactions et récupération coûtent**.
- Supprimer, réécrire ou changer de tier avant la durée minimale = **frais de suppression anticipée au prorata** (Cool supprimé à 21 j → 9 jours facturés) ; Archive seulement en **LRS, GRS, RA-GRS**.
- **Lifecycle management** (gratuit, seules les opérations *Set Blob Tier* sont facturées) automatise tiering et suppression, mais **ne réhydrate pas** ; **smart tier** (GA) déplace seul entre hot, cool et cold (30 j puis 90 j d'inactivité), sans Archive et **uniquement en ZRS / GZRS / RA-GZRS**.
- Côté data : **formats colonnes compressés** (Parquet, Delta) = moins de Go stockés **et** moins de données scannées ; `VACUUM` purge les anciens fichiers (rétention **7 jours** par défaut) : la time travel a un coût.
- « La donnée la moins chère est celle qu'on ne garde pas » : la **rétention** est fixée par politique (Engineering définit *retention, expiry, tiering and reclamation policies*), et la **redondance** ne se paie que si le RPO l'exige.

## Tiers et lifecycle
### Les tiers Blob Azure
| Tier | Durée minimale (GPv2) | En ligne ? | Latence | Disponibilité (SLA) | Redondance |
|---|---|---|---|---|---|
| **Hot** | — | Oui | Millisecondes | 99,9 % | Toutes |
| **Cool** | **30 jours** | Oui | Millisecondes | 99 % | Toutes |
| **Cold** | **90 jours** | Oui | Millisecondes | 99 % | Toutes |
| **Archive** | **180 jours** | **Non** | **Heures** | 99 % | **LRS, GRS, RA-GRS** seulement |
| **Smart tier** | Aucune (pas de frais anticipés) | Oui | Celle du tier sous-jacent | Celle du tier sous-jacent | **ZRS, GZRS, RA-GZRS** seulement |

- Tier par défaut d'un compte GPv2 : **Hot** (réglable en Hot, Cool, Cold ou **Smart** ; jamais Archive).
- Le tiering ne concerne que les **block blobs** (pas append ni page blobs) ; un compte **premium block blob** ne se tiere pas.
- **Turbo tier** (préversion) : tier sur SSD pour les charges à faible latence (IA, analytique interactive), dans un compte general-purpose.
- Bases AZ-104 (création, réhydratation, JSON) : fiche [Données : Azure Files et Blob Storage](../../../04-az-104/topics/02-stockage/03-donnees.md).

### Ce qui fait la facture
| Composant | Évolution vers le froid |
|---|---|
| Capacité (€/Go-mois) | **Baisse** |
| Lecture (€/Go récupéré) | **Hausse** (facturée en Cool, Cold, Archive) |
| Transactions (par 10 000) | **Hausse** |
| Changement vers plus froid | Facturé comme une **écriture** dans le tier de destination |
| Changement vers plus chaud | Facturé comme une **lecture** (opération + récupération) du tier source, + frais anticipés éventuels |

### Frais de suppression anticipée
Règle : si le blob est supprimé, **réécrit** (Put Blob, Put Block List, Copy Blob) ou déplacé avant la durée minimale, on paie les jours restants **au prix de stockage du tier**.
- Cool supprimé après **21 jours** → 30 − 21 = **9 jours** facturés.
- Archive déplacé vers Hot après **45 jours** → 180 − 45 = **135 jours** facturés.
- Archive supprimé après 120 jours → l'objet est facturé comme s'il était resté **180 jours**.
- Pour **lire** une archive sans frais anticipés : **copier** (Copy Blob) vers un nouveau blob en ligne ; la source reste en Archive, mais on paie deux copies.
- Un blob en **soft delete** n'est considéré supprimé qu'à l'expiration de la rétention de soft delete.

### Archive : réhydratation
| Priorité | Délai (objets < 10 Go) | Coût |
|---|---|---|
| **Standard** (défaut) | **Jusqu'à 15 h** | Standard |
| **High** | Peut finir en **moins d'1 h** | Plus cher ; non facturé au tarif high si > 5 h pour un objet < 10 Go |

- Limite : **10 Gio par heure et par compte** en priorité high ; les volumes en masse prennent **beaucoup plus** que 15 h.
- Deux méthodes : **Set Blob Tier** (le blob change de tier, attention à une lifecycle policy qui le ré-archive) ou **Copy Blob** (nouveau blob, pas de frais anticipés).
- Parade au ré-archivage : condition `daysAfterLastTierChangeGreaterThan` sur l'action `tierToArchive`.
- Changer la redondance d'un compte qui contient de l'Archive exige de **tout réhydrater** d'abord.

### Smart tier (GA)
- Nouvel objet en **hot** ; **30 jours** sans accès → **cool** ; **60 jours de plus** (90 au total) → **cold** ; tout accès (Get Blob, Put Blob) le **remet en hot** et relance le cycle. Lire les propriétés, métadonnées ou tags n'est **pas** un accès.
- Facturation : capacité au prix du tier sous-jacent ; **frais de monitoring par objet > 128 Kio** ; **aucun** frais de transition interne, de suppression anticipée ni de récupération ; accès facturés au tarif hot.
- Limites : compte **Standard GPv2**, redondance **zonale** (ZRS, GZRS, RA-GZRS), block blobs ; **pas d'Archive** ; objets < 128 Kio restent en hot ; activation via le **tier par défaut du compte** (`--access-tier Smart`) ; un blob avec un tier explicite n'y entre pas, et un blob sorti du smart tier n'y revient pas.
- Les lifecycle policies n'agissent pas sur le tiering des objets en smart tier, mais **les suppressions s'appliquent**.

### Lifecycle management
| Élément | Détail |
|---|---|
| Coût | Policy **gratuite** ; opérations **Set Blob Tier** facturées ; suppressions **gratuites** |
| Délai | Jusqu'à **24 h** après création ou modification pour la première exécution ; exécution périodique |
| Conditions | Création, dernière modification, **dernier accès** (si le suivi d'accès est activé : chaque mise à jour facturée au plus une fois par 24 h par objet), dernier changement de tier |
| Actions | `tierToCool`, `tierToCold`, `tierToArchive`, `delete`, `enableAutoTierToHotFromCool` (avec `daysAfterLastAccessTimeGreaterThan`, au plus une remontée en hot par 30 jours) ; sur blob de base, **versions** et **snapshots** ; plusieurs actions sur un même blob → la **moins chère** s'applique (delete < archive < cool) |
| Règles et filtres | Jusqu'à **100 règles** par policy ; `blobTypes`, `prefixMatch` (commence par le **nom du conteneur**, sans wildcard), `blobIndexMatch` ; jusqu'à **10 préfixes** et **10 conditions de tag** par règle ; pas de filtre d'exclusion |
| Versions | La version courante n'est **pas supprimée** tant que ses versions précédentes et snapshots existent : inclure `version` et `snapshot` dans la règle de suppression |
| Limites | Ne **réhydrate pas** ; pas d'action delete dans un conteneur **immuable** ; avec soft delete, la suppression place l'objet en soft delete ; n'agit pas sur `$logs` et `$web` |
| Échelle | Plusieurs comptes : **Azure Storage Actions** |

```json
{
  "rules": [
    {
      "enabled": true,
      "name": "logs-tiering",
      "type": "Lifecycle",
      "definition": {
        "filters": { "blobTypes": ["blockBlob"], "prefixMatch": ["logs/"] },
        "actions": {
          "baseBlob": {
            "tierToCool":    { "daysAfterModificationGreaterThan": 30 },
            "tierToCold":    { "daysAfterModificationGreaterThan": 90 },
            "tierToArchive": { "daysAfterModificationGreaterThan": 180,
                               "daysAfterLastTierChangeGreaterThan": 7 },
            "delete":        { "daysAfterModificationGreaterThan": 2555 }
          },
          "snapshot": { "delete": { "daysAfterCreationGreaterThan": 90 } },
          "version":  { "delete": { "daysAfterCreationGreaterThan": 90 } }
        }
      }
    }
  ]
}
```
```bash
az storage account management-policy create -g rg-data --account-name stlogs01 --policy @policy.json
# Conditions basées sur le dernier accès : activer le suivi d'abord
az storage account blob-service-properties update -g rg-data --account-name stlogs01 \
  --enable-last-access-tracking true
```
- 2 555 jours ≈ **7 ans** de rétention légale ; les seuils 30 → 90 → 180 respectent les durées minimales, donc **aucun frais anticipé**.

### Exemple chiffré : point mort Hot vs Cool
10 To en Hot à **0,018 €/Go-mois** ; Cool à **0,010 €/Go-mois** avec lecture à **0,01 €/Go** (prix fictifs, transactions ignorées).
1. Gain de stockage : (0,018 − 0,010) × 10 000 = **80 €/mois**.
2. Coût de lecture en Cool : 0,01 € × Go lus par mois.
3. Point mort : 80 ÷ 0,01 = **8 000 Go** lus par mois, soit 80 % du volume.
4. Lecture : si moins de 80 % des données sont relues chaque mois **et** qu'elles restent au moins 30 jours, Cool gagne ; si on relit tout chaque jour, Hot gagne largement.

### Exemple chiffré : logs froids
100 To de logs en Hot à 0,020 €/Go ; 80 % lus moins d'une fois par an → Cold à 0,004 €/Go (prix fictifs).
1. Volume déplacé : 80 % × 100 000 Go = **80 000 Go**.
2. Économie : 80 000 × (0,020 − 0,004) = **1 280 €/mois** (15 360 €/an).
3. À vérifier avant : coût des lectures résiduelles, durée minimale de 90 jours, et rétention légale (supprimer ce qui n'a plus de valeur rapporte encore plus).

### Équivalents AWS et Google Cloud
| AWS S3 | Durée minimale | Taille min. facturée | Accès |
|---|---|---|---|
| S3 Standard | — | — | ms |
| S3 Standard-IA / One Zone-IA | **30 j** | 128 Ko | ms, récupération facturée |
| S3 Intelligent-Tiering | — | — (objets < 128 Ko non surveillés) | ms ; frais de monitoring par objet ; **pas de frais de récupération** |
| S3 Glacier Instant Retrieval | **90 j** | 128 Ko | ms |
| S3 Glacier Flexible Retrieval | **90 j** | 40 Ko de métadonnées par objet | Minutes à heures (restauration) |
| S3 Glacier Deep Archive | **180 j** | 40 Ko de métadonnées par objet | Heures (restauration) |

- Intelligent-Tiering : **30 jours** sans accès → Infrequent Access ; **90 jours** → Archive Instant Access ; tiers optionnels **Archive Access** (≥ 90 j) et **Deep Archive Access** (≥ 180 j), asynchrones.
- Google Cloud Storage : Standard (—), **Nearline 30 j**, **Coldline 90 j**, **Archive 365 j** ; toutes les classes sont **en ligne** (Archive accessible en millisecondes, avec frais de récupération) ; **Autoclass** gère les transitions automatiquement.

## Parquet et Delta
### Pourquoi les formats colonnes
- **Colonnes + compression** : on stocke moins de Go et chaque requête ne lit que les colonnes utiles ; les statistiques par fichier permettent de **sauter** des fichiers (*data skipping*).
- Double effet coût : **stockage** plus petit **et compute** plus court (moins de données scannées), ce qui compte sur les moteurs facturés au volume scanné ou au temps de calcul.

Exemple (ratio de compression **fictif**, à mesurer sur ses propres données) : 10 To de CSV ; en Parquet, ratio observé 5:1 → **2 To**.
1. Stockage à 0,020 €/Go : 10 000 × 0,020 = 200 €/mois → 2 000 × 0,020 = **40 €/mois**.
2. Une requête qui lit 3 colonnes sur 50 ne scanne qu'une fraction des 2 To au lieu de relire 10 To de lignes complètes.
3. Si le moteur est facturé 5 € par To scanné (prix fictif) : 50 €/requête en CSV contre quelques euros en Parquet ; × 300 requêtes/mois, c'est l'effet le plus fort.

### Delta Lake : entretenir la table
| Commande / fonction | Effet coût |
|---|---|
| `OPTIMIZE` / **liquid clustering** | Moins de petits fichiers, meilleur data skipping → moins de compute par requête |
| `VACUUM` | Supprime les fichiers non référencés **au-delà de la rétention** (`delta.deletedFileRetentionDuration`, **7 jours** par défaut) → moins de stockage |
| Time travel | Chaque version conservée **garde ses fichiers** : la rétention a un coût |
| **Predictive optimization** | Databricks lance `OPTIMIZE`, `VACUUM`, `ANALYZE` quand c'est utile (tables managées Unity Catalog) ; désactiver alors les jobs manuels pour ne pas payer deux fois |

- `VACUUM LITE` s'appuie sur le journal de transactions ; `VACUUM FULL` supprime aussi tous les fichiers non référencés du répertoire.
- Après `VACUUM`, on **ne peut plus** revenir à une version plus ancienne que la rétention.
- Détails : fiches DE Pro [Plateforme](../../../02-databricks-de-professional/topics/05-cost-performance/01-plateforme.md) et [Layout](../../../02-databricks-de-professional/topics/05-cost-performance/02-layout.md).

Exemple (prix fictifs) : table de 2 To, des `MERGE` réécrivent **100 Go** de fichiers par jour.
| Rétention des anciens fichiers | Volume obsolète conservé | Coût à 0,02 €/Go |
|---|---|---|
| 7 jours | ≈ 700 Go | **14 €/mois** |
| 30 jours | ≈ 3 000 Go | **60 €/mois** |
| Jamais de `VACUUM` | Croît sans fin (≈ 3 To de plus par mois) | +60 €/mois chaque mois |

## Rétention et suppression
### Fixer la rétention par politique
- Responsabilité Engineering (page Usage Optimization) : *« Define retention, expiry, tiering, and reclamation policies. »*
- Une rétention se décide avec le métier et la conformité (durée légale, besoin d'audit, RPO), puis s'**implémente** (lifecycle, rétention de sauvegarde, rétention des logs) et se **vérifie**.

| Donnée | Ce qui gonfle | Levier |
|---|---|---|
| Blobs | **Versions** et **snapshots** facturés, soft delete | Actions lifecycle sur `version` et `snapshot` ; durée de soft delete raisonnable |
| Snapshots de disques | Snapshots manuels sans expiration | Rétention + nettoyage ([04 — Gaspillage](04-gaspillage.md)) |
| Sauvegardes | Rétention longue par défaut, copies multiples | Politique de sauvegarde alignée sur le RPO et la loi |
| Logs | Volume ingéré, rétention, classe de stockage | Filtrer à la source, plans de table moins chers pour les logs peu requêtés, archive puis suppression (voir [06 — Architecture](06-architecture.md)) |
| Bases de données | Tables d'historique, index inutiles | Purge, archivage des données froides, compression |
| Tables Delta | Versions anciennes | `VACUUM` / predictive optimization |

### Redondance : payer le RPO, pas plus
| Redondance | Copies | Coût relatif | Particularités coût |
|---|---|---|---|
| **LRS** | 3 dans un datacenter | Le plus bas | Archive OK ; smart tier impossible |
| **ZRS** | 3 zones | Plus haut | Smart tier OK ; Archive impossible |
| **GRS / RA-GRS** | LRS + région secondaire | Plus haut + **transfert de géo-réplication par Go** | Archive OK |
| **GZRS / RA-GZRS** | ZRS + région secondaire | Le plus haut | Smart tier OK ; Archive impossible |

- On ne paie la géo-redondance que si le **RPO/RTO** l'exige ; une copie de logs reproductibles n'a pas besoin de GRS.
- Conséquence d'examen : **smart tier et Archive ne cohabitent pas dans un même compte**, car leurs redondances sont incompatibles.

### Disques : le bon type et la bonne taille
- Un disque se paie à sa **taille provisionnée** (palier supérieur) : surdimensionner « pour les IOPS » coûte cher en Premium SSD, où les performances sont liées à la taille.
- **Premium SSD v2** : capacité, IOPS et débit réglables séparément ; socle **3 000 IOPS** et **125 Mo/s** gratuits ; souvent le meilleur prix-performance pour les usages généraux.
- **Standard HDD** pour les données froides et peu sollicitées ; son usage comme **disque OS** est retiré le **8 septembre 2028**.
- Réservations de disques : **1 an**, Premium SSD de **P30 à P80** seulement.

## Tableaux de comparaison / de décision
### Quel tier pour quel profil
| Profil d'accès | Choix |
|---|---|
| Lu tous les jours | **Hot** |
| Lu quelques fois par mois, conservé > 30 j | **Cool** |
| Lu quelques fois par an, lecture immédiate exigée | **Cold** |
| Lu exceptionnellement, délai de plusieurs heures accepté, conservé > 180 j | **Archive** (compte LRS / GRS / RA-GRS) |
| Profil inconnu ou variable, compte zonal | **Smart tier** (ou S3 Intelligent-Tiering, GCS Autoclass) |
| Sans valeur après N jours | **Delete** via lifecycle |

### Tiering manuel, lifecycle ou smart tier ?
| Besoin | Outil |
|---|---|
| Règles connues (âge, préfixe, tag), Archive nécessaire | **Lifecycle policy** |
| Accès imprévisible, pas d'Archive, redondance zonale | **Smart tier** |
| Remonter automatiquement en hot à la lecture | Smart tier, ou lifecycle avec `enableAutoTierToHotFromCool` (suivi du dernier accès) |
| Plusieurs comptes à traiter | **Azure Storage Actions** |
| Lire une archive ponctuellement | **Copy Blob** avec réhydratation (pas de frais anticipés) |

## Pièges d'examen
- L'Archive n'est **pas lisible en ligne** : réhydratation jusqu'à 15 h et payante.
- Archive impossible sur **ZRS / GZRS / RA-GZRS** ; smart tier impossible sur **LRS / GRS**.
- Déplacer ou supprimer avant **30 / 90 / 180 jours** → frais de suppression anticipée ; une **réécriture** compte aussi.
- Croire qu'une lifecycle policy peut **réhydrater** : non.
- Oublier que la policy met jusqu'à **24 h** à s'appliquer.
- Après réhydratation par *Set Blob Tier*, une policy `tierToArchive` sans `daysAfterLastTierChangeGreaterThan` peut **ré-archiver** le blob.
- Choisir Cool pour des données relues massivement chaque mois : les frais de lecture effacent le gain.
- Garder la time travel Delta sans `VACUUM` : le stockage croît sans fin.
- Payer la géo-redondance pour des données reproductibles.
- Garder des données « au cas où » : sans rétention définie, le stockage ne fait que croître.

## Questions flash
1. Durées minimales des tiers Cool, Cold et Archive ?
<details><summary>Réponse</summary>

**30**, **90** et **180 jours** (comptes GPv2).
</details>

2. Un blob Cool est supprimé après 21 jours : que paie-t-on en plus ?
<details><summary>Réponse</summary>

**9 jours** de stockage Cool (30 − 21), frais de suppression anticipée au prorata.
</details>

3. Délai de réhydratation d'une archive en priorité standard et en priorité high ?
<details><summary>Réponse</summary>

Standard : **jusqu'à 15 h** ; high : peut finir en **moins d'1 h** pour un objet < 10 Go (limite de 10 Gio/h par compte).
</details>

4. Quelles redondances supportent l'Archive, et lesquelles le smart tier ?
<details><summary>Réponse</summary>

Archive : **LRS, GRS, RA-GRS** ; smart tier : **ZRS, GZRS, RA-GZRS**.
</details>

5. Comment fonctionne le smart tier ?
<details><summary>Réponse</summary>

Hot à l'arrivée, **cool après 30 jours** sans accès, **cold après 90 jours** ; retour en hot à l'accès ; pas de frais anticipés ni de récupération, mais un frais de monitoring par objet > 128 Kio ; pas d'Archive.
</details>

6. Que coûte une lifecycle policy ?
<details><summary>Réponse</summary>

La policy est **gratuite** ; on paie les opérations **Set Blob Tier** ; les suppressions sont gratuites.
</details>

7. Comment lire une archive sans payer de frais de suppression anticipée ?
<details><summary>Réponse</summary>

**Copy Blob** vers un nouveau blob en ligne : la source reste en Archive (on paie deux copies).
</details>

8. Rétention par défaut des fichiers supprimés par `VACUUM` dans Delta ?
<details><summary>Réponse</summary>

**7 jours** (`delta.deletedFileRetentionDuration`) ; au-delà, plus de time travel vers ces versions.
</details>

9. Durées minimales des classes Nearline, Coldline et Archive de Google Cloud ?
<details><summary>Réponse</summary>

**30**, **90** et **365 jours** ; toutes en ligne.
</details>

10. 10 To en Hot à 0,018 €/Go, Cool à 0,010 €/Go et lecture Cool à 0,01 €/Go : point mort ?
<details><summary>Réponse</summary>

Gain de 80 €/mois ÷ 0,01 €/Go = **8 000 Go** lus par mois (80 % du volume) ; en dessous, Cool est moins cher.
</details>

## Sources
- https://www.finops.org/framework/capabilities/usage-optimization/ — stockage dans *Waste reduction*, Engineering « Define retention, expiry, tiering, and reclamation policies »
- https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-overview — tiers, durées minimales, frais anticipés (exemples 9 et 135 jours), SLA, redondances de l'Archive, tier par défaut, facturation des changements de tier, Turbo tier
- https://learn.microsoft.com/en-us/azure/storage/blobs/access-tiers-smart — smart tier GA, cycle 30 / 90 jours, ZRS / GZRS / RA-GZRS, 128 Kio, facturation
- https://learn.microsoft.com/en-us/azure/storage/blobs/archive-rehydrate-overview — priorités standard / high, 10 Gio/h par compte, Copy Blob vs Set Blob Tier, `daysAfterLastTierChangeGreaterThan`
- https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-overview — conditions, délai de 24 h, facturation, limites (pas de réhydratation, 10 préfixes, immuabilité, soft delete)
- https://learn.microsoft.com/en-us/azure/storage/blobs/lifecycle-management-policy-structure — 100 règles, actions et conditions, action la moins chère, `enableAutoTierToHotFromCool`, suppression des versions
- https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html — classes S3, durées minimales, tailles minimales, Intelligent-Tiering
- https://docs.cloud.google.com/storage/docs/storage-classes — Nearline 30 j, Coldline 90 j, Archive 365 j, Autoclass
- https://docs.databricks.com/aws/en/sql/language-manual/delta-vacuum — rétention 7 jours, time travel, LITE / FULL, predictive optimization
- https://learn.microsoft.com/en-us/azure/virtual-machines/disks-types — facturation des disques, Premium SSD v2, retrait des disques OS Standard HDD (08/09/2028), réservations de disques

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0).
