# 6. Ensuring Data Security and Compliance — 8 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-06)

~5 questions. Mot-clé de la section : **à l'échelle**. Une règle centrale bat toujours une modification table par table. Vérifié sur docs.databricks.com en décembre 2026.
Les bases (privilèges UC, row filters, column masks, syntaxe ABAC, absence de `DENY` dans UC) sont dans la fiche Associate : [07 — Governance & Security](../../01-databricks-de-associate/topics/07-governance-security.md). Ici, on va plus loin : scénarios, ressources du workspace, anonymisation, pipelines conformes, purge RGPD.

## Le principe
- **En une phrase :** accès : des groupes et le strict nécessaire ; à l'échelle : governed tags + ABAC ; conformité : savoir si la donnée est cachée (masque), pseudonymisée, anonymisée ou effacée (`DELETE` → `REORG ... APPLY (PURGE)` → `VACUUM`).
- **L'image à retenir :** un immeuble de bureaux. Les badges vont aux équipes, pas aux personnes (groupes et grants) ; une étiquette rouge sur un dossier déclenche le rideau partout, même dans les salles construites demain (governed tag + ABAC) ; la broyeuse ne détruit que les papiers jetés depuis plus de 7 jours (`VACUUM` et sa rétention par défaut).
- **La question à se poser à l'examen :** « Qui s'exécute vraiment (run-as, pipeline), combien de tables sont concernées, et la donnée est-elle seulement cachée ou réellement transformée, voire effacée ? »

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Des centaines de tables, tables futures, le propriétaire ne doit pas pouvoir retirer la règle | **Policy ABAC** sur un governed tag (pas `ALTER ... SET MASK`) |
| Une ou deux tables, logique propre à l'équipe | Filtre ou masque **manuel** (`SET ROW FILTER`, `SET MASK`) |
| Écrire la logique d'un filtre ou d'un masque | Une **UDF SQL** (booléen pour le row filter, valeur de remplacement pour le column mask), posée par `SET ROW FILTER` / `SET MASK` ou par une policy ABAC |
| Restreindre lignes ou colonnes selon le groupe via une vue | **Vue dynamique** avec `is_account_group_member('groupe')` |
| Lire un mot de passe ou un sel dans un job ou un notebook | **Secret scope** + `dbutils.secrets.get(scope, key)` (SQL : `secret()`), jamais en dur |
| La MV ou streaming table du pipeline contient des `***` | Run-as du pipeline dans **`EXCEPT`**, puis refresh |
| Un job en DBR 15.4 échoue sur une table protégée par ABAC | **DBR 16.4+** ou serverless |
| L'astreinte relance les jobs sans les modifier | **CAN MANAGE RUN** (pipeline : **CAN RUN**) |
| Un lead doit voir les requêtes des autres sans administrer le warehouse | **CAN MONITOR** (requêter seulement : CAN USE) |
| Définir un service principal comme run-as | CAN MANAGE ou IS OWNER sur le job **+** rôle **« Service principal: User »** sur le SP |
| Clé de jointure stable sans pouvoir retrouver l'email | **Hachage salé / HMAC**, sel dans un secret scope |
| Partager un jeu de données hors RGPD | **Suppression + généralisation** jusqu'à la k-anonymity |
| Détecter et masquer la PII des tables créées chaque semaine | **Data classification** + auto-tagging `class.*` + policy ABAC |
| Ligne encore lisible en `VERSION AS OF` après un `DELETE` | `REORG ... APPLY (PURGE)` puis **`VACUUM`** après la rétention |
| Stream aval en échec après une purge en source | **`skipChangeCommits`** + suppression dans la cible (ou CDF) |

## Fiches détaillées par sujet
- [Moindre privilège sur les objets Unity Catalog](06-security-compliance/01-moindre-privilege-uc.md) — les trois clés de lecture, niveau du grant, groupes de compte et SP, propriété par un groupe, `MANAGE` sans données, workspace binding
- [ACL des ressources du workspace](06-security-compliance/02-acl-workspace.md) — matrices jobs, pipelines, compute, SQL warehouses, secret scopes (et secrets UC), tokens ; run-as service principal
- [ABAC : row filters et column masks à l'échelle](06-security-compliance/03-abac.md) — syntaxe `CREATE POLICY`, `WHEN` vs `MATCH COLUMNS`, `EXCEPT` du pipeline, compute 16.4+, quotas, conflits
- [Anonymisation et pseudonymisation](06-security-compliance/04-anonymisation.md) — hachage salé / HMAC, tokenisation et vault, suppression, généralisation et k-anonymity, chiffrement, masquer ≠ anonymiser
- [Pipeline conforme : détecter et masquer les PII](06-security-compliance/05-pipeline-pii.md) — data classification, auto-tagging `class.*`, `ai_mask`, transformation en silver, PII en streaming (ingestion, expectations, quarantaine), audit
- [Purge RGPD et rétention](06-security-compliance/06-purge-rgpd.md) — `MERGE`/`DELETE`, `REORG ... APPLY (PURGE)`, `VACUUM` et rétentions, CDF, streams aval et `skipChangeCommits`, Auto-TTL

## Ce qu'il faut maîtriser

### 1. Moindre privilège sur les objets Unity Catalog
- Lire une table = **`USE CATALOG` + `USE SCHEMA` + `SELECT`**. Écrire = la même chose + `MODIFY` (qui n'inclut pas `SELECT`). `BROWSE` montre les métadonnées sans aucune donnée.
- Accorder à des **groupes de compte**, jamais à des utilisateurs nominatifs ; un service principal se désigne par son **application ID** ; en prod, **propriétaire = groupe**.
- Accorder **au niveau le plus bas qui couvre exactement le besoin** : schéma si « tables futures », table si objet isolé.
- `MANAGE` gère grants, propriété, suppression et policies ABAC **sans lire** les données ; `ALL PRIVILEGES` n'inclut pas `MANAGE` et est presque toujours la mauvaise réponse.
- **L'instruction `DENY` n'existe pas en Unity Catalog** (seulement dans le `hive_metastore` legacy). Pour restreindre : ne pas accorder, `REVOKE` au niveau où le grant a été posé, isoler (schéma dédié, **workspace binding**), filtrer ou masquer. Les ABAC DENY policies (Beta) ne refusent que `MANAGE ACCESS CONTROL`, jamais `SELECT`.
```sql
-- Job de prod : lit prod.bronze, écrit prod.silver (tables futures comprises), rien d'autre
GRANT USE CATALOG ON CATALOG prod TO `a1b2c3d4-sp-etl-appid`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod.bronze TO `a1b2c3d4-sp-etl-appid`;
GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA prod.silver TO `a1b2c3d4-sp-etl-appid`;
```
Tableau des privilèges, diagnostic des refus, propriété et workspace binding : [fiche détaillée](06-security-compliance/01-moindre-privilege-uc.md).

### 2. ACL des ressources du workspace
- **Job** : CAN VIEW < **CAN MANAGE RUN** (lancer, annuler, réparer) < CAN EDIT (Beta, sans changer le run-as) < CAN MANAGE / IS OWNER. **Un groupe ne peut pas être IS OWNER**. Pipeline : **CAN RUN** pour l'astreinte.
- **SQL warehouse** : CAN USE (démarrer, requêter) < **CAN MONITOR** (+ requêtes des autres, monitoring) < CAN MANAGE / IS OWNER (arrêter, éditer, supprimer).
- **Cluster** : CAN ATTACH TO < CAN RESTART < CAN MANAGE (driver logs, édition). **Compute policy** et **tokens** : CAN USE.
- **Secret scope** : READ (lire et lister **tous** les secrets du scope) < WRITE < MANAGE (+ ACL). Lecture par `secret('scope','key')` en SQL ou `dbutils.secrets.get()` ; valeur affichée `[REDACTED]`. Jamais de sel ou de clé en dur.
- **Run as** d'un job : le créateur par défaut, un **service principal** en prod. Pour choisir un SP, il faut CAN MANAGE ou IS OWNER sur le job **et** le rôle **« Service principal: User »** sur ce SP (API : `roles/servicePrincipal.user`). Ce n'est **pas** une permission `CAN_USE`, qui vaut pour les compute policies, les SQL warehouses et les tokens.
- Les données lues par le job dépendent des **grants UC du run-as**, pas de ceux de la personne qui clique sur *Run now*.

Matrices complètes, commandes CLI des secrets et chaîne d'un job de prod : [fiche détaillée](06-security-compliance/02-acl-workspace.md).

### 3. Row filters et column masks : 3 niveaux

| Niveau | Mécanisme | Quand |
|---|---|---|
| Vue dynamique | Vue avec `is_account_group_member()` / `session_user()` (`current_user()` = alias déprécié) | Exposer une version curée ; lourd pour beaucoup de tables |
| Par table | `ALTER TABLE ... SET ROW FILTER` / `ALTER COLUMN ... SET MASK` | Logique propre à quelques tables |
| **ABAC** | **Policy** liée à des **governed tags**, posée sur catalogue / schéma / table | **Des centaines de tables, y compris futures** |

- Poser un filtre/masque manuel : **propriétaire** ou `MANAGE` **+** `SELECT`, et `EXECUTE` sur la fonction. Le filtre renvoie un `BOOLEAN` ; le masque renvoie une valeur **du type de la colonne ou castable vers ce type**.
- Les fonctions tournent avec les **droits du définisseur**, sauf les fonctions de contexte (`session_user()`, `is_account_group_member()`) évaluées pour **l'appelant**.
- Limites : pas sur une **vue**, pas de **time travel** (filtres/masques manuels), pas de **clone**, pas d'accès par chemin.

### 4. ABAC avec governed tags
- **Statut** : GA. Notes de version : governed tags le **2 avril 2026**, policies ABAC le **28 avril 2026** ; annonce commune (ABAC, governed tags, data classification) sur le blog Databricks le **13 mai 2026**. Attachement au metastore : Beta.
- **Governed tag** : tag de niveau compte avec une **tag policy** (valeurs autorisées, permission `ASSIGN`). Les tags libres sont **ignorés** par les policies. Les tags système **`class.*`** sont posés par la data classification.
- **Policy** : `CREATE POLICY ... ON CATALOG | SCHEMA | TABLE` ; s'applique à **tous les descendants** dont les tags correspondent, futurs compris ; **le propriétaire de la table ne peut pas l'enlever**.
```sql
CREATE POLICY mask_emails ON CATALOG prod
COLUMN MASK prod.sec.redact_email
TO `account users` EXCEPT `privacy_team`, `sp-silver-pipeline-appid`
FOR TABLES
MATCH COLUMNS has_tag('class.email_address') OR has_tag_value('pii', 'email') AS em
ON COLUMN em;
SHOW EFFECTIVE POLICIES ON TABLE prod.crm.customers;
```
- **`WHEN`** choisit les **tables** (tags de table), **`MATCH COLUMNS`** les **colonnes** (tags de colonne) ; exemptés (`EXCEPT`) = données **brutes**.
- Créer : `MANAGE` (ou propriété) + `EXECUTE` sur l'UDF. Lire : **serverless** ou standard/dedicated **DBR 16.4+** ; plus ancien → **ne peut pas lire** la table.
- **Identité du pipeline visée → MV/ST stockée masquée pour toujours** → la mettre dans `EXCEPT`.
- **Deux filtres (ou masques) distincts** pour un même user/table, ou un masque manuel + un masque ABAC sur la même colonne → **erreur, accès bloqué**.
- Un index AI Search construit depuis la table **n'applique pas** les policies. Quotas, vues, time travel, OpenSharing, clone : [fiche détaillée](06-security-compliance/03-abac.md).

### 5. Anonymisation vs pseudonymisation
- **Pseudonymisation** (RGPD art. 4(5)) : non attribuable **sans information conservée à part** (sel, clé, vault). **Reste une donnée personnelle** : RGPD et droit à l'effacement s'appliquent.
- **Anonymisation** : ré-identification impossible par des moyens raisonnables → **hors RGPD**. Il faut traiter aussi les **quasi-identifiants** (code postal + date de naissance + sexe) jusqu'à la **k-anonymity** (chaque combinaison partagée par au moins *k* personnes).
- Doc RGPD Databricks : **la suppression complète est l'option la plus sûre** ; l'obfuscation laisse un risque de ré-identification.

| Technique | Exemple | Réversible ? | Joignable ? | Statut RGPD |
|---|---|---|---|---|
| **Hachage salé / HMAC** | `sha2(concat(secret('pii-keys','hash_salt'), email), 256)` | Non | **Oui** | Pseudonymisation |
| **Tokenisation** | Vault `email ↔ uuid()` en schéma isolé | **Oui**, via le vault | Oui | Pseudonymisation |
| **Chiffrement** | `aes_encrypt(email, clé)` | **Oui**, avec la clé | Selon le mode | Pseudonymisation |
| **Suppression** | `NULL`, `'***'`, `mask(phone)`, colonne non sélectionnée | Non | Non | Anonymisation (si plus de quasi-identifiant) |
| **Généralisation** | `date_trunc('MONTH', dob)`, `left(zip, 2)` | Non | Par tranche | Anonymisation (si k-anonymity) |
| **Masquage dynamique** | Column mask / policy ABAC | Selon l'utilisateur | Selon l'utilisateur | **Contrôle d'accès** : la donnée stockée reste en clair |

Fonctions (`hmac`, `mask`, `aes_encrypt`), vault et détokenisation, contrôle de k-anonymity : [fiche détaillée](06-security-compliance/04-anonymisation.md).

### 6. Pipeline conforme : détecter et masquer les PII (batch et streaming)
- **Détecter** : la **data classification** (GA) scanne tables, streaming tables et MV des catalogues activés, de façon incrémentale (**sous ~24 h**). **Auto-tagging désactivé par défaut** : après revue, il pose les tags `class.*` qui déclenchent les policies ABAC. Texte libre : `ai_mask` (Public Preview, non déterministe) ou regex.
- **Défense en profondeur** : 1) bronze PII **isolé** ; 2) **transformation dans le pipeline** (hacher, tokeniser, généraliser) **avant** silver ; 3) tags + **ABAC** sur silver/gold ; 4) identité du pipeline dans **`EXCEPT`** si elle doit stocker le brut ; 5) **audit** (`system.access.audit`, lineage colonne).
- **Streaming** : la transformation est une projection de la requête, identique en batch et en streaming. À l'ingestion, hacher ou tokeniser dans le stream ; des **expectations** détectent la PII résiduelle (regex sur le texte libre) ; les lignes suspectes partent en **quarantaine** dans un schéma restreint plutôt que d'être perdues (`DROP ROW`) ou publiées.
- **Lire en streaming une table filtrée ou masquée** : sur standard, serverless ou SQL warehouse, filtre et masque s'appliquent à chaque lecture, streaming comprise, avec l'identité du lecteur (run-as pour un pipeline) ; la cible reçoit donc des valeurs masquées. Sur **dedicated compute**, le streaming sur ces tables **n'est pas supporté** (lectures batch seulement).
```sql
-- Lakeflow (SQL) : silver streaming pseudonymisé, la PII n'atteint jamais silver
CREATE OR REFRESH STREAMING TABLE prod.silver.events
AS SELECT sha2(concat(secret('pii-keys','hash_salt'), user_email), 256) AS user_key,
          date_trunc('HOUR', event_ts) AS event_hour, event_type
FROM STREAM prod.bronze_pii.events;
```
Masques sur MV/ST (`CREATE OR REFRESH`), code de quarantaine, requêtes d'audit : [fiche détaillée](06-security-compliance/05-pipeline-pii.md).

### 7. Purge RGPD (droit à l'effacement) et rétention
**Ce qui garde une copie de la donnée après un `DELETE`**

| Endroit | Effacé par | Délai par défaut |
|---|---|---|
| Anciens fichiers Parquet (time travel) | `VACUUM` | `delta.deletedFileRetentionDuration` = **7 jours** |
| Lignes soft-deleted (deletion vectors) | `REORG TABLE ... APPLY (PURGE)` **puis** `VACUUM` | idem |
| Change Data Feed (`_change_data`) | `VACUUM` | idem |
| Historique du log (métadonnées) | Nettoyage auto après checkpoint | `delta.logRetentionDuration` = **30 jours** |
| Table managée supprimée (`DROP`) | Fin de la fenêtre `UNDROP` | **7 jours** |
| Tables aval, MV, streaming tables, clones, exports, vault, sources hors Delta | Purge propre à chacun | — |

- **Runbook** : table de demandes + job planifié sous SP → supprimer **d'abord en bronze** (un seul `MERGE ... WHEN MATCHED THEN DELETE` pour beaucoup de demandes) → propager à silver/gold et au vault → `REORG ... APPLY (PURGE)` si deletion vectors → `VACUUM` après la rétention (ou **Predictive Optimization**) → prouver (`DESCRIBE HISTORY`).
- **Aval** : MV → suppression gérée au **refresh** ; streaming table → `DELETE` dans la ST + `skipChangeCommits` sur la lecture (le full refresh perd ce qui n'est plus dans la source).
- **Rétention métier** : *Auto time-to-live* (DBR 17.3+, tables managées, Predictive Optimization) : `ALTER TABLE t DELETE ROWS 365 DAYS AFTER event_ts;` ; poser `skipChangeCommits` sur les lecteurs streaming **avant** de l'activer.
- Syntaxe documentée : `VACUUM t { {FULL | LITE} | DRY RUN }`, sans clause de durée ; la rétention se règle par `delta.deletedFileRetentionDuration` (Databricks recommande **≥ 7 jours**). Ne **jamais** désactiver `spark.databricks.delta.retentionDurationCheck.enabled`.

Runbook SQL complet, CDF, options de lecture streaming, Auto-TTL : [fiche détaillée](06-security-compliance/06-purge-rgpd.md).

## Mind map
```mermaid
mindmap
  root((Sécurité et conformité))
    Moindre privilège UC
      Trois clés pour lire
      Groupes de compte
      Propriétaire groupe
      MANAGE sans données
      Pas de DENY
    ACL workspace
      CAN MANAGE RUN job
      CAN USE warehouse
      Secret scope READ
      Run as service principal
    ABAC
      Governed tags
      WHEN tables MATCH colonnes
      EXCEPT identité pipeline
      Serverless ou DBR 16.4
      Conflit bloque accès
    Anonymisation
      Hachage salé ou HMAC
      Tokenisation vault
      Suppression et généralisation
      Pseudonyme reste personnel
    Pipeline PII
      Data classification
      Tags class auto
      ai mask texte libre
      Transformer avant silver
      Quarantaine streaming
    Purge RGPD
      DELETE ou MERGE
      REORG APPLY PURGE
      VACUUM après rétention
      skipChangeCommits
```

## Cheat codes
- **« Trois portes pour lire : catalogue, schéma, table »**
  Il faut `USE CATALOG`, `USE SCHEMA` et `SELECT` : une porte fermée suffit à bloquer.
- **« Relancer ≠ gérer »**
  CAN MANAGE RUN relance et annule ; CAN MANAGE modifie, supprime et gère les droits.
- **« Le job voit avec les yeux de son run-as »**
  Les grants UC vérifiés sont ceux du run-as (un SP en prod), pas ceux de qui clique.
- **« WHEN choisit les tables, MATCH choisit les colonnes »**
  Dans une policy ABAC, `WHEN` lit les tags de table, `MATCH COLUMNS` les tags de colonne.
- **« Pipeline masqué, table masquée pour toujours »**
  Si le run-as est visé par la policy, la MV/ST stocke des `***` : le mettre dans `EXCEPT`.
- **« Haché, tokenisé, chiffré : toujours identifié »**
  Ce sont des pseudonymisations ; seules suppression et généralisation anonymisent.
- **« Classification détecte, tag déclenche, policy masque »**
  L'ordre de la chaîne automatique, avec l'auto-tagging à activer entre les deux premiers maillons.
- **« DELETE efface la version, VACUUM efface le fichier »**
  Entre les deux, `REORG ... APPLY (PURGE)` si la table a des deletion vectors.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 7 jours | `delta.deletedFileRetentionDuration` par défaut (fenêtre avant `VACUUM`) | La broyeuse ne prend que les papiers jetés depuis plus de 7 jours |
| 30 jours | `delta.logRetentionDuration` par défaut | Un mois d'historique |
| 7 jours | Fenêtre `UNDROP` d'une table managée | |
| DBR 16.4 | Minimum (standard/dedicated) pour lire ou créer une policy ABAC | Sinon serverless |
| DBR 12.2 LTS / 15.4 LTS | Filtres/masques manuels : standard / dedicated | |
| DBR 19+ | `hmac()`, policies ABAC sur les vues, automatic CDF | |
| DBR 17.3+ | Configurer l'Auto-TTL | |
| ~24 h | Scan incrémental d'une nouvelle table par la data classification | |
| 20 | Principals max dans `TO` + `EXCEPT` | |
| 6 / 3 | Conditions `MATCH COLUMNS` max : filtre / masque | |
| 100 / 100 / 50 | Policies max par catalogue / schéma / table | |
| 1 000 / 500 | Governed tags par compte / valeurs par tag | |
| 5 | Policies empilées max par requête sur une vue | |
| ~6 jours + rétention | Délai **typique, non garanti** d'effacement physique par l'Auto-TTL | En général moins de 3 j `DELETE` + 3 j `VACUUM` |
| 2 avr. / 28 avr. / 13 mai 2026 | GA governed tags / GA ABAC (notes de version) / annonce blog commune | |

## Pièges d'examen
- **`ALTER COLUMN ... SET MASK` sur chaque table** pour des centaines de tables : pas à l'échelle, ne couvre pas les tables futures, et le propriétaire peut faire `DROP MASK`.
- **`DENY` dans UC** : l'instruction n'existe pas ; les ABAC DENY policies (Beta) ne visent que `MANAGE ACCESS CONTROL`.
- **Donner un job à un groupe en IS OWNER** : impossible ; owner = utilisateur ou service principal.
- **« CAN_USE sur le service principal » pour le choisir comme run-as** : c'est le rôle « Service principal: User », plus CAN MANAGE ou IS OWNER sur le job.
- **`ALL PRIVILEGES` au service principal du pipeline** : contraire au moindre privilège (et n'inclut même pas `MANAGE`).
- **Croire que `MANAGE` permet de lire** : il faut aussi `SELECT`.
- **Sel ou clé en dur dans le code** : secret scope, READ pour le seul SP du pipeline.
- **Policy ABAC qui vise l'identité du pipeline** : la MV/ST stocke des valeurs masquées → `EXCEPT`.
- **Tag libre (non gouverné) dans une policy** : ignoré.
- **Hachage MD5/SHA sans sel présenté comme anonymisation** : retrouvable par dictionnaire, et c'est de la pseudonymisation.
- **Penser qu'une donnée pseudonymisée échappe au RGPD** : elle reste personnelle, l'effacement s'applique.
- **Column mask présenté comme anonymisation** : il cache à la lecture, la donnée stockée reste en clair.
- **Compter sur la data classification pour protéger immédiatement** : scan sous ~24 h, auto-tagging à activer → isoler le bronze et transformer dans le pipeline.
- **Expectation `DROP ROW` pour écarter de la PII** : la ligne disparaît sans trace ; si elle doit être traitée, quarantaine dans un schéma restreint.
- **Streaming sur une table filtrée ou masquée en dedicated compute** : non supporté.
- **Considérer que `DELETE` suffit** : la donnée reste dans les anciennes versions, les deletion vectors et le CDF jusqu'au `VACUUM`.
- **Oublier `REORG ... APPLY (PURGE)`** sur une table avec deletion vectors.
- **`VACUUM` à 0 heure** : casse les lecteurs et jobs longs ; déconseillé par la doc.
- **Oublier les streams aval** : après un `DELETE` en source, le stream échoue sans `skipChangeCommits`.
- **Full refresh systématique d'une streaming table pour purger** : perd les données sorties de la rétention de la source.

## Lab guidé
**Durée : 75–90 min.** Prérequis et limites :
- **Workspace payant recommandé** (Azure Databricks Premium) : ABAC, governed tags, data classification, secret scopes ACL et service principals y sont disponibles. **Free Edition** : fais les étapes 1, 2, 4 (remplace `secret()` par un littéral si tu n'as pas de scope), 5, 7 et 8 ; les étapes 3 et 6 demandent un workspace payant.
- Compute : **serverless** (notebook ou SQL warehouse). `hmac()` exige DBSQL ou DBR 19+.
- Remplace `<sp>` par l'application ID d'un service principal de test et `<moi>` par ton email.

**1. Données brutes sensibles (5 min)**
```sql
CREATE CATALOG IF NOT EXISTS lab_sec;
CREATE SCHEMA IF NOT EXISTS lab_sec.bronze_pii;
CREATE SCHEMA IF NOT EXISTS lab_sec.silver;
CREATE SCHEMA IF NOT EXISTS lab_sec.vault;
CREATE TABLE lab_sec.bronze_pii.customers (
  customer_id INT, full_name STRING, email STRING, phone STRING,
  birth_date DATE, zip STRING, notes STRING)
TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true', 'delta.enableDeletionVectors' = 'true');
INSERT INTO lab_sec.bronze_pii.customers VALUES
 (1,'Ana Lopez','ana@x.com','+33612345678','1990-04-12','75011','Call Ana at ana@x.com'),
 (2,'Bob Stone','bob@y.com','+33698765432','1985-11-02','69003','VIP, phone 0698765432'),
 (42,'Chen Li','chen@z.com','+33611112222','2001-01-30','13008','Asked for GDPR erasure');
```
✅ Attendu : 3 lignes ; `SHOW TBLPROPERTIES` montre CDF et deletion vectors activés.

**2. Moindre privilège UC (10 min)** — crée le groupe de compte `lab_analysts`.
```sql
GRANT USE CATALOG ON CATALOG lab_sec TO `lab_analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA lab_sec.silver TO `lab_analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA lab_sec.bronze_pii TO `<sp>`;
GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA lab_sec.silver TO `<sp>`;
SHOW GRANTS `lab_analysts` ON SCHEMA lab_sec.bronze_pii;
```
✅ Attendu : aucun droit des analystes sur `bronze_pii` ; le SP a lecture bronze et écriture silver seulement.

**3. ACL workspace (10 min, workspace payant)**
- Crée un job vide → *Permissions* → `lab_analysts` en **CAN MANAGE RUN** ; *Run as* → `<sp>` (il te faut CAN MANAGE sur le job et le rôle *Service principal: User* sur le SP).
- SQL warehouse → *Permissions* → `lab_analysts` en **CAN USE**.
```bash
databricks secrets create-scope lab-pii
databricks secrets put-secret lab-pii hash_salt      # saisis une valeur aléatoire longue
databricks secrets put-acl lab-pii <sp> READ
databricks secrets list-acls lab-pii
```
✅ Attendu : un membre de `lab_analysts` peut lancer le job mais pas modifier ses tâches ; le SP est seul (avec toi, MANAGE) sur le scope.

**4. Pseudonymisation et anonymisation (15 min)**
```sql
-- Vault de tokens
CREATE TABLE lab_sec.vault.email_tokens (email STRING, token STRING);
MERGE INTO lab_sec.vault.email_tokens v
USING (SELECT DISTINCT email FROM lab_sec.bronze_pii.customers) s ON v.email = s.email
WHEN NOT MATCHED THEN INSERT (email, token) VALUES (s.email, uuid());

CREATE OR REPLACE TABLE lab_sec.silver.customers AS
SELECT c.customer_id,
       t.token                                                       AS email_token,   -- tokenisation
       sha2(concat(secret('lab-pii','hash_salt'), c.phone), 256)     AS phone_hash,    -- hachage salé
       date_trunc('MONTH', c.birth_date)                             AS birth_month,   -- généralisation
       floor(datediff(current_date(), c.birth_date) / 3650) * 10     AS age_band,      -- généralisation
       left(c.zip, 2)                                                AS dept,          -- généralisation
       regexp_replace(c.notes, '[\\w.]+@[\\w.]+|\\+?[0-9]{9,}', '[REDACTED]') AS notes_redacted  -- suppression
FROM lab_sec.bronze_pii.customers c
JOIN lab_sec.vault.email_tokens t ON c.email = t.email;
SELECT * FROM lab_sec.silver.customers;
SELECT sha2('+33612345678', 256) = phone_hash FROM lab_sec.silver.customers WHERE customer_id = 1;
```
✅ Attendu : plus de nom, email ni téléphone en clair ; la dernière requête renvoie `false` (le sel empêche l'attaque par dictionnaire).
Option texte libre : `SELECT ai_mask(notes, array('person','email','phone')) FROM lab_sec.bronze_pii.customers;` → entités remplacées par `[MASKED]` (Public Preview, région compatible).

**5. `mask()` et masque de table (5 min)**
```sql
SELECT mask(phone), mask(email, 'X', 'x', '9', '*') FROM lab_sec.bronze_pii.customers;
CREATE FUNCTION lab_sec.silver.mask_dept(d STRING) RETURNS STRING
RETURN CASE WHEN is_account_group_member('lab_privacy') THEN d ELSE 'XX' END;
ALTER TABLE lab_sec.silver.customers ALTER COLUMN dept SET MASK lab_sec.silver.mask_dept;
SELECT dept FROM lab_sec.silver.customers;
```
✅ Attendu : `+nnnnnnnnnnn` ; hors `lab_privacy`, `dept = XX`.

**6. Data classification + ABAC (15 min, workspace payant)**
1. Catalog Explorer → `lab_sec` → *Details* → **Data Classification** → *Enable* (schéma `bronze_pii`). Reviens plus tard (scan incrémental, jusqu'à ~24 h) : détections `class.email_address`, `class.phone_number`, `class.name`.
2. En attendant, tag manuel avec un governed tag créé dans *Govern → Governed tags* : `lab_pii`, valeur `email`.
```sql
ALTER TABLE lab_sec.bronze_pii.customers ALTER COLUMN email SET TAGS ('lab_pii' = 'email');
CREATE FUNCTION lab_sec.silver.redact_email(e STRING) RETURNS STRING
RETURN concat('***@', split_part(e, '@', 2));
CREATE POLICY lab_mask_email ON CATALOG lab_sec
COLUMN MASK lab_sec.silver.redact_email
TO `account users` EXCEPT `<sp>`
FOR TABLES
MATCH COLUMNS has_tag_value('lab_pii', 'email') OR has_tag('class.email_address') AS em
ON COLUMN em;
SELECT email FROM lab_sec.bronze_pii.customers;
SHOW EFFECTIVE POLICIES ON TABLE lab_sec.bronze_pii.customers;
```
✅ Attendu : toi (non exempté) vois `***@x.com` ; le SP (exempté) voit les emails pour alimenter le vault. Essaie `ALTER TABLE ... ALTER COLUMN email DROP MASK` : la policy reste.

**7. Purge RGPD du client 42 (15 min)**
```sql
DELETE FROM lab_sec.bronze_pii.customers WHERE customer_id = 42;
DELETE FROM lab_sec.silver.customers WHERE customer_id = 42;
DELETE FROM lab_sec.vault.email_tokens WHERE email = 'chen@z.com';
DESCRIBE HISTORY lab_sec.bronze_pii.customers;
SELECT * FROM lab_sec.bronze_pii.customers VERSION AS OF 1 WHERE customer_id = 42;
SELECT * FROM table_changes('lab_sec.bronze_pii.customers', 2) WHERE customer_id = 42;
REORG TABLE lab_sec.bronze_pii.customers APPLY (PURGE);
VACUUM lab_sec.bronze_pii.customers DRY RUN;
```
✅ Attendu : l'historique montre le `DELETE` (métriques de deletion vectors probables) ; **la ligne 42 est toujours lisible** en time travel et dans le CDF (`_change_type = delete`) ; après `REORG`, une version `OPTIMIZE`/`REORG` apparaît ; `DRY RUN` ne liste encore rien ou presque : les fichiers ont moins de 7 jours. Leçon : la purge physique n'a lieu qu'au `VACUUM` après rétention.
(Note : le time travel sur une table protégée par ABAC est en Beta ; s'il est refusé, lance cette requête avec le SP exempté.)

**8. Stream aval et `skipChangeCommits` (10 min)** — notebook Python, serverless. D'abord `ALTER TABLE lab_sec.silver.customers ALTER COLUMN dept DROP MASK;` : sinon le stream lit `dept` avec ton identité et écrit `XX` dans la cible (un masque s'applique à chaque lecture, streaming comprise).
```python
src = "lab_sec.silver.customers"
spark.sql("CREATE VOLUME IF NOT EXISTS lab_sec.silver.chk")
def run(skip):
    r = spark.readStream
    if skip: r = r.option("skipChangeCommits", "true")
    return (r.table(src).writeStream
              .option("checkpointLocation", f"/Volumes/lab_sec/silver/chk/gold_{skip}")
              .trigger(availableNow=True).toTable(f"lab_sec.silver.gold_{skip}"))
run(False).awaitTermination()
spark.sql(f"DELETE FROM {src} WHERE customer_id = 2")
run(False).awaitTermination()   # échoue : changement non append dans la source
run(True).awaitTermination()    # passe : le commit de suppression est ignoré
```
✅ Attendu : le 2ᵉ run échoue (erreur du type `DELTA_SOURCE_TABLE_IGNORE_CHANGES`) ; avec `skipChangeCommits`, le stream continue, **mais la ligne 2 reste dans la cible** → il faut la supprimer aussi dans `gold_*`.

**9. Rétention et nettoyage (5 min)**
```sql
ALTER TABLE lab_sec.bronze_pii.customers SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = '7 days');
DROP POLICY lab_mask_email ON CATALOG lab_sec;
DROP CATALOG lab_sec CASCADE;
```

## Questions d'entraînement

**Q1.** *(Objective: least-privilege ACLs — UC securables)*
A production job runs as a service principal. It must read all tables in `prod.bronze`, write to all current and future tables in `prod.silver`, and have no other access. Which grants follow least privilege?
- A. `GRANT ALL PRIVILEGES ON CATALOG prod` to the service principal
- B. `USE CATALOG` on `prod`; `USE SCHEMA, SELECT` on `prod.bronze`; `USE SCHEMA, SELECT, MODIFY` on `prod.silver`, all to the service principal's application ID
- C. `MANAGE` on schemas `prod.bronze` and `prod.silver` to the service principal
- D. `SELECT` and `MODIFY` on each existing table of both schemas to the job owner's user account

<details><summary>Réponse</summary>

**B.** Les deux `USE` permettent de traverser, les grants au niveau schéma couvrent les tables futures, et l'identité est le service principal (application ID).
- A : beaucoup trop large (et n'inclut même pas `MANAGE`).
- C : `MANAGE` permet de gérer les droits, pas de lire ni d'écrire les données.
- D : ne couvre pas les tables futures et lie le job à un utilisateur nominatif.
</details>

**Q2.** *(Objective: least-privilege ACLs — workspace resources)*
An on-call support group must be able to trigger and cancel runs of production jobs and view their results, but must not change job tasks, schedules, or the run-as identity. Which permission should be granted on the jobs?
- A. CAN VIEW
- B. CAN MANAGE RUN
- C. CAN MANAGE
- D. IS OWNER

<details><summary>Réponse</summary>

**B.** CAN MANAGE RUN permet de lancer et d'annuler des runs, et de voir les résultats, sans modifier le job.
- A : CAN VIEW ne permet pas de lancer un run.
- C : CAN MANAGE permet d'éditer la définition, le planning et les permissions : trop large.
- D : un groupe ne peut pas être IS OWNER, et c'est le niveau le plus large.
</details>

**Q3.** *(Objective: least-privilege ACLs — workspace resources)*
A team lead needs to see the query history and monitoring tab of a shared SQL warehouse and run queries on it, but must not stop, edit, or delete the warehouse. Which permission is the least privilege?
- A. CAN USE
- B. CAN MONITOR
- C. CAN MANAGE
- D. IS OWNER

<details><summary>Réponse</summary>

**B.** CAN MONITOR ajoute à CAN USE la vue des requêtes et de l'onglet monitoring, sans droit d'arrêter ni d'éditer.
- A : CAN USE démarre et requête, mais ne montre pas les requêtes des autres ni le monitoring.
- C et D : seuls CAN MANAGE et IS OWNER peuvent arrêter, éditer ou supprimer : trop large.
</details>

**Q4.** *(Objective: ABAC with governed tags)*
A column mask policy keyed on the governed tag `pii` is attached to catalog `prod`. A Lakeflow pipeline, whose run-as identity is included in the policy's `TO` clause, builds a materialized view that must contain raw values for a downstream fraud model run by an exempt group. After refresh, the materialized view contains masked values. What should the data engineer do?
- A. Grant `SELECT` on the source tables to the pipeline identity
- B. Add the pipeline's run-as identity to the policy's `EXCEPT` clause, then refresh the materialized view
- C. Move the policy from the catalog to each source table
- D. Remove the `pii` tag from the materialized view columns after each refresh

<details><summary>Réponse</summary>

**B.** Le refresh tourne sous l'identité du pipeline ; si elle est visée par la policy, la MV stocke des valeurs masquées. On l'exempte (`EXCEPT`) et on rafraîchit. Les lecteurs non exemptés restent masqués par la policy.
- A : le pipeline lit déjà ; le problème est le masquage, pas le droit de lecture.
- C : changer le niveau d'attachement ne change pas l'identité visée, et ne passe pas à l'échelle.
- D : manuel, fragile, et retire la protection des lecteurs.
</details>

**Q5.** *(Objective: ABAC with governed tags)*
A governance team wants US analysts to see only non-EU rows in every table of schema `prod.crm` that is tagged `sensitivity = high`, using the column tagged `geo_region`. Other tables in the schema must not be filtered. Which policy design is correct?
- A. `ROW FILTER` policy on schema `prod.crm` with `WHEN has_tag_value('sensitivity','high')` and `MATCH COLUMNS has_tag('geo_region') AS r USING COLUMNS (r)`
- B. `COLUMN MASK` policy on schema `prod.crm` that returns NULL for EU values of the `geo_region` column
- C. `ROW FILTER` policy on schema `prod.crm` with `MATCH COLUMNS has_tag_value('sensitivity','high')`
- D. `ALTER TABLE ... SET ROW FILTER` on every table, run by a nightly job that reads tags from `information_schema`

<details><summary>Réponse</summary>

**A.** `WHEN` sélectionne les **tables** par leurs tags, `MATCH COLUMNS` sélectionne la **colonne** passée à l'UDF de filtre.
- B : un masque change une valeur, les lignes EU restent visibles.
- C : `MATCH COLUMNS` évalue les tags des colonnes, pas de la table : aucune table ne serait correctement ciblée.
- D : pas à l'échelle, trou de sécurité entre deux runs, et retirable par le propriétaire.
</details>

**Q6.** *(Objective: anonymization and pseudonymization)*
Analysts must join customer activity across tables by a stable key, without being able to recover the customer's email. The key must not be recoverable by hashing a list of known emails. Which approach fits?
- A. `md5(email)` computed in the silver layer
- B. `sha2(concat(secret('pii-keys','salt'), email), 256)` computed by the pipeline, with `READ` on the secret scope granted only to the pipeline's service principal
- C. A column mask that returns `mask(email)` for analysts
- D. Replace the email by `NULL` in silver

<details><summary>Réponse</summary>

**B.** Un hachage salé (ou HMAC) avec un sel secret donne une clé déterministe, donc joignable, mais non recalculable sans le sel. C'est de la pseudonymisation.
- A : MD5 sans sel est retrouvable par dictionnaire d'emails connus.
- C : `mask()` produit `xxx@x.xxx` pour beaucoup de clients : la valeur n'est pas unique, donc inutilisable pour une jointure fiable.
- D : la suppression empêche toute jointure.
</details>

**Q7.** *(Objective: anonymization and pseudonymization)*
A dataset will be shared with an external research partner and must fall outside GDPR scope. It contains `email`, `birth_date`, `zip`, and `purchase_amount`. Which transformation set is most appropriate?
- A. Replace `email` with a salted SHA-256 hash; keep the other columns
- B. Tokenize `email` through a vault table; keep the other columns
- C. Drop `email`, generalize `birth_date` to an age band and `zip` to a region, and suppress rows whose quasi-identifier combination is shared by fewer than *k* people
- D. Keep all columns and apply an ABAC column mask on `email` for the partner

<details><summary>Réponse</summary>

**C.** Seules la suppression et la généralisation des identifiants **et** des quasi-identifiants (k-anonymity) peuvent produire une donnée anonyme, hors RGPD.
- A et B : hachage et tokenisation = pseudonymisation, la donnée reste personnelle ; et date de naissance + code postal permettent de ré-identifier.
- D : un masque est un contrôle d'accès ; la donnée stockée reste personnelle (et le partage d'une table ABAC exige un propriétaire de share exempté).
</details>

**Q8.** *(Objective: compliant pipeline — PII detection and masking)*
New tables containing personal data are created every week by several teams in catalog `prod`. The security team wants sensitive columns detected automatically and masked with minimal manual work, including in streaming tables. What should they implement?
- A. Enable Data Classification on catalog `prod`, enable auto-tagging for the relevant classes after review, and create ABAC column mask policies matching the `class.*` tags
- B. Ask each team to add `ALTER COLUMN ... SET MASK` to their pipeline code
- C. Run `ai_mask` on every table nightly and overwrite the data
- D. Create dynamic views over each new table and grant analysts access only to views

<details><summary>Réponse</summary>

**A.** La data classification scanne les tables, streaming tables et MV de façon incrémentale et pose les tags `class.*` (auto-tagging à activer) ; les policies ABAC qui ciblent ces tags masquent automatiquement, y compris les tables futures.
- B : dépend de chaque équipe, ne passe pas à l'échelle, retirable par le propriétaire.
- C : `ai_mask` sert au texte libre, est non déterministe, et réécrire les données chaque nuit détruit l'information.
- D : une vue par table, et les tables sources restent accessibles.
</details>

**Q9.** *(Objective: data purging — GDPR right to erasure)*
A customer's rows were deleted with `DELETE` from a Unity Catalog managed table that has deletion vectors and Change Data Feed enabled. An auditor shows the data is still readable with `VERSION AS OF`. Which sequence physically removes it while respecting Databricks recommendations?
- A. `OPTIMIZE` the table, then `VACUUM ... RETAIN 0 HOURS` after disabling the retention duration check
- B. `REORG TABLE ... APPLY (PURGE)`, then `VACUUM` once the deleted-file retention period has elapsed (or let Predictive Optimization run it)
- C. `RESTORE TABLE` to the version before the delete, then `DELETE` again
- D. Disable Change Data Feed; the time travel versions are then removed automatically

<details><summary>Réponse</summary>

**B.** `REORG ... APPLY (PURGE)` réécrit les fichiers pour retirer les lignes soft-deleted ; `VACUUM` supprime ensuite les anciens fichiers (et ceux du CDF) une fois la rétention écoulée (7 jours par défaut).
- A : désactiver le contrôle de rétention et vacuumer à 0 h est déconseillé (casse lecteurs et jobs longs) ; de plus, `RETAIN` ne fait plus partie de la syntaxe documentée de `VACUUM` (la durée vient de `delta.deletedFileRetentionDuration`).
- C : `RESTORE` ramène la donnée, sans rien purger.
- D : désactiver le CDF n'efface ni l'historique ni les fichiers existants.
</details>

**Q10.** *(Objective: data purging — downstream streaming)*
After GDPR deletes are applied to `silver.customers`, a Structured Streaming job that reads it to append into `gold.customer_events` fails because the source is no longer append-only. The gold table must also comply with erasure. What is the correct fix?
- A. Set `ignoreChanges` to false and restart the stream from a new checkpoint every day
- B. Set `skipChangeCommits` to true on the streaming read, and apply the same deletes to `gold.customer_events`
- C. Run a full refresh of the gold table from the source every time a delete happens, without other changes
- D. Disable deletion vectors on `silver.customers`

<details><summary>Réponse</summary>

**B.** `skipChangeCommits` fait ignorer au stream les commits de suppression/mise à jour ; comme ils ne sont pas propagés, il faut supprimer aussi dans la cible (ou piloter les suppressions via le CDF).
- A : repartir d'un nouveau checkpoint retraite tout ou perd des données, et ne purge pas le gold.
- C : coûteux, et perd ce qui n'est plus disponible dans la source.
- D : sans rapport : le stream échouerait de la même façon sur un `DELETE`.
</details>

## Auto-test
1. Hundreds of tables contain PII. You need one central rule that masks every column tagged pii, including future tables, and table owners must not be able to remove it. What do you implement?
<details><summary>Réponse</summary>Une policy ABAC (<code>CREATE POLICY ... COLUMN MASK ... FOR TABLES MATCH COLUMNS has_tag_value('pii', ...) AS c ON COLUMN c</code>) attachée au catalogue ou au schéma, sur un <b>governed tag</b>. Compute serverless ou DBR 16.4+. Exempter les identités de pipeline qui doivent stocker la donnée brute.</details>

2. An analyst has SELECT on a table but gets a permission error. What is likely missing?
<details><summary>Réponse</summary><code>USE CATALOG</code> sur le catalogue et/ou <code>USE SCHEMA</code> sur le schéma parent. Si la table est protégée par ABAC, vérifier aussi le runtime (16.4+ ou serverless).</details>

3. After DELETE of a customer's rows on a table with deletion vectors, what steps physically remove the data, and what else must be purged?
<details><summary>Réponse</summary><code>REORG TABLE ... APPLY (PURGE)</code>, puis <code>VACUUM</code> après la rétention (<code>delta.deletedFileRetentionDuration</code>, 7 jours par défaut ; ou Predictive Optimization). Le <code>VACUUM</code> efface aussi les fichiers CDF. Propager aux tables aval, MV (refresh), streaming tables (DELETE + <code>skipChangeCommits</code>), vault de tokens et sources hors Delta.</details>

4. Is a salted SHA-256 hash of an email anonymization or pseudonymization?
<details><summary>Réponse</summary>Pseudonymisation : la valeur reste unique et joignable, et le sel est une information supplémentaire conservée à part. La donnée reste personnelle au sens du RGPD.</details>

5. The on-call team must be able to re-run jobs but not edit them. Which permission? And which identity should the job run as?
<details><summary>Réponse</summary>CAN MANAGE RUN sur les jobs. Le job tourne en <b>service principal</b> (Run as), dont les grants UC déterminent les données accessibles.</details>

## Sources
- https://docs.databricks.com/aws/en/sql/language-manual/functions/current_user — `current_user()` est un alias déprécié de `session_user()`
- https://www.databricks.com/learn/certification/data-engineer-professional (guide officiel, oct. 2026)
- https://docs.databricks.com/aws/en/security/auth/access-control/
- https://docs.databricks.com/aws/en/jobs/privileges — run-as : CAN MANAGE ou IS OWNER + Service Principal User
- https://docs.databricks.com/aws/en/security/auth/access-control/service-principal-acl — rôle « Service principal: User » (`roles/servicePrincipal.user`)
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/manually-apply
- https://docs.databricks.com/aws/en/compute/single-user-fgac
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policies
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/requirements
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policy-evaluation — conflits (masque manuel + ABAC, policies distinctes)
- https://docs.databricks.com/aws/en/release-notes/product/2026/april — GA governed tags (2 avril), data classification (20 avril), ABAC (28 avril 2026)
- https://docs.databricks.com/aws/en/admin/governed-tags/
- https://www.databricks.com/blog/abac-row-filtering-and-column-masking-policies-governed-tags-and-data-classification-are-now
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-classification
- https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_mask
- https://docs.databricks.com/aws/en/ldp/unity-catalog
- https://docs.databricks.com/aws/en/ldp/expectation-patterns — quarantaine des lignes invalides
- https://docs.databricks.com/aws/en/security/privacy/gdpr-delta
- https://docs.databricks.com/aws/en/sql/language-manual/delta-reorg-table
- https://docs.databricks.com/aws/en/sql/language-manual/delta-vacuum
- https://docs.databricks.com/aws/en/delta/vacuum
- https://docs.databricks.com/aws/en/tables/operations/auto-ttl
