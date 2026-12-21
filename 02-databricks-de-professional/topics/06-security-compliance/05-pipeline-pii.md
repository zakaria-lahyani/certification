# Pipeline conforme : détecter et masquer les PII — Databricks DE Professional
> Fiche détaillée du sujet « Pipeline PII » de la mind map de [06 — Security & Compliance](../06-security-compliance.md). Section(s) du guide officiel : **Section 6 — Ensuring Data Security and Compliance**, objectif « Implement a compliant data pipeline that enforces PII detection and masking controls across batch and streaming workloads using Unity Catalog features ».

## L'essentiel en 5 lignes
- **Data classification** (UC, **GA mai 2026**) : agent IA (motifs, métadonnées, LLM) qui scanne **tables, streaming tables et MV** (vues : **Beta**) des catalogues activés, de façon **incrémentale** (nouvelles tables/colonnes en général **sous 24 h**) ; résultats dans `system.data_classification.results` (contient des échantillons, **account admins** par défaut) ; **serverless** requis.
- **Auto-tagging désactivé par défaut** : on revoit les détections, puis on active l'auto-tagging par classe (metastore ou catalogue) ; les tags système **`class.*`** posés déclenchent les **policies ABAC** qui les ciblent : « **classification détecte, tag déclenche, policy masque** ».
- **Texte libre** : `ai_mask(texte, array('person','email'))` (**Public Preview**, v2.0 **Beta**), non déterministe → contrôler ; ou `regexp_replace` pour les formats connus.
- **Défense en profondeur** : bronze PII **isolé** → **transformation dans le pipeline** (hacher, tokeniser, généraliser) **avant** silver → tags + **ABAC** sur silver/gold → identité du pipeline dans **`EXCEPT`** → **audit** et lineage. La transformation marche **pareil en batch et en streaming**.
- Streaming : filtres/masques sur MV/ST posés via `CREATE OR REFRESH` (clauses `MASK`, `WITH ROW FILTER`) ou l'API Python ; fonctions exécutées avec les droits du **propriétaire du pipeline** au refresh ; **pas de streaming** sur une table filtrée/masquée en **dedicated compute**.

> La purge des données personnelles est dans [06 — Purge RGPD](06-purge-rgpd.md), les techniques de pseudonymisation dans [04 — Anonymisation](04-anonymisation.md), la syntaxe ABAC dans [03 — ABAC](03-abac.md). Les governed tags (création, tag policies) sont dans [07 — Governed tags](../07-governance/03-governed-tags.md) et la découverte dans [07 — Découverte](../07-governance/04-decouverte.md).

## Data classification
### Ce qui est scanné
| Élément | Règle |
|---|---|
| Objets | Tables, **streaming tables**, **materialized views** par défaut ; **vues** en **Beta** (préversion *Data Classification View Scanning*) ; metric views exclues |
| Colonnes | Tous types sauf `VOID` |
| Périmètre | Catalogues activés ; tous les schémas présents et futurs (défaut) ou schémas sélectionnés |
| Fréquence | Incrémentale : « New tables and columns in a catalog are typically scanned within 24 hours of being created » ; scan complet déclenchable à la main (*Details*) |
| Technique | Reconnaissance de motifs, métadonnées et **LLM** (classification « agentique ») ; classifieurs personnalisés en **Beta** |
| Compute | **Serverless** (activé par défaut dans les workspaces UC) ; UI des résultats : SQL warehouse serverless |
| Coût | `system.billing.usage`, `billing_origin_product = 'DATA_CLASSIFICATION'` ; le scan initial coûte plus que les incrémentaux ; stockage des résultats non facturé |

### Activer
- Catalog Explorer → catalogue → onglet **Details** → **Data Classification** → **Enable** (choix des schémas). Plusieurs catalogues : page des résultats → **Configure** → **Enable**.
- Droit requis : **propriétaire** du catalogue ou **`MANAGE`** sur le catalogue.
- API REST : `/api/data-classification/v1/catalogs/<catalog>/config` (création, mise à jour, suppression ; supprimer la config arrête les scans sans retirer les tags déjà posés). API GA, configuration d'auto-tagging (`auto_tag_configs`) en **Public Preview**.

### Résultats et revue
```sql
-- Réservé par défaut aux account admins (contient des échantillons de valeurs)
SELECT * FROM system.data_classification.results
WHERE catalog_name = 'prod'
LIMIT 100;
```
- Accès : par défaut **account admins** ; un utilisateur à la fois account admin et metastore admin peut accorder l'accès. Partager seulement avec ceux qui doivent voir les résultats de tout le metastore.
- Workflow de revue (UI) : **Review** d'une classe → onglet *Detected Columns* (historique, échantillons) → onglet **User Access** (qui a lu la donnée, masquée ou non) → **Exclude** les faux positifs (retire le tag, empêche sa réapplication) → **New policy** pour créer une policy ABAC de masquage directement.

### Classes détectées
- Classes **globales** `class.*`, par exemple : `name`, `email_address`, `phone_number`, `street_address`, `date_of_birth`, `ip_address`, `iban_code`, `credit_card`, `passport`, `driver_license`, `health_data`, `location`, `geo_coordinates`, `secret`...
- Classes **régionales** (ex. `class.us_ssn`) et regroupements par cadre de conformité : PII, PCI DSS, **GDPR**, HIPAA, GLBA, etc.

## Tags class auto
### Auto-tagging
- **Désactivé par défaut**. On l'active **après** avoir vérifié que les détections d'une classe sont fiables.
- Niveau **metastore** : metastore admin avec `ASSIGN` sur le tag. Niveau **catalogue** : états *Default* (hérite du metastore), *Active*, *Inactive* ; le catalogue **prime** sur le metastore. Côté catalogue, il faut aussi `USE CATALOG` et `APPLY TAG` (à vérifier selon le cloud).
- Activation : les colonnes déjà détectées reçoivent leur tag au **prochain scan** (≤ 24 h) ; les détections suivantes sont taguées **immédiatement**.
- Désactiver l'auto-tagging arrête les nouveaux tags mais **ne retire pas** les existants.
- Les tags `class.*` sont des **system governed tags** : non modifiables ni supprimables comme définitions ; seuls les détenteurs d'`ASSIGN` les posent/retirent.
- Vues : pas de tags `class.*` sur les colonnes de vues par défaut (risque de conflit avec les policies existantes) ; possible si *ABAC on Views* est activé.

### Brancher l'ABAC
```sql
-- Une policy par usage, au niveau catalogue : tout email détecté (ou tagué à la main) est masqué
CREATE FUNCTION prod.sec.redact_email(e STRING) RETURNS STRING
RETURN concat('***@', split_part(e, '@', 2));

CREATE POLICY mask_detected_emails
ON CATALOG prod
COLUMN MASK prod.sec.redact_email
TO `account users`
EXCEPT `privacy_team`, `sp-silver-pipeline-appid`
FOR TABLES
MATCH COLUMNS has_tag('class.email_address') OR has_tag_value('pii', 'email') AS em
ON COLUMN em;

CREATE FUNCTION prod.sec.redact_any(v STRING) RETURNS STRING RETURN '***';
CREATE POLICY mask_detected_phones
ON CATALOG prod
COLUMN MASK prod.sec.redact_any
TO `account users` EXCEPT `privacy_team`, `sp-silver-pipeline-appid`
FOR TABLES
MATCH COLUMNS has_tag('class.phone_number') AS ph
ON COLUMN ph;
```
- Une nouvelle table créée la semaine prochaine par une autre équipe : scannée (≤ 24 h), taguée, **masquée automatiquement** sans action humaine.
- **Fenêtre d'exposition** : entre la création et le tag, la colonne n'est pas couverte par une policy basée sur `class.*`. D'où les contrôles **préventifs** ci-dessous (bronze isolé, transformation en amont, tag manuel dans le code du pipeline).

## ai mask texte libre
```sql
-- v1.0 (défaut) : labels libres, chaque entité remplacée par [MASKED]
SELECT ticket_id,
       ai_mask(body, array('person', 'email', 'phone', 'iban')) AS body_masked
FROM prod.bronze_pii.support_tickets;

-- v2.0 (Beta) : classifieurs, sortie VARIANT, placeholders [NAME], [EMAIL_ADDRESS]...
SELECT ticket_id,
       r:response::string     AS body_masked,
       r:error_message::string AS err
FROM (SELECT ticket_id,
             ai_mask(body, array('NAME', 'EMAIL_ADDRESS'), map('version', '2.0')) AS r
      FROM prod.bronze_pii.support_tickets);
```
| Point | v1.0 | v2.0 |
|---|---|---|
| Statut | **Public Preview** | **Beta** (préversion *Ai Mask V2* à activer) |
| Argument | `labels` : 1 à 20 descriptions libres (≤ 50 caractères) | `classifiers` : 90 disponibles, 18 par défaut (`NAME`, `EMAIL_ADDRESS`, `PHONE_NUMBER`, `US_SSN`, `IBAN_CODE`, `IP_ADDRESS`, `SECRET`...) |
| Sortie | `STRING`, entités → `[MASKED]` | `VARIANT` (`response`, `metadata`, `error_message`), entités → `[NAME]`, `[NAME_1]`... |
| Erreur par ligne | — | `response` NULL + `error_message`, la requête continue |

- Exigences : région supportant les AI Functions en batch ; **pas** sur DBSQL Classic ; **DBR 15.4 LTS+** (17.3 LTS deviendra requis, 18.2+ recommandé).
- **Non déterministe** (modèle IA) : vérifier sur un échantillon, filtrer les lignes en erreur (v2.0), ne pas s'en servir comme seule barrière.
- Coût et latence d'un appel de modèle par ligne : réserver au **texte libre** ; pour des formats connus (email, téléphone, IBAN), une **regex** est déterministe et gratuite.
- `ai_mask` **réécrit** le texte : à faire dans le pipeline (bronze → silver), pas dans un masque appliqué à chaque lecture.

## Transformer en silver
### Défense en profondeur
| # | Contrôle | Mécanisme UC / Databricks | Protège contre |
|---|---|---|---|
| 1 | Atterrissage isolé | Schéma/catalogue `bronze_pii` sans grant analyste, workspace binding | Lecture du brut |
| 2 | Transformation dans le pipeline | Hachage salé, tokenisation, généralisation, suppression, `ai_mask` | Propagation de la PII en aval |
| 3 | Tags + ABAC | Governed tags (manuels + `class.*`) et policies au catalogue | PII oubliée, tables futures |
| 4 | Exemption ciblée | Run-as du pipeline dans `EXCEPT` | MV/ST masquées pour toujours |
| 5 | Secrets | Sel/clé en secret scope, READ au seul SP | Fuite de clé |
| 6 | Audit | `system.access.audit`, lineage colonne, onglet *User Access* | Accès non conforme, propagation |

### Pipeline Lakeflow (SQL), batch et streaming
```sql
-- Silver streaming pseudonymisé : la PII n'atteint jamais silver
CREATE OR REFRESH STREAMING TABLE prod.silver.events
COMMENT 'Événements pseudonymisés'
AS SELECT sha2(concat(secret('pii-keys', 'hash_salt'), lower(user_email)), 256) AS user_key,
          date_trunc('HOUR', event_ts)                                       AS event_hour,
          left(zip, 2)                                                       AS dept,
          event_type
FROM STREAM prod.bronze_pii.events;

-- Silver avec masque et filtre déclarés dans la définition (MV ou ST)
CREATE OR REFRESH STREAMING TABLE prod.silver.customers (
  customer_id INT,
  email       STRING MASK prod.sec.redact_email COMMENT 'email masqué hors privacy',
  region      STRING
)
WITH ROW FILTER prod.sec.region_filter ON (region)
AS SELECT customer_id, email, region FROM STREAM prod.bronze_pii.customers;
```
- La même transformation est une **projection** de la requête : elle s'applique identiquement en **batch** (MV, `CREATE TABLE AS`) et en **streaming** (ST, `readStream`).
- Masques/filtres sur MV/ST de pipeline : ajoutés, modifiés ou supprimés **via `CREATE OR REFRESH`** (ou l'API Python), pas par `ALTER TABLE`.
- Au **refresh**, les fonctions de filtre/masque s'exécutent avec les droits du **propriétaire du pipeline** ; à la **lecture**, `session_user()` / `is_account_group_member()` sont évalués pour le lecteur.
- Le **stockage** d'une MV peut contenir des données amont (PII) absentes de la définition : ne pas exposer les fichiers sous-jacents.
- Tagger dans le code du pipeline (via `ALTER ... SET TAGS` dans un job post-déploiement, ou via la data classification) pour que les policies ABAC couvrent silver/gold.

```python
# Équivalent Python (pipeline Lakeflow) : transformation avant silver
from pyspark import pipelines as dp
from pyspark.sql import functions as F

@dp.table(name="prod.silver.events_py", comment="Événements pseudonymisés")
def events_py():
    salt = dbutils.secrets.get(scope="pii-keys", key="hash_salt")
    return (spark.readStream.table("prod.bronze_pii.events")
            .select(F.sha2(F.concat(F.lit(salt), F.lower("user_email")), 256).alias("user_key"),
                    F.date_trunc("hour", "event_ts").alias("event_hour"),
                    "event_type"))
```

### Points streaming
| Point | Ce que dit la doc |
|---|---|
| Masques/filtres sur MV/ST d'un pipeline | Via `CREATE OR REFRESH` (`MASK`, `WITH ROW FILTER`) ou l'API Python |
| Exécution au refresh | Droits du **propriétaire du pipeline** ; fonctions de contexte évaluées à la requête du lecteur |
| Pipeline lui-même | Compute **standard** (pas dedicated) |
| Dedicated compute | « Tables with row filters or column masks don't support streaming workloads on dedicated compute » ; seules les lectures **batch** de ST sont supportées |
| Policies ABAC au refresh | Évaluées pour le run-as : l'exempter (`EXCEPT`) s'il doit stocker le brut |
| `readStream` sur une table source masquée/filtrée (standard, serverless) | Non documenté clairement (à vérifier) → transformer en amont, ou lire avec l'identité exemptée |
| Automatic CDF sur une table avec policies | Échoue sauf principal exempté par ABAC |

### Audit
```sql
-- Qui a lu les tables PII ces 7 derniers jours
SELECT event_time, user_identity.email, action_name, request_params.full_name_arg
FROM system.access.audit
WHERE service_name = 'unityCatalog'
  AND action_name IN ('getTable', 'generateTemporaryTableCredential')
  AND request_params.full_name_arg LIKE 'prod.bronze_pii.%'
  AND event_date >= current_date() - INTERVAL 7 DAYS;

-- Où la PII se propage (lineage colonne)
SELECT source_table_full_name, source_column_name, target_table_full_name, target_column_name
FROM system.access.column_lineage
WHERE source_table_full_name = 'prod.bronze_pii.customers' AND source_column_name = 'email';
```
- Noms d'actions et colonnes exactes à confirmer sur la page des tables système d'audit (à vérifier). Voir [04 — Tables système](../04-monitoring-alerting/01-tables-systeme.md).

## Tableaux de comparaison / de décision
| Besoin | Solution |
|---|---|
| Détecter automatiquement les PII dans des tables créées chaque semaine | **Data classification** sur le catalogue |
| Masquer automatiquement ce qui est détecté, tables futures comprises | **Auto-tagging** (après revue) + **policy ABAC** sur `class.*` |
| Protection immédiate dès la première écriture | Bronze isolé + **transformation dans le pipeline** (+ tag manuel dans le code) |
| Noms et emails dans des tickets | **`ai_mask`** dans le pipeline (ou regex) |
| Clé de jointure stable en silver | Hachage salé / HMAC (sel en secret) |
| La MV silver contient des `***` | Run-as du pipeline dans `EXCEPT`, refresh |
| Savoir qui a lu une colonne détectée | Onglet *User Access* de la classification, `system.access.audit` |
| Suivre la propagation de la PII | Lineage colonne |

| | Data classification | Tag manuel | `ai_mask` | Transformation pipeline |
|---|---|---|---|---|
| Rôle | Détecter (colonnes structurées) | Déclarer | Détecter + masquer (texte libre) | Pseudonymiser / anonymiser |
| Délai | ≤ ~24 h | Immédiat | À l'exécution | À l'exécution |
| Modifie la donnée | Non | Non | Oui (sortie) | Oui |
| Couvre les tables futures | Oui | Non | Non | Non (par pipeline) |

## Pièges d'examen
- **Compter sur la data classification pour une protection immédiate** : scan sous ~24 h et auto-tagging désactivé par défaut.
- **Oublier d'activer l'auto-tagging** : les détections restent dans les résultats, aucune policy `class.*` ne se déclenche.
- **`ai_mask` sur des colonnes structurées** (email, téléphone) : coûteux et non déterministe ; regex ou hachage.
- **`ai_mask` comme column mask** : il s'utilise pour transformer le texte dans le pipeline.
- **Masquer seulement en gold** : la PII circule en silver ; transformer **avant** silver.
- **Policy ABAC qui vise le run-as du pipeline** : MV/ST masquées pour toujours.
- **Streaming sur une table masquée en dedicated compute** : non supporté.
- **`ALTER TABLE ... SET MASK` sur une ST de pipeline** : passer par `CREATE OR REFRESH`.
- **Donner l'accès à `system.data_classification.results` à tous** : la table contient des échantillons de valeurs sensibles.

## Questions flash
1. Quels objets la data classification scanne-t-elle par défaut ?
<details><summary>Réponse</summary>

Tables, streaming tables et materialized views ; les vues en Beta ; pas les metric views.
</details>

2. Sous quel délai une nouvelle table est-elle classée ?
<details><summary>Réponse</summary>

En général **sous 24 heures** (scan incrémental).
</details>

3. Qui peut activer la data classification sur un catalogue ?
<details><summary>Réponse</summary>

Le **propriétaire** du catalogue ou un détenteur de **`MANAGE`** ; serverless requis.
</details>

4. Où sont stockés les résultats et qui y accède par défaut ?
<details><summary>Réponse</summary>

`system.data_classification.results` ; **account admins** par défaut (contient des échantillons).
</details>

5. L'auto-tagging est-il actif par défaut ?
<details><summary>Réponse</summary>

**Non** : on l'active par classe après revue, au niveau metastore ou catalogue (le catalogue prime).
</details>

6. Que fait `ai_mask(body, array('person','email'))` ?
<details><summary>Réponse</summary>

Remplace les noms et emails détectés par `[MASKED]` (v1.0, Public Preview) ; résultat non déterministe.
</details>

7. Comment poser un column mask sur une streaming table de pipeline ?
<details><summary>Réponse</summary>

Dans la définition `CREATE OR REFRESH STREAMING TABLE` (clause `MASK` sur la colonne, `WITH ROW FILTER` pour un filtre) ou via l'API Python.
</details>

8. Avec quels droits s'exécute un masque pendant le refresh d'une MV ?
<details><summary>Réponse</summary>

Ceux du **propriétaire du pipeline** ; les fonctions de contexte sont évaluées pour le lecteur au moment de sa requête.
</details>

9. Peut-on lire en streaming une table avec filtre/masque depuis du dedicated compute ?
<details><summary>Réponse</summary>

**Non** : les workloads streaming ne sont pas supportés sur ces tables en dedicated compute.
</details>

10. Quelle facturation apparaît pour la data classification ?
<details><summary>Réponse</summary>

`billing_origin_product = 'DATA_CLASSIFICATION'` dans `system.billing.usage`.
</details>

## Sources
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-classification — objets scannés, activation, 24 h, résultats, auto-tagging, revue, facturation
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-classification-tags — classes globales, régionales, cadres de conformité
- https://docs.databricks.com/api/workspace/dataclassification — API de configuration (auto-tagging en Public Preview)
- https://www.databricks.com/blog/abac-row-filtering-and-column-masking-policies-governed-tags-and-data-classification-are-now — GA du 13 mai 2026, classification par motifs, métadonnées et LLM
- https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_mask — v1.0 / v2.0, statuts, exigences, sorties
- https://docs.databricks.com/aws/en/ldp/unity-catalog — masques/filtres sur MV/ST, droits du propriétaire au refresh, stockage des MV, compute standard
- https://docs.databricks.com/aws/en/ldp/developer/ldp-sql-ref-create-streaming-table — clauses `MASK` et `WITH ROW FILTER`
- https://docs.databricks.com/aws/en/compute/single-user-fgac — pas de streaming sur tables filtrées/masquées en dedicated
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/requirements — MV/ST et `EXCEPT`
- https://docs.databricks.com/aws/en/admin/governed-tags/ — system governed tags `class.*`
