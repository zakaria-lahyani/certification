# 6. Ensuring Data Security and Compliance — 8 %
> Databricks DE Professional · [Programme](../README.md) · [Suivi](../suivi.md)

~5 questions. Mot-clé de la section : **à l'échelle**. Une règle centrale bat toujours une modification table par table. Vérifié sur docs.databricks.com en décembre 2026.
Les bases (privilèges UC, row filters, column masks, syntaxe ABAC, DENY absent d'UC) sont dans la fiche Associate : [07 — Governance & Security](../../01-databricks-de-associate/topics/07-governance-security.md). Ici, on va plus loin : scénarios, ressources du workspace, anonymisation, pipelines conformes, purge RGPD.

## Fiches détaillées par sujet
- [Moindre privilège sur les objets Unity Catalog](06-security-compliance/01-moindre-privilege-uc.md) — les trois clés de lecture, niveau du grant, groupes de compte et SP, propriété par un groupe, `MANAGE` sans données, workspace binding
- [ACL des ressources du workspace](06-security-compliance/02-acl-workspace.md) — matrices jobs, pipelines, compute, SQL warehouses, secret scopes (et secrets UC), tokens ; run-as service principal
- [ABAC : row filters et column masks à l'échelle](06-security-compliance/03-abac.md) — syntaxe `CREATE POLICY`, `WHEN` vs `MATCH COLUMNS`, `EXCEPT` du pipeline, compute 16.4+, quotas, conflits
- [Anonymisation et pseudonymisation](06-security-compliance/04-anonymisation.md) — hachage salé / HMAC, tokenisation et vault, suppression, généralisation et k-anonymity, chiffrement, masquer ≠ anonymiser
- [Pipeline conforme : détecter et masquer les PII](06-security-compliance/05-pipeline-pii.md) — data classification, auto-tagging `class.*`, `ai_mask`, transformation en silver (batch et streaming), audit
- [Purge RGPD et rétention](06-security-compliance/06-purge-rgpd.md) — `MERGE`/`DELETE`, `REORG ... APPLY (PURGE)`, `VACUUM` et rétentions, CDF, streams aval et `skipChangeCommits`, Auto-TTL

## Ce qu'il faut maîtriser

### 1. Moindre privilège sur les objets Unity Catalog
- Lire une table = **`USE CATALOG` + `USE SCHEMA` + `SELECT`**. Écrire = la même chose + `MODIFY`.
- Accorder à des **groupes de compte**, jamais à des utilisateurs nominatifs. Un service principal se désigne par son **application ID**.
- Accorder **au niveau le plus bas qui couvre exactement le besoin** : schéma si « tables futures », table si objet isolé.
- **Propriété** : un objet UC peut appartenir à un **groupe** (recommandé en prod : `ALTER TABLE ... OWNER TO data_eng_owners`). Un propriétaire nominatif qui quitte l'entreprise = objet orphelin.

| Privilège | Sert à | Piège |
|---|---|---|
| `USE CATALOG` / `USE SCHEMA` | Traverser la hiérarchie | N'ouvre aucune donnée |
| `BROWSE` | Voir les métadonnées (Catalog Explorer, lineage) | Pas de lecture des données |
| `SELECT` / `MODIFY` | Lire / écrire (`INSERT`, `UPDATE`, `DELETE`, `MERGE`) | `MODIFY` n'inclut pas `SELECT` |
| `EXECUTE` | Appeler une UDF (et poser un masque, un filtre, une policy) | |
| `READ VOLUME` / `WRITE VOLUME` | Fichiers d'un volume | |
| `APPLY TAG` | Poser des tags sur l'objet (+ `ASSIGN` sur le governed tag) | |
| `MANAGE` | Gérer les grants, transférer, supprimer, **créer une policy ABAC** | **Ne donne pas** l'accès aux données ; exclu de `ALL PRIVILEGES` |
| `ALL PRIVILEGES` | Tout sauf `MANAGE` (et quelques autres) | Presque toujours la **mauvaise** réponse |

```sql
-- Job de prod : écrit dans prod.silver, lit prod.bronze, rien d'autre
GRANT USE CATALOG ON CATALOG prod TO `a1b2c3d4-sp-etl-appid`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod.bronze TO `a1b2c3d4-sp-etl-appid`;
GRANT USE SCHEMA, SELECT, MODIFY ON SCHEMA prod.silver TO `a1b2c3d4-sp-etl-appid`;
-- Analystes : gold seulement
GRANT USE CATALOG ON CATALOG prod TO `analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA prod.gold TO `analysts`;
SHOW GRANTS `analysts` ON SCHEMA prod.gold;
```
- **Isoler le brut sensible** : un schéma (ou catalogue) `prod.bronze_pii` sans aucun grant aux analystes, éventuellement limité à certains workspaces (**workspace bindings**).
- Pas de `DENY` sur les données dans UC : pour restreindre, ne pas accorder, `REVOKE` au bon niveau, ou filtrer / masquer. (Seule exception : les ABAC DENY policies, Beta, qui ne refusent que `MANAGE ACCESS CONTROL`.)

### 2. ACL des ressources du workspace
| Ressource | Niveaux (doc déc. 2026) | Ce qu'il faut retenir |
|---|---|---|
| **Job** | CAN VIEW · CAN MANAGE RUN · CAN EDIT (Beta) · CAN MANAGE · IS OWNER | MANAGE RUN = lancer/annuler des runs. CAN EDIT = modifier sans changer le run-as ni supprimer. **Un groupe ne peut pas être IS OWNER** |
| **Pipeline** (Lakeflow) | CAN VIEW · CAN RUN · CAN EDIT (Beta) · CAN MANAGE · IS OWNER | CAN EDIT ne change pas le run-as |
| **Compute** (cluster) | CAN VIEW · CAN ATTACH TO · CAN RESTART · CAN MANAGE | Seul CAN MANAGE voit les driver logs, redimensionne, gère les droits |
| **Compute policy** | CAN USE | Les non-admins ont besoin d'un droit explicite ; limite la config et le coût |
| **SQL warehouse** | CAN VIEW · CAN USE · CAN MONITOR · CAN MANAGE · IS OWNER | CAN USE = démarrer + requêter. CAN MONITOR = + voir les requêtes et l'onglet monitoring. Arrêter/éditer/supprimer = CAN MANAGE ou IS OWNER |
| **Notebook / fichier / dossier** | CAN VIEW (API : CAN READ) · CAN RUN · CAN EDIT · CAN MANAGE | Droits du dossier hérités par son contenu |
| **Git folder** | CAN READ · CAN RUN · CAN EDIT · CAN MANAGE | Branches, pull/push = CAN MANAGE |
| **Secret scope** | READ · WRITE · MANAGE | READ = lire et lister ; MANAGE = + gérer les ACL |
| **Personal access tokens** | NO PERMISSIONS · CAN USE · CAN MANAGE (admins) | Préférer un service principal (OAuth) pour l'automatisation |

- **Run as** d'un job : par défaut le **créateur**. En prod → **service principal** (recommandation officielle). Pour le choisir, il faut CAN MANAGE ou IS OWNER sur le job **et** le rôle **Service Principal User** sur le SP.
- Les données lues par le job dépendent des **grants UC du run-as**, pas de ceux de la personne qui clique sur *Run now*.
- **Secrets** : `secret('scope','key')` en SQL, `dbutils.secrets.get()` en Python ; valeur expurgée en *best effort* dans les sorties (`[REDACTED]`). Jamais de clé ou de sel en dur dans le code.
```bash
databricks secrets create-scope pii-keys
databricks secrets put-secret pii-keys hash_salt
databricks secrets put-acl pii-keys etl-service-principal-appid READ
databricks secrets list-acls pii-keys
```

| Besoin (scénario d'examen) | Réponse moindre privilège |
|---|---|
| L'astreinte relance les jobs sans les modifier | **CAN MANAGE RUN** |
| Un analyste lance des requêtes sur un warehouse | **CAN USE** |
| Un lead veut voir les requêtes des autres sans administrer | **CAN MONITOR** |
| Le job doit lire une clé de hachage | **READ** sur le scope pour le SP du job |
| Un développeur modifie les tâches mais ne doit pas changer l'identité | **CAN EDIT** (Beta) |

### 3. Row filters et column masks : 3 niveaux
| Niveau | Mécanisme | Quand |
|---|---|---|
| Vue dynamique | Vue avec `is_account_group_member()` / `session_user()` (`current_user()` = alias déprécié) | Exposer une version curée ; lourd pour beaucoup de tables |
| Par table | `ALTER TABLE ... SET ROW FILTER` / `ALTER COLUMN ... SET MASK` | Logique propre à quelques tables |
| **ABAC** | **Policy** liée à des **governed tags**, posée sur catalogue / schéma / table | **Des centaines de tables, y compris futures** |

- Poser un filtre/masque sur une table existante : **propriétaire** ou `MANAGE` **+** `SELECT`, et `EXECUTE` sur la fonction.
- Les fonctions tournent avec les **droits du définisseur**, sauf les fonctions de contexte (`session_user()` / son alias déprécié `current_user()`, `is_account_group_member()`) évaluées pour **l'appelant**. Une UDF de masque peut donc lire une table de référence que l'appelant ne voit pas.
- Limites : pas sur une **vue**, pas de **time travel** (masques/filtres de table), pas de **clone**, pas d'accès par chemin, pas de partage OpenSharing pour un masque de table.

### 4. ABAC avec governed tags (GA depuis le 13 mai 2026)
- **Governed tag** : tag de niveau compte avec une **tag policy** (valeurs autorisées, qui peut l'assigner : permission `ASSIGN`). Max 1 000 par compte, 500 valeurs par tag.
- **System governed tags `class.*`** (ex. `class.email_address`, `class.us_ssn`, `class.credit_card`) : posés par la **data classification**, non modifiables.
- **Policy** : `CREATE POLICY ... ON CATALOG | SCHEMA | TABLE` (metastore = Beta) ; s'applique à **tous les descendants** dont les tags correspondent, y compris futurs. **Le propriétaire de la table ne peut pas l'enlever.**
```sql
-- Masque central : tout email tagué, hors équipe privacy et identité du pipeline
CREATE FUNCTION prod.sec.redact_email(e STRING) RETURNS STRING
RETURN concat('***@', split_part(e, '@', 2));

CREATE POLICY mask_emails
ON CATALOG prod
COLUMN MASK prod.sec.redact_email
TO `account users`
EXCEPT `privacy_team`, `sp-silver-pipeline-appid`
FOR TABLES
MATCH COLUMNS has_tag('class.email_address') OR has_tag_value('pii', 'email') AS em
ON COLUMN em;

-- Filtre central : seulement les tables sensibles, colonne région taguée
CREATE POLICY eu_rows_only
ON SCHEMA prod.crm
ROW FILTER prod.sec.non_eu_region
TO `us_analysts`
FOR TABLES
WHEN has_tag_value('sensitivity', 'high')
MATCH COLUMNS has_tag('geo_region') AS r
USING COLUMNS (r);

SHOW EFFECTIVE POLICIES ON TABLE prod.crm.customers;
```
| Règle | Détail |
|---|---|
| Droits pour créer | `MANAGE` (ou propriété) sur l'objet + `EXECUTE` sur l'UDF ; metastore admin pour `ON METASTORE` |
| Compute | Serverless, ou standard/dedicated **DBR 16.4+** ; plus ancien → **ne peut pas lire** la table |
| `WHEN` / `MATCH COLUMNS` | `WHEN` choisit les **tables**, `MATCH COLUMNS` les **colonnes** (≤ 6 conditions filtre, ≤ 3 masque) |
| Principals | ≤ 20 dans `TO` + `EXCEPT` ; exemptés = données **brutes** |
| Conflit | Deux filtres (ou masques) **distincts** pour un même user/table → **erreur, accès bloqué** |
| Quotas | 100 policies par catalogue, 100 par schéma, 50 par table |
| Vues | DBR 19+, max 5 policies empilées par requête ; metric views non supportées |
| MV / streaming tables | Si l'identité du pipeline est visée → données **stockées masquées pour toujours** → la mettre dans `EXCEPT` |
| OpenSharing / clone | Possible seulement par un principal **exempté** de toutes les policies |
| Time travel | Avec ABAC : Beta (tables et compute éligibles) |
| AI Search | Un index construit depuis la table **n'applique pas** les policies |
| Tags non gouvernés | Ignorés par les policies |

### 5. Anonymisation vs pseudonymisation
- **Pseudonymisation** (RGPD art. 4(5)) : la donnée n'est plus attribuable **sans information supplémentaire conservée à part** (clé, sel, table de correspondance). **Reste une donnée personnelle** → RGPD applicable, droit à l'effacement compris.
- **Anonymisation** : ré-identification impossible par des moyens raisonnables → **hors RGPD**. Attention aux **quasi-identifiants** (code postal + date de naissance + sexe) : il faut souvent combiner suppression **et** généralisation.
- **k-anonymity** : chaque combinaison de quasi-identifiants partagée par au moins *k* personnes (sinon, supprimer ou généraliser davantage).
- La doc Databricks RGPD : **la suppression complète est l'option la plus sûre**, l'obfuscation (pseudonymisation, masquage) laisse un risque de ré-identification.

| Technique | Exemple SQL | Réversible ? | Joignable ? | Statut RGPD | Implémentation UC typique |
|---|---|---|---|---|---|
| **Hachage salé / HMAC** | `sha2(concat(secret('pii-keys','hash_salt'), email), 256)` ; `hex(hmac(key, email))` (DBR 19+ / DBSQL) | Non (sauf force brute si pas de sel) | **Oui** (déterministe) | Pseudonymisation | Colonne calculée bronze → silver par le pipeline ; sel dans un secret scope |
| **Tokenisation** | Table *vault* `email ↔ uuid()`, accès très restreint | **Oui**, via le vault | Oui (token) | Pseudonymisation | Vault dans un schéma isolé ; détokenisation par UDF ou jointure réservée |
| **Chiffrement** | `base64(aes_encrypt(email, secret('pii-keys','aes_key')))` / `aes_decrypt` | **Oui**, avec la clé | Selon le mode | Pseudonymisation | Clé dans un secret ; supprimer la clé = *crypto-shredding* |
| **Suppression / redaction** | `NULL`, `'***'`, `mask(phone)`, `regexp_replace(txt, '[0-9]{4,}', '####')`, colonne non sélectionnée | Non | Non | Anonymisation (si plus aucun quasi-identifiant) | Column mask, ou colonne absente de silver/gold |
| **Généralisation** | `date_trunc('MONTH', dob)`, `floor(age/10)*10`, `left(zip, 2)`, IP → `/24` | Non | Partiellement (par tranche) | Anonymisation (si k-anonymity atteinte) | Colonne transformée dans gold, ou masque qui renvoie la tranche |
| **Masquage dynamique** | Column mask / policy ABAC | Selon l'utilisateur | Selon l'utilisateur | **Contrôle d'accès**, pas une transformation | La donnée stockée reste en clair |

- `mask(str)` (DBR 12.2+) : majuscules → `X`, minuscules → `x`, chiffres → `n`, autres inchangés. `mask('Ab-12')` → `Xx-nn`.
- Hachage **sans sel** d'une donnée à faible entropie (téléphone, NIR, email connu) = retrouvable par dictionnaire. **MD5/SHA sans sel ≠ anonymisation.**
- Masque ≠ anonymisation : le propriétaire, les exemptés et tout accès hors UC aux fichiers voient la donnée.

```sql
-- Tokenisation : alimenter le vault, puis remplacer l'email par le token
MERGE INTO prod.pii_vault.email_tokens v
USING (SELECT DISTINCT email FROM prod.bronze_pii.customers) s
ON v.email = s.email
WHEN NOT MATCHED THEN INSERT (email, token) VALUES (s.email, uuid());

CREATE OR REPLACE TABLE prod.silver.customers AS
SELECT t.token AS customer_token,
       date_trunc('MONTH', c.birth_date) AS birth_month,   -- généralisation
       left(c.zip, 2)                    AS zip2,          -- généralisation
       c.country, c.segment                                  -- pas de nom, pas de téléphone : suppression
FROM prod.bronze_pii.customers c
JOIN prod.pii_vault.email_tokens t USING (email);
```

### 6. Pipeline conforme : détecter et masquer les PII (batch et streaming)
**Détection**
- **Data classification** (UC, **GA mai 2026**) : agent IA (LLM) qui scanne tables, **streaming tables et MV** (vues : Beta) des catalogues activés, de façon **incrémentale** (nouvelles tables/colonnes ≈ **sous 24 h**). Résultats : `system.data_classification.results` (contient des échantillons → accès restreint ; admins de compte par défaut).
- Activer : Catalog Explorer → catalogue → *Details* → **Data Classification** → *Enable* (propriétaire ou `MANAGE` du catalogue ; serverless requis). Coût : origine de facturation `DATA_CLASSIFICATION` dans `system.billing.usage`.
- **Auto-tagging désactivé par défaut** : on revoit les détections, puis on active l'auto-tagging par classe (niveau metastore ou catalogue). Les tags `class.*` posés déclenchent les policies ABAC qui les ciblent. API de configuration d'auto-tagging : Public Preview (oct. 2026).
- **Texte libre** (tickets, transcriptions) : `ai_mask(texte, array('person','email'))` (Public Preview ; v2.0 Beta). Résultat non déterministe → vérifier, filtrer les erreurs. Ou regex (`regexp_replace`) pour des formats connus.

**Contrôle, en défense en profondeur**
1. **Atterrissage isolé** : bronze PII dans un schéma sans grant analyste.
2. **Transformation dans le pipeline** (bronze → silver) : hacher / tokeniser / généraliser **avant** que la donnée n'atteigne les consommateurs. Fonctionne pareil en batch et en streaming (c'est une transformation de la requête).
3. **Tags + ABAC** sur silver/gold : toute colonne taguée (manuellement ou par classification) est masquée, y compris dans les tables futures.
4. **Identité du pipeline dans `EXCEPT`** si elle doit stocker la donnée brute ; sinon la MV / streaming table stocke des valeurs masquées.
5. **Audit** : `system.access.audit`, lineage colonne pour suivre où la PII se propage.

```sql
-- Lakeflow (SQL) : silver streaming pseudonymisé
CREATE OR REFRESH STREAMING TABLE prod.silver.events
AS SELECT sha2(concat(secret('pii-keys','hash_salt'), user_email), 256) AS user_key,
          date_trunc('HOUR', event_ts) AS event_hour,
          event_type
FROM STREAM prod.bronze_pii.events;
```
| Point streaming | Ce que dit la doc |
|---|---|
| Masques/filtres sur une MV ou ST d'un pipeline | Ajoutés/modifiés/supprimés via `CREATE OR REFRESH` (clauses `MASK` / `WITH ROW FILTER`, Preview) ou l'API Python |
| Exécution lors d'un refresh | Les fonctions tournent avec les droits du **propriétaire du pipeline** ; les fonctions de contexte sont évaluées au moment de la requête du lecteur |
| Compute dedicated | « Tables with row filters or column masks don't support streaming workloads on dedicated compute » |
| `readStream` sur une table source masquée/filtrée (standard, serverless) | Non documenté clairement (à vérifier) → préférer transformer en amont, ou lire depuis une source non masquée avec l'identité exemptée |
| Stockage d'une MV | Peut contenir des données amont (PII) absentes de la définition → ne pas exposer le stockage sous-jacent |

### 7. Purge RGPD (droit à l'effacement) et rétention
**Ce qui garde une copie de la donnée après un `DELETE`**

| Endroit | Effacé par | Délai par défaut |
|---|---|---|
| Anciens fichiers Parquet (time travel) | `VACUUM` | `delta.deletedFileRetentionDuration` = **7 jours** |
| Lignes soft-deleted (deletion vectors) | `REORG TABLE ... APPLY (PURGE)` **puis** `VACUUM` | idem |
| Change Data Feed (`_change_data`) | `VACUUM` | idem |
| Historique du log (métadonnées) | Nettoyage auto après checkpoint | `delta.logRetentionDuration` = **30 jours** (≥ deletedFileRetention en DBR 18+) |
| Table managée supprimée (`DROP`) | Fin de la fenêtre `UNDROP` | **7 jours** |
| Tables aval, MV, streaming tables, clones profonds, exports | Purge propre à chacun | — |
| Sources hors Delta (fichiers bruts, systèmes sources) | Hors Databricks | — |

**Runbook pas à pas**
1. **Table de contrôle** `ops.gdpr.deletion_requests (subject_key, requested_at, status)` ; job planifié sous service principal.
2. **Supprimer d'abord en bronze**, puis propager vers silver/gold. Pour beaucoup de demandes : un seul `MERGE ... WHEN MATCHED THEN DELETE` plutôt que N `DELETE`.
```sql
MERGE INTO prod.bronze_pii.customers t
USING (SELECT subject_key FROM ops.gdpr.deletion_requests WHERE status = 'PENDING') r
ON t.customer_id = r.subject_key
WHEN MATCHED THEN DELETE;
```
3. **Tables avec deletion vectors** : `REORG TABLE prod.bronze_pii.customers APPLY (PURGE);` (réécrit les fichiers ; les anciens fichiers existent encore).
4. **Attendre la rétention**, puis `VACUUM prod.bronze_pii.customers;` (ou laisser **Predictive Optimization**, qui lance `VACUUM` sur les tables managées). Vérifier avec `DESCRIBE HISTORY`.
5. **Streams en aval** : un `DELETE` casse un stream append-only → `.option("skipChangeCommits", "true")` sur les lectures, et supprimer aussi dans la cible. Alternative : lire le **CDF** et appliquer les suppressions dans le code.
6. **Pipelines** : MV → gère les suppressions de la source, au **refresh** ; streaming table → `DELETE` dans la ST + `skipChangeCommits` (le full refresh est possible mais perd ce qui n'est plus dans la source).
7. **Tokenisation** : supprimer aussi l'entrée du **vault** (le token résiduel devient non rattachable, si aucun autre quasi-identifiant).
8. **Prouver** : marquer la demande `DONE`, garder la version Delta et la date du `VACUUM` comme preuve d'exécution.

- **Rétention métier** : *Auto time-to-live* (DBR 17.3+, tables managées, Predictive Optimization requise) : `ALTER TABLE t DELETE ROWS 365 DAYS AFTER event_ts;` → suppressions asynchrones (délai jusqu'à ~6 jours + rétention) ; mettre `skipChangeCommits` sur les lectures streaming **avant** de l'activer.
- Réduire `delta.deletedFileRetentionDuration` raccourcit le délai d'effacement **et** le time travel ; Databricks recommande **≥ 7 jours**.
- `VACUUM` actuel : `VACUUM t [FULL | LITE | DRY RUN]` ; la rétention se règle par la propriété de table (la clause `RETAIN n HOURS` n'apparaît plus sur la page de syntaxe). Ne **jamais** désactiver `spark.databricks.delta.retentionDurationCheck.enabled` pour « aller plus vite ».

## Mind map
```mermaid
mindmap
  root((Securite et conformite))
    Moindre privilege UC
      USE CATALOG USE SCHEMA SELECT
      Groupes de compte
      Proprietaire groupe
      MANAGE sans donnees
    ACL workspace
      CAN MANAGE RUN job
      CAN USE warehouse
      Secret scope READ
      Run as service principal
    ABAC
      Governed tags
      WHEN tables MATCH colonnes
      EXCEPT identite pipeline
      DBR 16.4 ou serverless
      Conflit bloque acces
    Anonymisation
      Hachage sale ou HMAC
      Tokenisation vault
      Suppression
      Generalisation
      Pseudonyme reste personnel
    Pipeline PII
      Data classification
      Tags class auto
      ai mask texte libre
      Transformer en silver
    Purge RGPD
      DELETE ou MERGE
      REORG APPLY PURGE
      VACUUM apres 7 jours
      CDF et streams aval
      skipChangeCommits
```

## Cheat codes
- **« Trois clés pour lire : catalogue, schéma, table »** — `USE CATALOG` + `USE SCHEMA` + `SELECT`.
- **« Relancer ≠ gérer »** — CAN MANAGE RUN pour relancer un job, pas CAN MANAGE.
- **« USE pour requêter, MONITOR pour regarder les autres, MANAGE pour arrêter »** — SQL warehouse.
- **« Le job lit avec les droits de son run-as »** — en prod, un service principal.
- **« Des centaines de tables → ABAC, pas ALTER »** — policy centrale sur governed tag, tables futures comprises.
- **« WHEN choisit les tables, MATCH choisit les colonnes »**.
- **« Pipeline visé = données masquées pour toujours »** — mettre son identité dans `EXCEPT`.
- **« Haché, tokenisé, chiffré = encore personnel »** — pseudonymisation. Suppression + généralisation (k-anonymity) anonymisent.
- **« Pas de sel, pas de secret »** — sel dans un secret scope, jamais en dur.
- **« Masquer ≠ anonymiser »** — le masque cache à la lecture, la donnée stockée reste en clair.
- **« Classification détecte, tag déclenche, policy masque »**.
- **« DELETE efface la version, VACUUM efface le fichier »** — et entre les deux, `REORG ... APPLY (PURGE)` si deletion vectors.
- **« 7 pour les fichiers, 30 pour le log, 7 pour UNDROP »**.
- **« Un DELETE casse le stream → skipChangeCommits »**.
- **« Jamais 0 heure »** — `VACUUM` respecte la rétention.

## Pièges d'examen
- **`ALTER COLUMN ... SET MASK` sur chaque table** pour des centaines de tables : pas à l'échelle, ne couvre pas les tables futures, et le propriétaire peut faire `DROP MASK`.
- **Vues dynamiques dupliquant chaque table** : ancienne approche, l'accès à la table source contourne tout.
- **Row filter pour masquer une colonne** : un row filter cache des lignes, un column mask transforme une valeur.
- **`DENY` dans UC** : n'existe pas pour les données (hive_metastore seulement) ; les ABAC DENY policies (Beta) ne visent que `MANAGE ACCESS CONTROL`.
- **CAN MANAGE pour une équipe d'astreinte** : trop large → CAN MANAGE RUN.
- **Donner un job à un groupe en IS OWNER** : impossible ; owner = utilisateur ou service principal.
- **`ALL PRIVILEGES` au service principal du pipeline** : contraire au moindre privilège (et n'inclut même pas `MANAGE`).
- **Croire que `MANAGE` permet de lire** : il faut aussi `SELECT`.
- **Policy ABAC qui vise l'identité du pipeline** : la MV/ST stocke des valeurs masquées → `EXCEPT`.
- **Job en DBR 15.4 sur une table ABAC** : échec → 16.4+ ou serverless.
- **Tag libre (non gouverné) dans une policy** : ignoré.
- **Hachage MD5/SHA sans sel présenté comme anonymisation** : retrouvable par dictionnaire, et c'est de la pseudonymisation.
- **Penser qu'une donnée pseudonymisée échappe au RGPD** : elle reste personnelle, l'effacement s'applique.
- **Compter sur la data classification pour protéger immédiatement** : scan sous ~24 h, auto-tagging à activer → isoler le bronze et transformer dans le pipeline.
- **Considérer que `DELETE` suffit** : la donnée reste dans les anciennes versions, les deletion vectors et le CDF jusqu'au `VACUUM`.
- **Oublier `REORG ... APPLY (PURGE)`** sur une table avec deletion vectors.
- **`VACUUM` à 0 heure** : casse les lecteurs et jobs longs ; déconseillé par la doc.
- **Oublier les streams aval** : après un `DELETE` en source, le stream échoue sans `skipChangeCommits`.
- **Full refresh systématique d'une streaming table pour purger** : perd les données sorties de la rétention de la source.

## Lab guidé
**Durée : 75–90 min.** Prérequis et limites :
- **Workspace payant recommandé** (Azure Databricks Premium) : ABAC, governed tags, data classification, secret scopes ACL et service principals y sont disponibles. **Free Edition** : étapes 1, 2, 4 (sans `secret()` si pas de scope : remplace par un littéral), 5, 7, 8 ; ABAC, governed tags et data classification peuvent être absents (à vérifier dans *Catalog → Govern*).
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
- Crée un job vide → *Permissions* → `lab_analysts` en **CAN MANAGE RUN** ; *Run as* → `<sp>` (il te faut le rôle *Service Principal User* sur le SP).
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
(Note : avec le masque ABAC de l'étape 6, le time travel peut être refusé : c'est normal.)

**8. Stream aval et `skipChangeCommits` (10 min)** — notebook Python, serverless. D'abord `ALTER TABLE lab_sec.silver.customers ALTER COLUMN dept DROP MASK;` (lire en streaming une table masquée n'est pas clairement documenté).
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
- A : désactiver le contrôle de rétention et vacuumer à 0 h est déconseillé (casse lecteurs et jobs longs).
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
- https://docs.databricks.com/aws/en/jobs/privileges
- https://docs.databricks.com/aws/en/admin/clusters/policies
- https://docs.databricks.com/aws/en/security/auth/api-access-permissions
- https://docs.databricks.com/aws/en/sql/language-manual/functions/secret
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/manually-apply
- https://docs.databricks.com/aws/en/compute/single-user-fgac
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policies
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/requirements
- https://docs.databricks.com/aws/en/admin/governed-tags/
- https://www.databricks.com/blog/abac-row-filtering-and-column-masking-policies-governed-tags-and-data-classification-are-now
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-classification
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-classification-tags
- https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_mask
- https://docs.databricks.com/aws/en/sql/language-manual/functions/mask
- https://docs.databricks.com/aws/en/sql/language-manual/functions/hmac
- https://docs.databricks.com/aws/en/sql/language-manual/functions/aes_encrypt
- https://docs.databricks.com/aws/en/ldp/unity-catalog
- https://docs.databricks.com/aws/en/security/privacy/gdpr-delta
- https://docs.databricks.com/aws/en/sql/language-manual/delta-reorg-table
- https://docs.databricks.com/aws/en/sql/language-manual/delta-vacuum
- https://docs.databricks.com/aws/en/delta/vacuum
- https://docs.databricks.com/aws/en/delta/history
- https://docs.databricks.com/aws/en/tables/operations/auto-ttl
