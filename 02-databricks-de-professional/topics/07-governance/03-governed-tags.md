# Governed tags et system tags — Databricks DE Professional
> Fiche détaillée du sujet « Governed tags » de la mind map de [07 — Data Governance](../07-governance.md). Section(s) du guide officiel : **Section 7 — Data Governance** (tags as mechanisms for adding metadata to securable objects ; lien avec **Section 6 — Data Security and Compliance** pour ABAC).

## L'essentiel en 5 lignes
- **Principe** : un governed tag est un tag dont la **définition est contrôlée** au niveau du compte : valeurs autorisées et qui peut l'assigner.
- Trois permissions sur le tag : **`CREATE`** (compte), **`MANAGE`** (modifier, supprimer), **`ASSIGN`** (poser) ; account et workspace admins créent par défaut.
- Poser un governed tag = `APPLY TAG` sur l'objet (+ 2 `USE`) **et** `ASSIGN` sur le tag ; la valeur doit appartenir à la policy.
- Seuls les governed tags (et system tags) pilotent **ABAC**. Limites : **1 000** par compte, **500** valeurs par tag. **GA** depuis avril 2026.
- **System tags**, non modifiables : `system.certification_status` (`certified` / `deprecated`), `class.*` (Data Classification), `system.general_domain`.

## Un tag défini au niveau du compte
### Ce que « gouverné » change

| | Tag simple | Governed tag | System tag |
|---|---|---|---|
| Défini par | Personne (clé libre) | Principal avec **`CREATE`** au niveau compte | **Databricks** |
| Portée de la définition | Aucune | **Compte** : tous les workspaces et metastores | Compte |
| Valeurs | Libres | Liste de la **tag policy** (ou clé seule) | Fixées par Databricks |
| Poser sur un objet | `APPLY TAG` | `APPLY TAG` + **`ASSIGN`** | `APPLY TAG` + `ASSIGN` |
| Icône | Aucune | **Cadenas**, rubrique *Governed* du menu | **Clé à molette** (bascule *Include system tags*) |
| Utilisé par ABAC | **Non** | **Oui** | **Oui** |
| Propagation par lineage (Beta) | Non | Oui (si activée) | Oui |

- Objets taguables avec un governed tag : securables UC (catalogs, schemas, tables, colonnes, volumes…) et objets workspace (**apps, dashboards, Genie Agents, notebooks**). **Pas** les SQL warehouses, clusters ni **jobs** (mécanisme de tags séparé).
- **Statut : GA.** Notes de version du **2 avril 2026** : « Governed tags are generally available ». Le blog Databricks du **13 mai 2026** a annoncé ensemble la GA des governed tags, des politiques ABAC (row filters, column masks) et de Data Classification.
- Limites : **1 000** governed tags par compte, **500** valeurs autorisées par tag.
- Visibilité de l'usage : account admins et metastore admins voient l'usage des governed tags sur la page *Data* de **Governance Hub**.
- Table système **`system.tags.governed_tags`** (Beta) : une ligne par governed tag du compte (créé par un client ou système), colonnes `account_id`, `id`, `tag_key`, `deleted_at`, `change_time` ; filtrer `deleted_at IS NULL` pour les tags actifs.

### Créer
```sql
CREATE GOVERNED TAG isPii;                                         -- clé seule
CREATE GOVERNED TAG sensitivity_level VALUES ('low', 'medium', 'high');
CREATE GOVERNED TAG pii
  DESCRIPTION 'Type de donnée personnelle contenue'
  VALUES ('ssn', 'ccn', 'dob', 'email');
DESCRIBE GOVERNED TAG pii;              -- [AS JSON]
SHOW GOVERNED TAGS LIKE 'pii*';         -- Tag Key, Id, Description, Values, Create Time, Update Time
```
- Syntaxe : `CREATE GOVERNED TAG tag_key [ DESCRIPTION description ] [ VALUES ( value_name [, ...] ) ]` ; **Databricks SQL et DBR 18.1+**, Unity Catalog uniquement.
- `VALUES` **omis ou vide** → le governed tag n'accepte que des assignations **clé seule**.
- Clé **unique dans le compte**, **sensible à la casse** ; clé existante → erreur **`ALREADY_EXISTS`**.
- Clés et valeurs : **≤ 256** caractères, UTF-8, sans `* . / < > % & ? \ =` ni caractères de contrôle, sans espace en début ou fin. Valeurs sensibles à la casse.
- UI : *Catalog* → bouton **Govern** (bouclier) → **Governed Tags** → **Create governed tag** → clé, description (optionnelle), valeurs autorisées (optionnelles) → **Create**.
- Les 5 instructions SQL (`CREATE`, `ALTER`, `DROP`, `DESCRIBE`, `SHOW`) sont documentées depuis le **13 avril 2026**.

### Clé déjà utilisée, suppression
- Créer un governed tag sur une clé **déjà posée** sur des objets : ces assignations deviennent **gouvernées** automatiquement. Les valeurs **hors policy** restent sur les objets mais **ne peuvent pas être réassignées** avec cette même valeur.
- **Supprimer** un governed tag (`DROP GOVERNED TAG isPii;`, droit `MANAGE`) : les tags **restent** sur les objets mais deviennent **non gouvernés** ; quiconque peut taguer peut alors les modifier.
- Si le tag est référencé par une **politique ABAC**, les requêtes dans le périmètre de la politique échouent avec **`INVALID_PARAMETER_VALUE.UC_ABAC_UNKNOWN_TAG_POLICY`** : vérifier les politiques **avant** de supprimer.

## Les valeurs autorisées (tag policy)
- Jusqu'à **500** valeurs par governed tag. « Only these values can be assigned to this tag key. »
- Pas d'option « valeur libre » documentée : soit une liste, soit clé seule.
- Modifier (droit **`MANAGE`** sur le tag) :
```sql
ALTER GOVERNED TAG sensitivity_level SET VALUES ('public', 'internal', 'restricted');  -- remplace TOUTE la liste
ALTER GOVERNED TAG isPii SET VALUES ();                                                 -- devient clé seule
ALTER GOVERNED TAG pii SET DESCRIPTION 'PII : ssn, ccn, dob, email';
```
- **`SET VALUES` est déclaratif** : la liste fournie **remplace entièrement** l'ancienne ; une valeur oubliée est retirée de la policy.
- `ALTER GOVERNED TAG` ne documente que `SET DESCRIPTION` et `SET VALUES` (pas d'`ADD VALUES`).
- En UI : crayon pour la description, **Add value**, ou case à cocher + **Remove value**.
- Erreur classique : assigner `sensitivity = HIGH` alors que la policy contient `high` (valeurs sensibles à la casse) → refus.

## Permissions : CREATE, MANAGE, ASSIGN
### Les 3 permissions de governed tag

| Permission | Permet | Portée |
|---|---|---|
| **`CREATE`** | Créer de nouveaux governed tags | **Compte** seulement |
| **`MANAGE`** | Modifier, supprimer, gérer les permissions d'un governed tag ; régler sa propagation | Compte ou un tag |
| **`ASSIGN`** | Assigner le governed tag à des objets UC | Compte ou un tag |

### Défauts
- **Account admins** : `CREATE`, `MANAGE` et `ASSIGN` au niveau compte.
- **Workspace admins** : `CREATE` par défaut ; un account admin peut le leur retirer avec le réglage **`disable-governed-tag-create`**.
- Créer un governed tag donne automatiquement **`MANAGE`** sur ce tag à son créateur.
- Permissions au niveau compte = sur **tous** les governed tags ; sur un tag = ce tag seulement.
- System tags : **même avec `MANAGE`**, on ne peut ni les modifier ni les supprimer ; on contrôle seulement qui a `ASSIGN`.
- Propagation des changements de permission : **jusqu'à ~30 s** ou plus.

### Accorder
- Niveau compte : *Catalog → Govern → Governed Tags → onglet **Account Permissions** → Grant permissions* (il faut `MANAGE` au niveau compte).
- Sur un tag : *Governed Tags → le tag → onglet **Permissions** → Grant permissions* (il faut `MANAGE` sur le tag).
- Ces permissions se gèrent **sur le governed tag** (objet de compte), pas sur le securable tagué. La doc ne décrit que l'**UI** : aucune syntaxe SQL `GRANT ... ON GOVERNED TAG` n'est documentée.

### Assigner
```sql
-- Le steward a : USE CATALOG, USE SCHEMA, APPLY TAG sur la table, ASSIGN sur 'pii'
ALTER TABLE prod.crm.contacts ALTER COLUMN email SET TAGS ('pii' = 'email');
SET TAG ON COLUMN prod.crm.contacts.ssn pii = ssn;
SET TAG ON TABLE prod.gold.orders `system.certification_status` = `certified`;
```

| Situation | Résultat |
|---|---|
| `APPLY TAG` + 2 `USE`, tag simple `team = crm` | OK |
| `APPLY TAG` + 2 `USE`, governed tag `pii`, pas d'`ASSIGN` | **Refusé** |
| `ASSIGN` sur `pii`, pas d'`APPLY TAG` sur l'objet ni propriété | **Refusé** |
| Propriétaire de l'objet, sans `ASSIGN` sur le governed tag | **Refusé** (`ASSIGN` reste exigé) |
| Valeur hors liste (`pii = phone`) | **Refusé** |
| `MANAGE` sur le catalog sans `ASSIGN` | **Refusé** : `MANAGE` UC ne remplace pas `ASSIGN` |

## Le governed tag, attribut lu par ABAC
- **Angle de cette fiche** : le governed tag est l'**attribut** que lisent les politiques ABAC ; le tag doit exister, porter la bonne valeur et être assigné aux bons objets.
- **Résumé de l'autre angle** : une politique ABAC (`CREATE POLICY ... ROW FILTER` / `COLUMN MASK` ... `MATCH COLUMNS has_tag_value('pii', 'email')`) attachée à un catalog ou schema s'applique automatiquement à toute colonne ou table portant le governed tag ; l'héritage des tags de catalog/schema joue pendant l'évaluation. Détails, syntaxe et UDF : [06/03 — ABAC](../06-security-compliance/03-abac.md).
- DENY policies (Beta, DBR 18 LTS+) : la clause `WHEN` teste des **governed tags** (`has_tag`, `has_tag_value`) pour refuser `MANAGE ACCESS CONTROL` ([05 — Héritage](05-heritage.md)).
- Conséquences opérationnelles :
  - Un tag **simple** `pii` ne déclenche **aucun** masque : il faut le governed tag.
  - **Propagation** asynchrone (Beta) : une politique ABAC sur un tag propagé ne s'applique qu'une fois le tag apparu.
  - Retirer `ASSIGN` à une équipe n'enlève pas les tags déjà posés.

## Certification et autres system tags
### Le system tag `system.certification_status`

| Valeur | Sens | Icône |
|---|---|---|
| `certified` | L'actif « has met internal standards for accuracy, completeness, and trust » | **Coche** (bleue) |
| `deprecated` | Obsolète, peu fiable, à ne plus utiliser dans de nouveaux workflows | Icône **d'interdiction** (restricted) |
| *None* (UI) | Retire le statut | — |

```sql
SET TAG ON TABLE main.sales.transactions `system.certification_status` = `certified`;
SET TAG ON TABLE main.sales.old_summary  `system.certification_status` = `deprecated`;
UNSET TAG ON TABLE main.sales.old_summary `system.certification_status`;
```
- Objets : catalogs, schemas, tables, vues, **metric views**, volumes, fonctions, registered models, **dashboards, Genie Agents, Databricks Apps, notebooks, Pages**.
- UI : menu kebab de l'objet → **Assign certification** → *Certified* / *Deprecated* / *None* → **Save**.
- Permissions : **`ASSIGN`** sur `system.certification_status` + (propriétaire, ou `APPLY TAG` + `USE SCHEMA` + `USE CATALOG`) ; pour une Page, droits de curateur du domaine.
- Effets : badge à côté du nom dans Catalog Explorer, notebooks et SQL editor ; influence le **classement dans la recherche** ; aide **Genie** à privilégier les actifs certifiés.
- Recherche : `certificationStatus:certified`, `type:table certificationStatus:certified`, `certificationStatus:deprecated`, ou menu *Certification status*. Délai : « a few minutes ».
- Pas de tag « raison de la dépréciation » : l'expliquer dans le **commentaire** ([01](01-commentaires.md)).

### Autres system tags

| Clé / préfixe | Posé par | Usage |
|---|---|---|
| `class.*` (ex. `class.email_address`, `class.us_ssn`, `class.credit_card`) | **Data Classification** (agent, serverless) | Colonnes sensibles détectées ; base de masques ABAC |
| `system.general_domain` | Databricks | Domaine par défaut *General* du compte (Discover) |
| `ai.*` (ex. `ai.model_creator`, `ai.model_family`) | Databricks | Modèles de fondation de `system.ai` ; utilisables par des GRANT policies ABAC |
| `sap.PersonalData.*` | Synchro SAP Business Data Cloud | Données personnelles côté SAP |

- Préfixes réservés : **`system.`**, **`class.`**, **`sap.`**, **`ai.`**.
- Data Classification : activée par **catalog** (propriétaire ou `MANAGE`), auto-tagging avec `USE CATALOG` + `APPLY TAG` + `ASSIGN` ; tags appliqués au scan suivant (sous 24 h) ; résultats dans `system.data_classification.results` (account admins par défaut). Détails : [06/05 — Pipeline PII](../06-security-compliance/05-pipeline-pii.md) (classification, auto-tagging, masquage) et [06/04 — Anonymisation](../06-security-compliance/04-anonymisation.md).

### Domaines : un usage des governed tags
- « Domains are an organization layer that groups data products and assets **by governed tags** » : pour ajouter un actif au domaine *Marketing*, on lui pose le governed tag `Marketing` ; sous-domaine = `Finance/Tax`.
- Un tag de domaine sur un catalog ou un schema est hérité par ses tables.
- Gestion : `MANAGE DISCOVER` (compte) ou `MANAGE DOMAIN` (un domaine). Voir [04 — Découverte](04-decouverte.md).

## Automatiser l'assignation et la propagation (approfondissement)

| Fonction | Statut | En bref |
|---|---|---|
| **Automate governed tag assignment** | **Beta** | Règles qui posent des governed tags : certifier, déprécier, rollup de sensibilité |
| **Tag propagation** | **Beta** (activée dans *Previews*) | Copie les governed tags vers les tables **dérivées** via le lineage |
| **Custom classifiers** | **Beta** | Classifieurs personnalisés pour Data Classification |

**Automate governed tag assignment**
- Règles sur tables, colonnes ou volumes : usage, âge, owner, description, tags, lineage, santé d'anomalies.
- Droits : `USE CATALOG` + `USE SCHEMA` + `APPLY TAG` + `MANAGE` sur le catalog + `ASSIGN`.
- Limites : **500** cibles max par run, **5** governed tags max par automation, **un** catalog et **un** type d'actif.
- Modes : *Pending review* (dry run) ou *Enabled* ; résultats récurrents sous 24 h.

**Tag propagation**
- Copie les governed tags (system tags inclus) le long du lineage ; désactivée par défaut, réglée tag par tag avec `MANAGE`.
- `ASSIGN` non requis : c'est une opération système.
- Tables seulement (ni volumes, ni ST/MV de pipelines) ; serverless ou DBR 19+.
- Asynchrone ; les tags propagés comptent dans la limite de 50 tags par objet.

## Tableaux de décision

| Besoin | Réponse |
|---|---|
| Imposer `sensitivity` ∈ {public, internal, restricted} | Governed tag avec 3 valeurs autorisées |
| Empêcher n'importe qui de poser `pii` | Governed tag + `ASSIGN` réservé aux stewards |
| Masquer toutes les colonnes `pii = email` du catalog | Governed tag + politique ABAC ([06/03](../06-security-compliance/03-abac.md)) |
| Signaler la table de référence / l'ancienne table | `system.certification_status` = `certified` / `deprecated` |
| Déprécier automatiquement les tables non lues depuis 30 jours | Automate governed tag assignment (Beta) |
| Recopier `pii` sur les tables dérivées | Tag propagation (Beta) |
| Permettre aux workspace admins de ne plus créer de governed tags | Réglage `disable-governed-tag-create` |
| Lister les governed tags du compte | `SHOW GOVERNED TAGS` ou `system.tags.governed_tags` |

| Opération sur la définition | Permission | SQL |
|---|---|---|
| Créer | `CREATE` (compte) | `CREATE GOVERNED TAG` |
| Changer valeurs / description | `MANAGE` | `ALTER GOVERNED TAG ... SET VALUES / SET DESCRIPTION` |
| Supprimer | `MANAGE` | `DROP GOVERNED TAG` |
| Donner `ASSIGN` à un groupe | `MANAGE` | UI *Permissions* |
| Assigner à un objet | `ASSIGN` + `APPLY TAG` | `SET TAG ON` / `ALTER ... SET TAGS` |

## Pièges d'examen
- **« `APPLY TAG` suffit pour poser `pii` »** si `pii` est gouverné : il faut **`ASSIGN`** en plus.
- **« Le propriétaire de la table n'a pas besoin d'`ASSIGN` »** : la propriété remplace `APPLY TAG`, pas `ASSIGN`.
- **`MANAGE` sur le catalog** pour poser un governed tag : ne remplace pas `ASSIGN`.
- **Piloter ABAC avec des tags simples** : ignorés.
- **Supprimer un governed tag efface les tags des objets** : non, ils deviennent non gouvernés ; et les politiques ABAC qui le référencent cassent.
- **`SET VALUES` ajoute une valeur** : non, il **remplace** toute la liste.
- **Certifier par un commentaire « CERTIFIED »** ou une `TBLPROPERTIES` : la réponse est `system.certification_status`.
- **Modifier `system.certification_status` avec `MANAGE`** : impossible, system tag non modifiable.
- **Mettre un governed tag sur un job** : non supporté.
- **Utiliser les commentaires IA pour trouver les PII** : c'est Data Classification (`class.*`).

## Questions flash
1. Combien de governed tags par compte ? De valeurs autorisées par tag ?
<details><summary>Réponse</summary>

**1 000** governed tags par compte, **500** valeurs autorisées par tag.
</details>

2. Qui peut créer un governed tag par défaut ?
<details><summary>Réponse</summary>

Les principaux ayant **`CREATE`** au niveau compte : **account admins** et **workspace admins** par défaut (révocable pour ces derniers via `disable-governed-tag-create`).
</details>

3. Quelles permissions pour assigner un governed tag `pii` à une colonne ?
<details><summary>Réponse</summary>

`ASSIGN` sur le governed tag `pii` + `APPLY TAG` sur la table (ou propriété) + `USE CATALOG` + `USE SCHEMA`.
</details>

4. Que fait `ALTER GOVERNED TAG s SET VALUES ('a')` si la liste était `('a','b')` ?
<details><summary>Réponse</summary>

Elle **remplace** la liste : seule `a` reste autorisée (`SET VALUES` est déclaratif).
</details>

5. On crée un governed tag `domain` alors que 300 tables portent déjà `domain` en tag libre. Que se passe-t-il ?
<details><summary>Réponse</summary>

Les assignations existantes deviennent **gouvernées** ; les valeurs hors policy restent mais ne peuvent plus être réassignées.
</details>

6. Et si on supprime ensuite ce governed tag ?
<details><summary>Réponse</summary>

Les tags restent sur les objets, **non gouvernés** ; une politique ABAC qui le référence fait échouer les requêtes (`UC_ABAC_UNKNOWN_TAG_POLICY`).
</details>

7. Quelle instruction certifie une table ?
<details><summary>Réponse</summary>

``SET TAG ON TABLE t `system.certification_status` = `certified`;`` (avec `ASSIGN` sur ce system tag).
</details>

8. Quel filtre de recherche liste les tables certifiées ?
<details><summary>Réponse</summary>

`type:table certificationStatus:certified` (mise à jour en quelques minutes).
</details>

9. Quelle version de DBR pour `CREATE GOVERNED TAG` ?
<details><summary>Réponse</summary>

**DBR 18.1+** (ou Databricks SQL).
</details>

10. La tag propagation exige-t-elle `ASSIGN` de l'utilisateur qui exécute la requête ?
<details><summary>Réponse</summary>

Non : c'est une opération système ; il faut `MANAGE` sur le tag pour l'activer. Fonction en Beta, governed tags seulement.
</details>

## Points non confirmés
- Objets déjà tagués avec une valeur retirée par `SET VALUES` : la doc ne dit pas ce qu'ils deviennent. Par analogie avec la création sur une clé existante, la valeur resterait sans pouvoir être réassignée.

## Sources
- https://docs.databricks.com/aws/en/admin/governed-tags/ — définition, limites 1 000 / 500 / 256, caractères interdits, system tags et préfixes réservés, objets non supportés (jobs, compute), Governance Hub
- https://docs.databricks.com/aws/en/admin/governed-tags/manage-governed-tags — création UI et SQL, clé existante, valeurs hors policy, `SET VALUES` déclaratif, suppression et erreur ABAC
- https://docs.databricks.com/aws/en/admin/governed-tags/manage-permissions — `CREATE` / `MANAGE` / `ASSIGN`, défauts, `disable-governed-tag-create`, délai ~30 s
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-create-governed-tag — syntaxe, DBR 18.1+, `VALUES` vide = clé seule, `ALREADY_EXISTS`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-ddl-alter-governed-tag — `SET DESCRIPTION`, `SET VALUES`
- https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-aux-show-governed-tags — `SHOW GOVERNED TAGS [LIKE]`, colonnes
- https://docs.databricks.com/aws/en/admin/system-tables/governed-tags — `system.tags.governed_tags` (Beta)
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/certify-deprecate-data — `system.certification_status`, objets, permissions, recherche `certificationStatus:`
- https://docs.databricks.com/aws/en/admin/governed-tags/automate-tag-assignment — automatisation Beta, limites 500 / 5
- https://docs.databricks.com/aws/en/admin/governed-tags/tag-propagation — propagation Beta
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-classification — `class.*`, permissions, `system.data_classification.results`
- https://docs.databricks.com/aws/en/uc-semantics/domains — domaines groupés par governed tags
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/deny-policies — clause `WHEN` sur governed tags
- https://docs.databricks.com/aws/en/release-notes/product/2026/april — governed tags GA (2 avril 2026), SQL governed tags (13 avril 2026)
- https://www.databricks.com/blog/abac-row-filtering-and-column-masking-policies-governed-tags-and-data-classification-are-now — annonce GA commune ABAC, governed tags, Data Classification (13 mai 2026)
