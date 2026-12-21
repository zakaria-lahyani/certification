# Écritures : deletion vectors et row-level concurrency — Databricks DE Professional
> Fiche détaillée du sujet « Ecritures » de la mind map de [05 — Cost & Performance Optimization](../05-cost-performance.md). Section(s) du guide officiel : **Section 5 — Cost & Performance Optimization** (objectif 2 : choisir la technique Delta — deletion vectors, Liquid Clustering, `CLUSTER BY AUTO` — selon le profil d'accès ; question d'exemple n° 6 du guide : petits `MERGE` fréquents → deletion vectors).

## L'essentiel en 5 lignes
- **Deletion vectors (DV)** : un `DELETE`/`UPDATE`/`MERGE` **marque** les lignes modifiées dans un petit fichier de DV au lieu de réécrire tout le Parquet ; la lecture applique les DV (*merge-on-read*) → moins de **write amplification** pour les petits `MERGE`.
- Activation : `delta.enableDeletionVectors = true` (réglage workspace possible pour les nouvelles tables) ; **Photon non obligatoire** : sans Photon, `DELETE` 12.2 LTS, `UPDATE` 14.1, `MERGE` **14.3 LTS** ; lecture 12.2 LTS+.
- Un `DELETE` avec DV est un **soft delete** : effacement physique = `REORG TABLE ... APPLY (PURGE)` **puis** `VACUUM` après la rétention (7 jours par défaut).
- **Row-level concurrency** : automatique si **DBR 14.3 LTS+**, table **non partitionnée**, **DV activés** → deux `MERGE`/`UPDATE`/`DELETE` concurrents ne se bloquent que s'ils touchent la **même ligne**.
- Sur une table **partitionnée**, `MERGE` peut réécrire les fichiers au lieu d'écrire des DV, et la row-level concurrency n'existe pas → convertir en **liquid**.

## Deletion vectors

### Le mécanisme
| | Sans DV (copy-on-write) | Avec DV |
|---|---|---|
| Modifier 1 ligne d'un fichier de 256 Mo | Réécrire tout le fichier (lignes inchangées **recopiées**) | Écrire un DV qui marque la ligne + la nouvelle version de la ligne dans un nouveau fichier |
| Coût d'écriture | Élevé, proportionnel aux fichiers touchés | Faible |
| Coût de lecture | Nul en plus | Appliquer les DV jusqu'à la prochaine réécriture |
| Données « supprimées » | Disparues de la version courante (restent dans les anciens fichiers jusqu'au `VACUUM`) | Encore **dans le fichier actif**, masquées par le DV |

- Les DV sont réconciliés plus tard par une réécriture : `OPTIMIZE`, `REORG ... APPLY (PURGE)`, ou une écriture avec auto compaction qui réécrit le fichier. La compaction **ne garantit pas** que tous les DV soient appliqués (fichiers non candidats).
- Photon utilise les DV pour le **predictive I/O** des mises à jour.

### Activer
```sql
CREATE TABLE main.silver.customers (customer_id BIGINT, email STRING, amount DOUBLE)
TBLPROPERTIES ('delta.enableDeletionVectors' = true);

ALTER TABLE main.silver.legacy SET TBLPROPERTIES ('delta.enableDeletionVectors' = true);
-- Iceberg : 'iceberg.enableDeletionVectors' = true ; les tables Iceberg v3 ont les DV par défaut
```
- **Réglage de workspace** : active les DV sur les nouvelles tables créées depuis un SQL warehouse ou DBR **14.3 LTS+** ; la valeur par défaut **varie selon la région**.
- MV et streaming tables : pas d'`ALTER` pour activer ou retirer les DV ; passer par la définition (`CREATE`).
- Activer les DV **upgrade le protocole** : un client sans support DV ne lit plus la table. Désactiver la propriété ne downgrade **pas** : `ALTER TABLE ... DROP FEATURE deletionVectors` (DBR **16.4 LTS+** ; mode legacy dès 14.3 LTS).

### Versions par opération
| Client | `DELETE` | `UPDATE` | `MERGE` |
|---|---|---|---|
| DBR **avec Photon** | 12.2 LTS+ | 12.2 LTS+ | 12.2 LTS+ |
| DBR **sans Photon** | 12.2 LTS+ | 14.1+ | **14.3 LTS+** |
| Delta OSS | 2.4.0+ | 3.0.0+ | non indiqué |

- Toutes les optimisations d'écriture : **DBR 14.3 LTS+**. Lecture : DBR 12.2 LTS+ (Delta OSS 2.3.0+).
- OpenSharing : écriture non supportée ; lecture batch DBR 14.1+ ; CDF et streaming DBR 14.2+.

### Petits MERGE
```sql
MERGE INTO main.silver.customers t
USING updates s ON t.customer_id = s.customer_id
WHEN MATCHED AND s.op = 'D' THEN DELETE
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

DESCRIBE HISTORY main.silver.customers LIMIT 1;
-- operationMetrics : numTargetDeletionVectorsAdded, numTargetFilesRemoved, numTargetRowsCopied
```
| Métrique (`operationMetrics` d'un `MERGE`) | Lecture |
|---|---|
| `numTargetRowsUpdated` / `Deleted` / `Inserted` | Ce que la requête a vraiment changé |
| `numTargetDeletionVectorsAdded` | Fichiers marqués par un DV au lieu d'être réécrits |
| `numTargetFilesRemoved` / `numTargetFilesAdded` | Fichiers réécrits : élevé = write amplification |
| `numTargetRowsCopied` | Lignes **inchangées** recopiées : le coût caché du copy-on-write |

- Signe que les DV fonctionnent : `numTargetDeletionVectorsAdded` > 0 et `numTargetRowsCopied` ≈ 0. Sans DV : `numTargetRowsCopied` élevé (lignes inchangées recopiées).
- Quand `MERGE` écrit toujours des DV : tables **non partitionnées** (liquid compris), `MERGE` qui ne fait que supprimer, `MERGE` avec `WHEN NOT MATCHED BY SOURCE`. `DELETE` et `UPDATE` écrivent toujours des DV.
- Sur une table **partitionnée**, la décision « DV ou réécriture » se prend **par partition**, avec des seuils internes dérivés de `delta.targetFileSize` (susceptibles de changer). Si les réécritures sont excessives : **convertir en liquid**.
- Les DV accélèrent les **écritures**, pas le data skipping : ils ne remplacent ni un layout ni le CDF.

### REORG PURGE puis VACUUM
```sql
DELETE FROM main.silver.customers WHERE customer_id = 42;       -- soft delete (DV)
REORG TABLE main.silver.customers APPLY (PURGE);                -- réécrit les fichiers portant des DV
-- ... attendre la rétention (delta.deletedFileRetentionDuration, 7 jours par défaut)
VACUUM main.silver.customers;                                   -- supprime les anciens fichiers
```
| Étape | Ce qu'elle fait | Ce qu'elle ne fait pas |
|---|---|---|
| `DELETE` | Marque la ligne (DV) | N'efface rien physiquement |
| `REORG ... APPLY (PURGE)` | Réécrit les fichiers avec DV (et les colonnes supprimées par `DROP COLUMN`) ; **idempotent** | Ne supprime pas les anciens fichiers, encore référencés par l'historique |
| `VACUUM` (après rétention) | Supprime les fichiers non référencés plus vieux que la rétention | Ne touche pas un fichier encore actif |

- Syntaxe : `REORG [TABLE] t [WHERE <prédicat de partition>] APPLY (PURGE)` ; `TABLE` optionnel en DBR 15.4+ ; commande dispo depuis DBR 11.3 LTS ; le `WHERE` n'accepte que des colonnes de partition.
- `spark.databricks.delta.reorg.purgeMode` : `all` par défaut, `rows` pour accélérer la purge des grosses tables.
- La page de référence `VACUUM` actuelle affiche `VACUUM t [FULL | LITE] [DRY RUN]` sans clause `RETAIN n HOURS` : la durée vient de la propriété `delta.deletedFileRetentionDuration`. Raccourcir sous 7 jours exige de désactiver le contrôle `spark.databricks.delta.retentionDurationCheck.enabled`, déconseillé (casse le time travel et les lecteurs longs).
- Avec PO : `VACUUM` automatique, mais le `REORG ... APPLY (PURGE)` reste à lancer pour un effacement garanti.

### Coût en lecture et entretien des DV
- Chaque fichier portant un DV oblige le lecteur à charger le DV et à filtrer les lignes marquées : beaucoup de DV non réconciliés = lectures plus lentes.
- Qui réconcilie : `OPTIMIZE` (manuel ou **PO** sur table managée), auto compaction lors d'une écriture, `REORG ... APPLY (PURGE)` (ciblé et garanti).
- Sur une table managée avec PO, rien à planifier en routine : la compaction de PO réécrit les fichiers les plus fragmentés. `REORG` reste l'outil d'un effacement **garanti**.
- Les DV n'empêchent pas le time travel : les versions antérieures restent lisibles jusqu'au `VACUUM`.
- Cas où les DV n'aident pas : réécriture complète (`INSERT OVERWRITE`, `CREATE OR REPLACE`), appends purs.
- `GENERATE symlink_format_manifest` impossible tant que des DV existent : `REORG ... APPLY (PURGE)` d'abord, sans écritures concurrentes.
- Lecture Iceberg (UniForm / Iceberg reads) : DV supportés seulement en Iceberg **v3**.

Stratégie RGPD complète (rétention, CDF, logs, tables dérivées) : [../06-security-compliance/06-purge-rgpd.md](../06-security-compliance/06-purge-rgpd.md).

## Row-level concurrency

### Conditions (toutes requises, activation automatique)
| Condition | Valeur |
|---|---|
| Runtime | **DBR 14.3 LTS+** (la page DV mentionne 14.2+ ; en 14.2 le `MERGE` doit avoir un prédicat explicite sur la cible) |
| Partitionnement | Table **non partitionnée** |
| DV | **Activés** |
| Row tracking (`delta.enableRowTracking`) | Optionnel : résout **en plus** les conflits entre écritures et `OPTIMIZE` (liquid ou `ZORDER BY`) |

### Matrice des conflits (isolation `WriteSerializable`, par défaut)
| Paire d'opérations | Sans row-level concurrency | **Avec** |
|---|---|---|
| `INSERT` + `INSERT` | Pas de conflit | Pas de conflit |
| `INSERT` + `UPDATE`/`DELETE`/`MERGE` | Pas de conflit | Pas de conflit |
| `UPDATE`/`DELETE`/`MERGE` entre eux | **Peut** entrer en conflit (même fichier) | Conflit **seulement sur la même ligne** |
| `UPDATE`/`DELETE`/`MERGE` + `OPTIMIZE` | Pas de conflit avec DV sauf `ZORDER BY` | Conflit seulement avec `ZORDER BY` |
| `OPTIMIZE` + `OPTIMIZE` | Pas de conflit avec DV sauf `ZORDER BY` | Conflit seulement avec `ZORDER BY` |

- `Serializable` (plus strict) : un `INSERT` concurrent peut faire échouer un `UPDATE`/`DELETE`/`MERGE` (seulement sur la même ligne avec row-level concurrency).
- Conflits qui **restent** : même ligne ; changements de **métadonnées** (`ALTER TABLE`, écriture qui fait évoluer le schéma) qui peuvent faire échouer **toutes** les écritures concurrentes, `INSERT` compris ; colonnes identité (sauf *concurrent identity columns*, Beta) ; `REORG` qui upgrade le protocole.
- Retombe sur le comportement classique avec des conditions complexes : structs/arrays/maps, expressions non déterministes, sous-requêtes.

### Exceptions de conflit
| Exception | Cause typique |
|---|---|
| `ConcurrentAppendException` | Une opération a ajouté des fichiers que ta transaction lit (même partition, ou n'importe où sans partition) |
| `ConcurrentDeleteReadException` | Un fichier lu a été supprimé/réécrit par un `DELETE`/`UPDATE`/`MERGE` concurrent |
| `ConcurrentDeleteDeleteException` | Deux opérations ont supprimé le même fichier (deux compactions) |
| `MetadataChangedException` | `ALTER TABLE` ou évolution de schéma concurrente |
| `ConcurrentTransactionException` | Deux streams avec le **même checkpoint** |
| `ProtocolChangedException` | Upgrade de protocole ou création concurrente de la même table |

- Ancienne réponse « partitionner pour isoler les écritures » : encore valable sans row-level concurrency (fichiers disjoints), mais **pas** sur une colonne à forte cardinalité. Réponse moderne : table non partitionnée + DV (+ row tracking) + liquid.
- Insight du query profile `CONCURRENT_WRITE` : conflits résolus automatiquement ou en échec → DV, table non partitionnée, revoir le planning des écritures.

### Activer et vérifier
```sql
ALTER TABLE main.silver.orders SET TBLPROPERTIES (
  'delta.enableDeletionVectors' = true,
  'delta.enableRowTracking'     = true);
ALTER TABLE main.silver.orders CLUSTER BY (customer_id);   -- non partitionnée + liquid
SHOW TBLPROPERTIES main.silver.orders;                      -- delta.enableDeletionVectors, delta.enableRowTracking
DESCRIBE DETAIL main.silver.orders;                         -- partitionColumns = [] ; minReaderVersion / minWriterVersion
```
- Ordre conseillé par la doc liquid : poser d'abord les propriétés (DV, row tracking, checkpoint policy), **puis** `ALTER TABLE ... CLUSTER BY`.
- Désactiver DV ou row tracking réduit la row-level concurrency : conflits plus probables entre écritures et clustering.
- Row tracking : écritures en DBR 14.0+. DV : lecture et écriture en DBR 12.2 LTS+.
- PO profite aussi de ces réglages : moins de `FAILED: TRANSACTION_CONFLICT_ERROR` (voir [01 — Plateforme](01-plateforme.md)).

### Scénario de production
Une table `orders` de 2 To, partitionnée par `region` (8 valeurs), reçoit 300 `MERGE` par heure depuis 4 jobs parallèles :
1. Symptômes : `DESCRIBE HISTORY` montre `numTargetFilesRemoved` élevé et `numTargetDeletionVectorsAdded` = 0 ; les jobs échouent avec `ConcurrentAppendException` ou `ConcurrentDeleteReadException`.
2. Diagnostic : table partitionnée → `MERGE` réécrit les fichiers au lieu d'écrire des DV, et pas de row-level concurrency ; 2 To < 100 To, le partitionnement n'est de toute façon pas recommandé.
3. Remède : `REPLACE PARTITIONED BY WITH CLUSTER BY (region, customer_id)` (DBR 18.1+) ou recréation en liquid, DV + row tracking, DBR 14.3 LTS+ pour les écrivains, table managée + PO pour l'`OPTIMIZE`.
4. Résultat attendu : `MERGE` en DV, conflits limités aux mêmes lignes, `OPTIMIZE` de PO sans conflit avec les écritures.

## Tableaux de comparaison / de décision
| Besoin | Technique | Pourquoi |
|---|---|---|
| Centaines de petits `MERGE` par heure sur une grosse table | **DV** | Pas de réécriture complète des fichiers |
| `MERGE` concurrents qui échouent avec `ConcurrentAppendException` | Table **non partitionnée** + DV (+ row tracking), liquid | Row-level concurrency |
| `MERGE` sur table partitionnée qui réécrit beaucoup malgré les DV | Convertir en liquid | `MERGE` partitionné peut ignorer les DV |
| Effacement RGPD garanti | `DELETE` → `REORG ... APPLY (PURGE)` → `VACUUM` après rétention | DV = soft delete |
| Table lue par un client qui ne supporte pas les DV | Ne pas activer, ou `DROP FEATURE` (16.4 LTS+) | Upgrade de protocole |
| Exposer les changements à l'aval | **CDF**, pas les DV | Voir [04 — Incrémental](04-incremental.md) |
| `OPTIMIZE` qui entre en conflit avec les écritures | DV + row tracking, pas de `ZORDER` | Seul `ZORDER BY` reste en conflit |

| | Deletion vectors | Change Data Feed | Liquid Clustering |
|---|---|---|---|
| Optimise | L'écriture (`MERGE`/`UPDATE`/`DELETE`) | La lecture **incrémentale** aval | La lecture filtrée (skipping) |
| Propriété | `delta.enableDeletionVectors` | `delta.enableChangeDataFeed` | `CLUSTER BY` |
| Effet de bord | Lecture applique les DV ; upgrade protocole | Fichiers de changements en plus | Protocole writer 7 / reader 3 |

## Pièges d'examen
- Croire qu'un `DELETE` avec DV efface physiquement la donnée.
- `VACUUM ... RETAIN 0 HOURS` après chaque `MERGE` : casse le time travel et les lecteurs, ne réduit pas la write amplification (réponse fausse de la question d'exemple n° 6).
- `VACUUM` sans `REORG ... APPLY (PURGE)` : le fichier qui contient la ligne est encore actif, il n'est pas supprimé.
- Croire que les DV exigent Photon.
- Partitionner par clé primaire pour « isoler » les `MERGE` : millions de petits fichiers.
- Désactiver PO « pour éviter les réécritures en arrière-plan ».
- Penser que désactiver `delta.enableDeletionVectors` downgrade le protocole ou réécrit les fichiers.
- Attendre la row-level concurrency sur une table **partitionnée**.
- Confondre DV (stockage des changements) et CDF (publication des changements).
- Croire que la compaction applique **tous** les DV : seul `REORG ... APPLY (PURGE)` le garantit.
- Ajouter `ZORDER BY` à une table à écritures concurrentes : c'est la seule forme d'`OPTIMIZE` qui reste en conflit avec les `MERGE`.

## Questions flash
1. Quel problème les deletion vectors résolvent-ils ?
<details><summary>Réponse</summary>

La **write amplification** : un petit `MERGE`/`UPDATE`/`DELETE` ne réécrit plus tout le fichier Parquet, il marque les lignes dans un DV.
</details>

2. Runtime minimal pour un `MERGE` avec DV sans Photon ?
<details><summary>Réponse</summary>

**DBR 14.3 LTS** (12.2 LTS avec Photon).
</details>

3. Séquence pour effacer physiquement une ligne d'une table avec DV ?
<details><summary>Réponse</summary>

`DELETE`, puis `REORG TABLE t APPLY (PURGE)`, puis `VACUUM` une fois la rétention écoulée.
</details>

4. Pourquoi `VACUUM` seul ne suffit-il pas après un `DELETE` avec DV ?
<details><summary>Réponse</summary>

Le fichier qui contient la ligne est toujours **actif** (la ligne est seulement masquée) : `VACUUM` ne supprime que des fichiers non référencés.
</details>

5. Trois conditions de la row-level concurrency ?
<details><summary>Réponse</summary>

DBR 14.3 LTS+, table **non partitionnée**, DV activés.
</details>

6. Que change le row tracking en plus ?
<details><summary>Réponse</summary>

Il résout aussi les conflits entre écritures et `OPTIMIZE` (liquid ou `ZORDER BY`).
</details>

7. Quelle métrique de `DESCRIBE HISTORY` montre qu'un `MERGE` a utilisé des DV ?
<details><summary>Réponse</summary>

`numTargetDeletionVectorsAdded` > 0 (et `numTargetRowsCopied` faible).
</details>

8. Comment retirer la fonctionnalité DV d'une table pour un client ancien ?
<details><summary>Réponse</summary>

`ALTER TABLE t DROP FEATURE deletionVectors` (DBR 16.4 LTS+) ; désactiver la propriété ne suffit pas.
</details>

9. Quelle exception indique deux streams sur le même checkpoint ?
<details><summary>Réponse</summary>

`ConcurrentTransactionException`.
</details>

10. Un `MERGE` sur une table partitionnée avec DV montre `numTargetDeletionVectorsAdded = 0`. Pourquoi, et que faire ?
<details><summary>Réponse</summary>

Sur une table partitionnée, `MERGE` peut décider par partition de réécrire les fichiers plutôt que d'écrire des DV ; convertir la table en liquid (non partitionnée).
</details>

## Sources
- https://docs.databricks.com/aws/en/delta/deletion-vectors — mécanisme, activation, réglage workspace, versions par opération, `REORG ... APPLY (PURGE)`, VACUUM, `DROP FEATURE`, `MERGE` sur table partitionnée, métriques
- https://docs.databricks.com/aws/en/optimizations/isolation/row-level-concurrency — conditions, row tracking, matrices de conflits, exceptions, limites
- https://docs.databricks.com/aws/en/sql/language-manual/delta-reorg-table — syntaxe `REORG`, `WHERE` sur partitions, idempotence, versions
- https://docs.databricks.com/aws/en/sql/language-manual/delta-vacuum — syntaxe actuelle sans `RETAIN`, rétention 7 jours, contrôle de sécurité
- https://docs.databricks.com/aws/en/sql/user/queries/performance-insights — insight `CONCURRENT_WRITE`
