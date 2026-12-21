# OpenSharing (ex-Delta Sharing) — Databricks DE Professional
> Fiche détaillée du sujet « OpenSharing » de la mind map de [02 — Data Ingestion & Acquisition](../02-ingestion-acquisition.md). Section(s) du guide officiel : **Section 2 — Data Ingestion & Acquisition** (« *Implement OpenSharing (D2D and Databricks-to-Open) and Clean Rooms for privacy-preserving collaboration* »).

## L'essentiel en 5 lignes
- **OpenSharing** = nouveau nom de **Delta Sharing** (annonce Databricks + Linux Foundation du **10 juin 2026**) : protocole ouvert, partage **zero-copy**, **lecture seule**, révocable ; clients et intégrations Delta Sharing existants restent compatibles ; la doc vit désormais sous `/opensharing/`.
- **Databricks-to-Databricks (D2D)** : destinataire = metastore **UC**, identifié par son **sharing identifier** (`<cloud>:<region>:<uuid>`, `SELECT CURRENT_METASTORE()`), **sans token** ; seul mode qui partage **notebooks, volumes, modèles, metric views, agent skills**.
- **Databricks-to-Open (D2O)** : n'importe quel client (pandas, Spark OSS, Power BI, Tableau, clients Iceberg via REST) ; **bearer token** (fichier de credentials téléchargeable **une seule fois**, **1 an max**, 2 tokens max lors d'une rotation) **ou OIDC federation** (JWT de l'IdP du destinataire échangé contre un token OAuth court).
- **Objets** : `SHARE` (`CREATE SHARE` sur le metastore), `RECIPIENT` (`CREATE RECIPIENT`), `PROVIDER` côté destinataire ; **`SELECT` est le seul privilège** accordable sur un share (`GRANT SELECT ON SHARE ... TO RECIPIENT ...`).
- **Coûts** : même région = **pas d'egress** ; cross-region / cross-cloud = egress du fournisseur cloud. Tokens D2O émis avant le 25/02/2026 sans expiration (ou expirant après le 25/02/2027) **expirent le 25/02/2027**.

## Vocabulaire et mise en route
| Objet | Côté | Rôle |
|---|---|---|
| **Share** | Fournisseur | Collection en lecture seule d'assets (tables, partitions, vues, volumes…) ; securable UC ; le supprimer coupe tous les destinataires |
| **Recipient** | Fournisseur | Organisation destinataire ; défini **par metastore** (partager depuis 2 metastores = 2 recipients) ; le supprimer retire tous ses accès |
| **Provider** | Destinataire | Organisation émettrice, vue depuis le metastore du destinataire |

- Activer OpenSharing sur le **metastore qui gère les données** (account admin ou metastore admin) pour partager hors du compte ou vers des clients non Databricks. Le partage **metastore à metastore dans un même compte** est toujours activé.
- OpenSharing est aussi la base de **Databricks Marketplace** et des **Clean Rooms** ([06](06-clean-rooms.md)).
- Audit : logs d'audit et tables système, côté fournisseur (création de shares/recipients, activité des destinataires) et destinataire (qui accède à quoi). Voir [04 — Tables système](../04-monitoring-alerting/01-tables-systeme.md).

## D2D sharing identifier
### Côté destinataire : obtenir l'identifiant
```sql
SELECT CURRENT_METASTORE();      -- ex. aws:eu-west-1:g0c979c8-3e68-4cdf-94af-d05c120ed1ef
```
### Côté fournisseur
```sql
CREATE SHARE IF NOT EXISTS sales_share COMMENT 'Gold sales for partner';   -- CREATE SHARE sur le metastore

ALTER SHARE sales_share ADD TABLE main.gold.sales
  PARTITION (region = 'EU')               -- partage partiel
  AS gold.sales_eu                        -- alias <schema>.<table> vu par le destinataire
  WITH HISTORY;                           -- time travel, CDF, streaming côté destinataire

ALTER SHARE sales_share ADD SCHEMA main.gold;          -- schéma entier, ajouts futurs inclus
ALTER SHARE sales_share ADD TABLE main.gold.orders_st; -- streaming table (SQL warehouse ou DBR 13.3 LTS+)

CREATE RECIPIENT IF NOT EXISTS partner_db
  USING ID 'aws:eu-west-1:g0c979c8-3e68-4cdf-94af-d05c120ed1ef';   -- authentication_type = DATABRICKS

GRANT SELECT ON SHARE sales_share TO RECIPIENT partner_db;
```
### Côté destinataire : monter le share
```sql
SHOW PROVIDERS;                                   -- (USE PROVIDER)
CREATE CATALOG IF NOT EXISTS partner_sales USING SHARE acme_provider.sales_share;
GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG partner_sales TO `analysts`;
SELECT * FROM partner_sales.gold.sales_eu VERSION AS OF 3;            -- si WITH HISTORY
SELECT * FROM table_changes('partner_sales.gold.sales_eu', 0, 3);     -- si CDF activé avant le partage
```
- Créer le catalogue : metastore admin, ou `CREATE CATALOG` + (`USE PROVIDER` ou propriété du provider).
- Le catalogue partagé est **en lecture seule** : impossible d'y accorder des droits d'écriture. Le créateur en est propriétaire et gère les grants locaux (héritage catalogue → tables).
- Streaming côté destinataire : `spark.readStream.format("deltaSharing")` ou `.table(...)` sur une table partagée avec historique (DBR 12.2 LTS+) ; options `startingVersion`, `startingTimestamp`, `maxFilesPerTrigger`, `maxBytesPerTrigger`, `readChangeFeed`, `ignoreDeletes`, `ignoreChanges` ; triggers `ProcessingTime` (défaut) ou `AvailableNow`.

### Options de `ALTER SHARE ... ADD TABLE`
| Option | Effet |
|---|---|
| `WITH HISTORY` / `WITHOUT HISTORY` | Défaut **WITH HISTORY en DBR 16.2+** (tables) ; WITHOUT avant ; schémas : WITH HISTORY quel que soit le DBR ; option disponible DBR 12.2 LTS+ |
| `PARTITION (col = 'v'), (...)` | Partage de partitions ; `PARTITION (country = CURRENT_RECIPIENT().country)` filtre par **propriété du destinataire** (DBR 12.2+) |
| `AS schema.table` | Alias obligatoire pour le destinataire |
| `COMMENT` | Description |

- `PARTITION` et `AS` **indisponibles** quand on partage un **schéma entier** (alias et partitions retirés).
- Tables avec **deletion vectors / column mapping** : à partager `WITH HISTORY` ; destinataire en SQL warehouse ou DBR **14.1+** (batch), **14.2+** (CDF et streaming), ou `delta-sharing-spark` 3.1+.
- CDF côté destinataire : activer le CDF **avant** de partager avec historique.
- Vues : définies sur des tables Delta, des foreign tables ou d'autres vues partageables ; le propriétaire du share doit avoir `SELECT` et les `USE`. Côté destinataire : jusqu'à 20 vues partagées par requête, ni time travel ni streaming sur une vue.
- **Foreign tables** (Federation) partageables : matérialisées dans le *default storage* (serverless requis), sans `LIMIT` ni pushdown.

## D2O token ou OIDC
### Recipient à token
```sql
CREATE RECIPIENT IF NOT EXISTS partner_open COMMENT 'Pandas partner';   -- authentication_type = TOKEN
DESCRIBE RECIPIENT partner_open;            -- activation_link (absent si déjà téléchargé)
GRANT SELECT ON SHARE sales_share TO RECIPIENT partner_open;
```
```bash
databricks recipients create partner_open
databricks recipients rotate-token partner_open 86400 --existing-token-expire-in-seconds 0
```
- Le destinataire ouvre le **lien d'activation** et télécharge le **fichier de credentials** (`config.share`) **une seule fois**.
- Durée : « *Tokens are valid for a maximum of one year after creation* » ; défaut = réglage de durée de vie des tokens du metastore (modifiable par un **account admin**, sans effet sur les recipients existants avant rotation).
- **Rotation** : au plus **2 tokens** (actif + ancien) ; nouvelle rotation impossible tant que l'ancien n'a pas expiré ; `0` = expiration immédiate de l'ancien. Rotation réservée au **propriétaire** du recipient.
- **Listes d'IP** sur le recipient (à la création ou après).
- Lecture côté destinataire :
```python
# pip install delta-sharing
import delta_sharing
profile = "config.share"
print(delta_sharing.SharingClient(profile).list_all_tables())
df = delta_sharing.load_as_pandas(f"{profile}#sales_share.gold.sales_eu")
```

### Recipient OIDC federation
- Alternative aux tokens longue durée pour un destinataire **sans workspace UC** : le destinataire présente un **JWT de son IdP** (Entra ID, Okta…), validé par une **politique** sur le recipient (issuer URL, subject claim, subject, audiences), échangé contre un **token OAuth Databricks court** ; durée imposée par l'IdP.
- **U2M** (Authorization Code, MFA de l'IdP) : Power BI, Tableau. **M2M** (Client Credentials, service principal de l'IdP) : clients Python et Spark OpenSharing.
- Création : *Catalog → OpenSharing → Shared by me → New recipient → Open → OIDC Federation*, puis ajouter la politique. `CREATE RECIPIENT` requis.
- Clients Iceberg : lien « *Iceberg OIDC profile generation portal* » de la politique par défaut ; les destinataires lisent les tables avec Iceberg reads en Delta **ou** en Iceberg via l'**API Iceberg REST**.

### Invitations par email (Beta)
- Activées par un account admin (*Previews : OpenSharing by email*) ; le GRANT envoie l'invitation. **Non compatibles avec OIDC federation**, ni avec les groupes ou service principals. Une invitation D2D peut être acceptée par jusqu'à **10 metastores**.

## GRANT SELECT ON SHARE
```sql
GRANT  SELECT ON SHARE sales_share TO   RECIPIENT partner_db;
REVOKE SELECT ON SHARE sales_share FROM RECIPIENT partner_db;
SHOW GRANT ON SHARE sales_share;             -- metastore admin, USE SHARE ou owner du share
SHOW GRANTS TO RECIPIENT partner_db;         -- metastore admin, USE RECIPIENT ou owner du recipient
```
| Action | Qui |
|---|---|
| Créer un share | Metastore admin ou **`CREATE SHARE`** |
| Créer un recipient | Metastore admin ou **`CREATE RECIPIENT`** |
| Lien d'activation | Metastore admin, `USE RECIPIENT` ou owner du recipient |
| **Accorder** l'accès | Metastore admin, ou (`USE SHARE` + `SET SHARE PERMISSION`, ou owner du share) **et** (`USE RECIPIENT` ou owner du recipient) |
| Révoquer | Metastore admin, `USE SHARE` ou owner du share |
| Ajouter un volume / modèle / notebook | `READ VOLUME` / `EXECUTE` / CAN READ sur le notebook (+ `USE CATALOG`, `USE SCHEMA`) |

- « *SELECT is the only privilege that you can grant a recipient on a share* ». Pas de `MODIFY`, pas d'`ALL PRIVILEGES`.
- Moindre privilège côté fournisseur : un data steward reçoit `USE SHARE` + `SET SHARE PERMISSION` + `USE RECIPIENT` plutôt que metastore admin (voir [06 — Moindre privilège UC](../06-security-compliance/01-moindre-privilege-uc.md)).

## Gérer shares et recipients en production
```sql
SHOW SHARES;                                        -- shares du metastore
SHOW ALL IN SHARE sales_share;                      -- contenu (tables, schémas, volumes...)
DESCRIBE SHARE sales_share;
ALTER SHARE sales_share REMOVE TABLE main.gold.sales;          -- retrait immédiat pour tous
ALTER SHARE sales_share OWNER TO `data-stewards`;
SHOW RECIPIENTS;
ALTER RECIPIENT partner_open OWNER TO `data-stewards`;
DROP RECIPIENT partner_open;                        -- supprime tous ses accès
```
- **Révoquer** un destinataire précis : `REVOKE SELECT ON SHARE`. **Retirer** un asset pour tous : `ALTER SHARE ... REMOVE`. **Couper** un destinataire D2O compromis : rotation du token avec expiration immédiate de l'ancien (`--existing-token-expire-in-seconds 0`) ou `DROP RECIPIENT`.
- **Propriétés de recipient** (clé/valeur, via Catalog Explorer, CLI ou SQL) utilisées dans `CURRENT_RECIPIENT('<prop>')` pour filtrer des partitions ou des vues dynamiques par destinataire ; propriétés par défaut : `databricks.accountId`, `databricks.metastoreId` (D2D seulement), `databricks.name`.
- Les nouvelles colonnes ou nouveaux shares peuvent mettre **environ une minute** à apparaître côté destinataire ; `information_schema` du catalogue partagé n'est à jour qu'après une requête directe ou un `DESCRIBE`.
- Séparation des rôles recommandée : l'équipe data qui **construit** les tables gold n'est pas forcément celle qui **décide** des partages ; déléguer `CREATE SHARE` / `SET SHARE PERMISSION` à un groupe de data stewards, garder `CREATE RECIPIENT` contrôlé (chaque recipient est un accès sortant).
- Pour un partage **partiel en colonnes** : partager une **vue** qui ne sélectionne que les colonnes autorisées (les tables avec column masks ne sont pas partageables).

## Ce qui ne se partage pas
- Tables avec colonnes `VOID`, **row filters ou column masks**, tables `SHALLOW CLONE`, tables avec **contraintes de clé étrangère** ; liquid clustering + filtre de partition ; tables R2 avec checkpoints V2. Lors d'un `ADD SCHEMA`, ces tables sont **filtrées** silencieusement.
- Streaming table partagée : pas de row filter / column mask / partition filter ; les destinataires **D2O** ne voient que le **snapshot courant**.
- D2O : **pas** de notebooks, volumes, modèles, metric views, agent skills.
- Supprimer un catalogue ou un schéma parent supprime en cascade les objets, même partagés.

## Limites (Resource limits)
| Élément | Limite | Relevable |
|---|---|---|
| Shares par metastore | 1 000 | Oui |
| Recipients par metastore | 5 000 | Oui |
| Providers par metastore | 1 000 | Oui |
| Tables par share | 1 000 | Oui |
| Schémas par share | 500 | Oui |
| Notebooks par share | 100 | Oui |
| Fichiers actifs par table partagée | 400 000 | Non |

## Tableaux de comparaison / de décision
| | **D2D** | **D2O** |
|---|---|---|
| Destinataire | Workspace UC (tout compte, cloud, région) | N'importe quelle plateforme |
| Authentification | Sharing identifier, **sans token** | Bearer token (1 an max) ou OIDC federation |
| Assets | Tables, vues, MV, ST, Iceberg managées, foreign tables **+ notebooks, volumes, modèles, metric views, agent skills** | Tables, vues, MV, ST (snapshot), Iceberg managées, foreign tables |
| Gouvernance côté destinataire | UC (catalogue partagé, grants, audit) | Celle de l'outil client |
| Création | `CREATE RECIPIENT ... USING ID '...'` | `CREATE RECIPIENT ...` (TOKEN) ou UI OIDC |

| Énoncé | Réponse |
|---|---|
| Partenaire sur Databricks, autre cloud, refuse les tokens | **D2D** |
| Partager un volume de PDF ou un notebook | **D2D** uniquement |
| Partenaire en pandas sans Databricks | **D2O** token |
| Partenaire Power BI + Entra ID, pas de secret longue durée | **D2O OIDC federation (U2M)** |
| Chaque destinataire ne voit que son pays | `PARTITION (country = CURRENT_RECIPIENT().country)` |
| Analyse croisée sans voir les données de l'autre | **Clean Rooms**, pas OpenSharing |
| Lire une base PostgreSQL du partenaire | Pas OpenSharing (Federation ou Lakeflow Connect) |

## Pièges d'examen
- **`GRANT MODIFY` ou `ALL PRIVILEGES` sur un share** : seul `SELECT` existe.
- **Volume, notebook ou modèle en D2O** : D2D seulement.
- **Token D2O « sans expiration »** pour une politique « pas de secret longue durée » : OIDC federation ; et durée max 1 an de toute façon.
- **Lien d'activation renvoyé une 2e fois** : téléchargement unique ; il faut faire une rotation du token.
- **Table avec row filter / column mask ajoutée à un share** : refusée ; partager une vue filtrée ou partitionner.
- **Croire que le destinataire peut écrire** dans le catalogue partagé : lecture seule.
- **Penser que le cross-region est gratuit** : egress facturé par le cloud (gratuit seulement dans la même région).
- **Créer un recipient D2D depuis un autre metastore** que celui des données : le recipient est par metastore.
- **Invitation par email + OIDC federation** : incompatibles.

## Questions flash
1. Quel est le nouveau nom de Delta Sharing, et depuis quand ?
<details><summary>Réponse</summary>

**OpenSharing**, annoncé le 10 juin 2026 ; compatibilité ascendante avec les clients Delta Sharing.
</details>

2. Format du sharing identifier D2D et comment l'obtenir ?
<details><summary>Réponse</summary>

`<cloud>:<region>:<uuid>` du metastore destinataire, via `SELECT CURRENT_METASTORE();`.
</details>

3. Seul privilège accordable à un recipient sur un share ?
<details><summary>Réponse</summary>

`SELECT`.
</details>

4. Durée maximale d'un token D2O et nombre de tokens pendant une rotation ?
<details><summary>Réponse</summary>

**1 an** ; **2** tokens au plus (actif + rotaté).
</details>

5. Combien de fois peut-on télécharger le fichier de credentials ?
<details><summary>Réponse</summary>

**Une seule fois** via le lien d'activation.
</details>

6. Quels assets sont réservés au D2D ?
<details><summary>Réponse</summary>

Notebooks, volumes, modèles, metric views, agent skills.
</details>

7. Défaut `WITH HISTORY` / `WITHOUT HISTORY` pour une table ajoutée à un share ?
<details><summary>Réponse</summary>

`WITH HISTORY` en DBR 16.2+, `WITHOUT HISTORY` sur les versions antérieures (schémas : toujours WITH HISTORY).
</details>

8. Comment un destinataire D2D lit-il un share dans UC ?
<details><summary>Réponse</summary>

`CREATE CATALOG <cat> USING SHARE <provider>.<share>;` (CREATE CATALOG + USE PROVIDER, ou metastore admin), puis grants UC habituels.
</details>

9. Qu'apporte l'OIDC federation par rapport au token ?
<details><summary>Réponse</summary>

Pas de secret longue durée : le JWT de l'IdP du destinataire est échangé contre un token OAuth Databricks de courte durée ; U2M (Power BI, Tableau) ou M2M (clients Python/Spark).
</details>

10. Date d'expiration forcée des anciens tokens D2O ?
<details><summary>Réponse</summary>

**25 février 2027** pour les tokens émis avant le 25/02/2026 sans expiration ou expirant après le 25/02/2027.
</details>

## Sources
- https://docs.databricks.com/aws/en/opensharing/ — D2D vs D2O, assets partageables, egress, objets, activation sur le metastore, limites, invitations email (Beta)
- https://www.databricks.com/blog/delta-sharing-opensharing-what-changed-whats-next — renommage Delta Sharing → OpenSharing (juin 2026), compatibilité
- https://docs.databricks.com/aws/en/opensharing/create-share — `CREATE SHARE`, `ALTER SHARE ADD TABLE` (HISTORY, PARTITION, AS), streaming tables, schémas, foreign tables, deletion vectors
- https://docs.databricks.com/aws/en/opensharing/create-recipient — recipient D2D `USING ID`, `CURRENT_METASTORE()`
- https://docs.databricks.com/aws/en/opensharing/create-recipient-token — recipient token, activation unique, 1 an, rotation, 25/02/2027, listes d'IP, privilèges
- https://docs.databricks.com/aws/en/opensharing/create-recipient-oidc-fed — OIDC federation, U2M/M2M, politiques
- https://docs.databricks.com/aws/en/opensharing/grant-access — `GRANT/REVOKE SELECT ON SHARE`, qui peut accorder, `SHOW GRANT`
- https://docs.databricks.com/aws/en/opensharing/read-data-databricks — `CREATE CATALOG ... USING SHARE`, lecture seule, time travel, CDF, streaming, limites
- https://docs.databricks.com/aws/en/resources/limits — quotas shares, recipients, tables par share
