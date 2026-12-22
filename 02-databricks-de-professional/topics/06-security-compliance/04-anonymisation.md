# Anonymisation et pseudonymisation — Databricks DE Professional
> Fiche détaillée du sujet « Anonymisation » de la mind map de [06 — Security & Compliance](../06-security-compliance.md). Section(s) du guide officiel : **Section 6 — Ensuring Data Security and Compliance**, objectif « Apply anonymization and pseudonymization methods -- such as hashing, tokenization, suppression, and generalization -- to confidential data (e.g., using column masks and related Unity Catalog features) ».

## L'essentiel en 5 lignes
- **Principe : pseudonymiser garde un moyen de ré-identifier (sel, clé, vault), donc la donnée reste personnelle ; anonymiser supprime ce moyen.**
- Pseudonymisation : hachage salé ou HMAC, tokenisation, chiffrement. Le RGPD s'applique toujours, droit à l'effacement compris.
- Anonymisation : supprimer et généraliser identifiants et quasi-identifiants jusqu'à la k-anonymity ; la donnée sort alors du RGPD.
- Hachage sans sel d'un email ou d'un téléphone : retrouvable par dictionnaire. Le sel ou la clé vit dans un secret scope.
- Column mask ou policy ABAC = contrôle d'accès, pas anonymisation : la donnée stockée reste en clair. Pour anonymiser, transformer dans le pipeline.

## Panorama des techniques

| Technique | Exemple SQL | Réversible ? | Joignable ? | Statut RGPD | Implémentation UC typique |
|---|---|---|---|---|---|
| **Hachage salé / HMAC** | `sha2(concat(secret('pii-keys','hash_salt'), email), 256)` ; `hex(hmac(key, email))` | Non (sauf force brute si pas de sel) | **Oui** (déterministe) | Pseudonymisation | Colonne calculée par le pipeline bronze → silver ; sel dans un secret scope |
| **Tokenisation** | Vault `email ↔ uuid()` | **Oui**, via le vault | Oui (token) | Pseudonymisation | Vault dans un schéma isolé ; détokenisation par UDF ou jointure réservée |
| **Chiffrement** | `base64(aes_encrypt(email, secret('pii-keys','aes_key')))` | **Oui**, avec la clé | Selon le mode | Pseudonymisation | Clé dans un secret ; supprimer la clé = *crypto-shredding* |
| **Suppression / redaction** | `NULL`, `'***'`, `mask(phone)`, `regexp_replace(...)`, colonne non sélectionnée | Non | Non | Anonymisation (si plus aucun quasi-identifiant) | Colonne absente de silver/gold, ou column mask |
| **Généralisation** | `date_trunc('MONTH', dob)`, `floor(age/10)*10`, `left(zip, 2)` | Non | Par tranche | Anonymisation (si k-anonymity atteinte) | Colonne transformée en gold, ou masque qui renvoie la tranche |
| **Masquage dynamique** | Column mask / policy ABAC | Selon l'utilisateur | Selon l'utilisateur | **Contrôle d'accès** | La donnée stockée reste en clair |

## Hachage salé ou HMAC : une clé stable mais non réversible
### Fonctions disponibles

| Fonction | Sortie | Disponibilité | Usage |
|---|---|---|---|
| `sha2(expr, bitLength)` | Hex `STRING` ; `bitLength` ∈ 224, 256, 384, 512 (0 = 256) | Toutes versions courantes | Hachage avec sel concaténé |
| `hmac(key, message [, algo])` | `BINARY` (à passer dans `hex`/`base64`) ; défaut `SHA-256` (aussi SHA-224/384/512, SHA-1, MD5) | **DBSQL, DBR 19+** | Construction standard « hachage à clé » |
| `md5(expr)`, `sha1(expr)` | Hex | — | À éviter pour de la PII (faibles, et souvent sans sel) |
| `xxhash64(...)`, `hash(...)` | Entier | — | Répartition / bucketing, **pas** de la sécurité |

```sql
-- Hachage salé : sel global secret, identique pour toutes les lignes (sinon pas de jointure)
SELECT sha2(concat(secret('pii-keys', 'hash_salt'), lower(trim(email))), 256) AS email_key
FROM prod.bronze_pii.customers;

-- HMAC (DBSQL / DBR 19+) : la clé est un BINARY
SELECT hex(hmac(unhex(secret('pii-keys', 'hmac_key_hex')), lower(trim(email)))) AS email_key
FROM prod.bronze_pii.customers;
```

### Règles de conception
- **Normaliser avant de hacher** (`lower(trim(...))`, format E.164 pour un téléphone) : sinon `Ana@x.com` et `ana@x.com` donnent deux clés.
- **Un sel global secret** (aussi appelé *pepper*) rend la clé **déterministe** donc **joignable** entre tables et entre runs, mais non recalculable sans le sel. Un **sel aléatoire par ligne** casse la jointure (utile seulement pour stocker des mots de passe).
- HMAC = la forme standard d'un hachage à clé ; `sha2(concat(sel, valeur))` en est l'équivalent pratique quand `hmac()` n'est pas disponible (DBR < 19).
- **Rotation du sel** : toutes les clés changent → recalcul de toutes les tables et rupture des jointures historiques. À planifier (table de versions de sel).
- Le sel vit dans un **secret scope** avec READ pour le seul SP du pipeline ([02 — ACL workspace](02-acl-workspace.md)) ; jamais dans le code, le bundle ou Git.
- Statut : c'est de la **pseudonymisation** : le détenteur du sel peut recalculer la clé de n'importe quelle personne connue.

```sql
-- Démonstration de la faiblesse du hachage sans sel : un dictionnaire suffit
WITH dict AS (SELECT explode(array('ana@x.com', 'bob@y.com')) AS candidate)
SELECT d.candidate
FROM dict d JOIN prod.silver.events e ON sha2(d.candidate, 256) = e.email_sha_unsalted;
```

## Tokenisation : un jeton et une table de correspondance (vault)
### Principe
- Remplacer la valeur par un **token aléatoire** (`uuid()`), sans lien mathématique avec elle ; la correspondance vit dans un **vault** (table Delta) dans un **schéma isolé**, lisible seulement par le SP de tokenisation et l'équipe privacy.
- **Réversible** (détokenisation via le vault) → pseudonymisation.
- Avantage sur le hachage : pas d'attaque par dictionnaire possible sans le vault ; **effacement RGPD** simple : supprimer la ligne du vault rend le token **non rattachable** (si aucun autre quasi-identifiant ne subsiste).

```sql
-- 1. Alimenter le vault (incrémental, idempotent)
MERGE INTO prod.pii_vault.email_tokens v
USING (SELECT DISTINCT lower(trim(email)) AS email FROM prod.bronze_pii.customers) s
ON v.email = s.email
WHEN NOT MATCHED THEN INSERT (email, token, created_at) VALUES (s.email, uuid(), current_timestamp());

-- 2. Remplacer la valeur par le token en silver
CREATE OR REPLACE TABLE prod.silver.customers AS
SELECT t.token AS customer_token,
       date_trunc('MONTH', c.birth_date) AS birth_month,
       left(c.zip, 2)                    AS zip2,
       c.country, c.segment
FROM prod.bronze_pii.customers c
JOIN prod.pii_vault.email_tokens t ON lower(trim(c.email)) = t.email;
```

### Détokenisation contrôlée
```sql
-- UDF de détokenisation : droits du définisseur, donc lit le vault même si l'appelant ne le peut pas
CREATE FUNCTION prod.pii_vault.detokenize(tok STRING) RETURNS STRING
RETURN (SELECT email FROM prod.pii_vault.email_tokens WHERE token = tok);

GRANT EXECUTE ON FUNCTION prod.pii_vault.detokenize TO `privacy_team`;
-- Aucun grant sur le schéma pii_vault pour les analystes
```
- Seuls ceux qui ont `EXECUTE` sur l'UDF détokenisent ; les autres manipulent des tokens.
- Variante : column mask qui renvoie le token pour tous, sauf `is_account_group_member('privacy_team')`.
- Le vault est la donnée la plus sensible du lakehouse : catalogue/schéma isolé, workspace binding, audit (`system.access.audit`).

## Suppression : ne pas propager l'attribut
- **Supprimer** = ne pas propager l'attribut : colonne absente du `SELECT` silver/gold, `NULL`, constante (`'***'`), ou redaction partielle.
- Pour du **texte libre** (notes, tickets) : regex pour les formats connus, ou `ai_mask` (IA, Public Preview), voir [05 — Pipeline PII](05-pipeline-pii.md).
- **Suppression de lignes** : retirer les individus dont la combinaison de quasi-identifiants est trop rare (outliers) pour atteindre la k-anonymity.

```sql
SELECT mask(phone)                              AS phone_masked,   -- '+33612345678' -> '+nnnnnnnnnnn'
       mask(email, 'X', 'x', '9', '*')          AS email_masked,   -- 'ana@x.com' -> 'xxx*x*xxx'
       concat('***@', split_part(email, '@', 2)) AS email_domain,
       regexp_replace(notes, '[\\w.]+@[\\w.]+|\\+?[0-9]{9,}', '[REDACTED]') AS notes_redacted
FROM prod.bronze_pii.customers;
```
- `mask(str [, upperChar [, lowerChar [, digitChar [, otherChar]]]])` : DBSQL et **DBR 12.2 LTS+** ; défauts `X`, `x`, `n`, `otherChar = NULL` (autres caractères **inchangés**). `mask('Ab-12')` → `Xx-nn`. Chaque remplaçant = **un seul** caractère (sinon `DATATYPE_MISMATCH.INPUT_SIZE_NOT_ONE`).
- `mask()` n'est **pas unique** : beaucoup d'emails donnent le même résultat → inutilisable comme clé de jointure.
- Redaction partielle (domaine de l'email, 4 derniers chiffres) laisse de l'information : ce n'est pas forcément de l'anonymisation.

## Généralisation : réduire la précision

| Attribut | Généralisation | SQL |
|---|---|---|
| Date de naissance | Mois, année, tranche d'âge | `date_trunc('MONTH', dob)`, `year(dob)`, `floor(datediff(current_date(), dob) / 3650) * 10` |
| Code postal | Département / région | `left(zip, 2)` |
| Horodatage | Heure, jour | `date_trunc('HOUR', ts)` |
| Montant | Tranche | `floor(amount / 100) * 100` |
| Géolocalisation | Arrondi | `round(lat, 2)`, `round(lon, 2)` |
| Adresse IP | Préfixe réseau | `regexp_replace(ip, '\\.[0-9]+$', '.0')` (IPv4 `/24`) |

### Quasi-identifiants et k-anonymity
- Un **quasi-identifiant** n'identifie pas seul mais permet la ré-identification **en combinaison** (code postal + date de naissance + sexe).
- **k-anonymity** : chaque combinaison de quasi-identifiants est partagée par **au moins k** personnes. Si une classe est trop petite : généraliser davantage ou **supprimer** ces lignes.

```sql
-- Contrôle de k-anonymity (k = 10) sur un jeu à partager
WITH g AS (
  SELECT floor(datediff(current_date(), birth_date) / 3650) * 10 AS age_band,
         left(zip, 2) AS dept, gender, purchase_amount
  FROM prod.silver.customers_purchases)
SELECT age_band, dept, gender, count(*) AS n
FROM g GROUP BY ALL
HAVING count(*) < 10;            -- classes à généraliser davantage ou à supprimer
```
- Implémentation UC : colonnes généralisées calculées dans une table **gold** dédiée au partage, ou column mask qui renvoie la tranche aux non-privilégiés (la donnée stockée reste précise).

## Chiffrement réversible
```sql
SELECT base64(aes_encrypt(email, unbase64(secret('pii-keys', 'aes_key_b64')))) AS email_enc
FROM prod.bronze_pii.customers;

SELECT CAST(aes_decrypt(unbase64(email_enc), unbase64(secret('pii-keys', 'aes_key_b64'))) AS STRING)
FROM prod.silver.customers;
```
- `aes_encrypt(expr, key [, mode [, padding [, iv [, aad]]]])` : DBSQL / **DBR 10.4 LTS+** (CBC, `iv`, `aad` : 13.3 LTS+) ; clé de **16, 24 ou 32 octets** (AES-128/192/256) ; mode par défaut **GCM** ; retour `BINARY`.
- Padding par défaut : `NONE` pour GCM, `PKCS` pour ECB et CBC. `iv`, s'il est fourni, fait 12 octets en GCM et 16 en CBC.
- Pour une clé de jointure, préférer le hachage salé ou le token : ce sont eux qui sont conçus comme identifiants stables.
- **Crypto-shredding** : chiffrer avec une clé par personne (ou par lot) et détruire la clé rend la donnée illisible partout, y compris dans les anciennes versions Delta (complément, pas substitut, à la purge : [06 — Purge RGPD](06-purge-rgpd.md)).

## Une donnée pseudonymisée reste personnelle

| Question | Pseudonymisation | Anonymisation |
|---|---|---|
| Ré-identification possible ? | Oui, avec l'information conservée à part | Non, par des moyens raisonnables |
| RGPD s'applique ? | **Oui** (minimisation, sécurité, droits des personnes) | **Non** |
| Droit à l'effacement | S'applique : supprimer la ligne **et** l'entrée du vault / la clé | Sans objet |
| Utilité analytique | Haute (jointures, comptages par personne) | Plus faible (agrégats, tranches) |
| Techniques | Hachage salé, HMAC, tokenisation, chiffrement | Suppression, généralisation, agrégation, k-anonymity |

- Une table pseudonymisée **partagée** avec un tiers reste une donnée personnelle ; le partenaire doit respecter le RGPD.
- La pseudonymisation **réduit le risque** et sert de mesure de sécurité, elle ne sort pas du périmètre.
- Doc RGPD Databricks : « Complete deletion is the safest option, because obfuscation can leave a risk of reidentification. » La suppression complète reste la voie la plus sûre.

### Masquer n'est pas anonymiser

| | Column mask / ABAC | Transformation dans le pipeline |
|---|---|---|
| Donnée stockée | **En clair** | Transformée |
| Qui voit la valeur brute | Propriétaire, exemptés (`EXCEPT`), groupes autorisés par l'UDF | Personne en aval (seul bronze garde le brut) |
| Couvre l'accès aux fichiers | Non (accès par chemin interdit, mais stockage brut) | Oui |
| Réversible pour un utilisateur autorisé | Oui | Selon la technique |
| Usage | Contrôle d'accès différencié | Pseudonymiser / anonymiser durablement |

```sql
-- Column mask qui pseudonymise à la lecture (la table stocke le clair)
CREATE FUNCTION prod.sec.email_pseudo(e STRING) RETURNS STRING
RETURN CASE WHEN is_account_group_member('privacy_team') THEN e
            ELSE sha2(lower(e), 256) END;      -- sans sel : démonstration uniquement
ALTER TABLE prod.silver.contacts ALTER COLUMN email SET MASK prod.sec.email_pseudo;
```

## Tableaux de comparaison / de décision

| Besoin | Technique |
|---|---|
| Jointures stables entre tables, sans retrouver l'email | **Hachage salé / HMAC** (sel secret) |
| Retrouver l'identité réelle pour un usage légal (support, fraude) | **Tokenisation** (vault restreint) ou **chiffrement** |
| Effacer une personne d'un jeu pseudonymisé | Supprimer l'entrée du **vault** / la clé, plus les lignes |
| Partager hors RGPD avec un partenaire de recherche | **Suppression** des identifiants + **généralisation** des quasi-identifiants + k-anonymity |
| Les analystes voient `***`, l'équipe privacy le clair, sur des centaines de tables | **Policy ABAC** (contrôle d'accès, pas anonymisation) |
| Texte libre contenant des noms et emails | `ai_mask` ou regex, dans le pipeline |
| Âge exact inutile pour l'analyse | Tranche d'âge (généralisation) |

## Pièges d'examen
- **MD5 / SHA-256 sans sel présenté comme anonymisation** : dictionnaire, et c'est au mieux de la pseudonymisation.
- **Sel aléatoire par ligne** pour une clé de jointure : la jointure devient impossible.
- **Sel ou clé en dur** dans le code : secret scope + READ pour le SP du pipeline.
- **Croire qu'une donnée pseudonymisée échappe au RGPD** : elle reste personnelle.
- **Anonymiser l'email mais garder date de naissance + code postal exacts** : ré-identification par quasi-identifiants.
- **Column mask = anonymisation** : la donnée stockée reste en clair.
- **`mask(email)` comme clé de jointure** : non unique.
- **Tokeniser sans protéger le vault** : le vault donne tout ; schéma isolé, `EXECUTE` sur la détokenisation réservé.
- **`hmac()` sur un DBR 17.3** : disponible seulement en DBSQL ou DBR 19+ ; repli `sha2(concat(sel, valeur), 256)`.

## Questions flash
1. Un hachage SHA-256 salé d'un email : anonymisation ou pseudonymisation ?
<details><summary>Réponse</summary>

**Pseudonymisation** : déterministe et recalculable par qui détient le sel ; la donnée reste personnelle.
</details>

2. Pourquoi un hachage sans sel d'un numéro de téléphone est-il faible ?
<details><summary>Réponse</summary>

Faible entropie : on hache tous les numéros possibles (dictionnaire) et on retrouve la valeur.
</details>

3. Où stocker le sel et qui doit pouvoir le lire ?
<details><summary>Réponse</summary>

Dans un **secret scope** (ou secret UC), avec **READ** pour le seul SP du pipeline ; lu par `secret()` / `dbutils.secrets.get()`.
</details>

4. Que renvoie `mask('Ab-12')` ?
<details><summary>Réponse</summary>

`Xx-nn` (majuscule → X, minuscule → x, chiffre → n, autres inchangés).
</details>

5. Quelle technique est réversible : hachage salé ou tokenisation ?
<details><summary>Réponse</summary>

La **tokenisation** (via le vault) ; le chiffrement aussi (avec la clé). Le hachage ne l'est pas.
</details>

6. Qu'est-ce que la k-anonymity ?
<details><summary>Réponse</summary>

Chaque combinaison de quasi-identifiants est partagée par au moins *k* personnes ; sinon généraliser davantage ou supprimer les lignes.
</details>

7. Disponibilité de `hmac()` ?
<details><summary>Réponse</summary>

Databricks SQL et **DBR 19+** ; retour `BINARY`, algorithme par défaut SHA-256.
</details>

8. Une colonne est protégée par un column mask. Est-elle anonymisée ?
<details><summary>Réponse</summary>

**Non** : le masque est un contrôle d'accès à la lecture, la donnée stockée reste en clair.
</details>

9. Comment rendre un token définitivement non rattachable lors d'un effacement RGPD ?
<details><summary>Réponse</summary>

Supprimer l'entrée du **vault** (puis purger physiquement, `VACUUM`), en plus des lignes de la personne.
</details>

10. Longueurs de clé acceptées par `aes_encrypt` et mode par défaut ?
<details><summary>Réponse</summary>

16, 24 ou 32 octets ; mode **GCM** par défaut.
</details>

## Points non confirmés
- `aes_encrypt` en mode GCM sans `iv` fourni tirerait un IV aléatoire, ce qui rendrait le chiffré non déterministe, donc non joignable. La page de référence ne décrit pas ce comportement.

## Sources
- https://docs.databricks.com/aws/en/security/privacy/gdpr-delta — suppression complète plus sûre que l'obfuscation (pseudonymisation, masquage)
- https://docs.databricks.com/aws/en/sql/language-manual/functions/hmac — syntaxe, algorithmes, DBSQL / DBR 19+
- https://docs.databricks.com/aws/en/sql/language-manual/functions/sha2 — `sha2(expr, bitLength)`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/aes_encrypt — modes, clés, versions
- https://docs.databricks.com/aws/en/sql/language-manual/functions/mask — syntaxe et défauts, DBR 12.2+
- https://docs.databricks.com/aws/en/sql/language-manual/functions/secret — `secret()`, `try_secret`
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/manually-apply — column masks, droits du définisseur
- https://docs.databricks.com/aws/en/security/secrets/workspace-secret-scopes — DML bloqué pour un secret non chiffré
- https://eur-lex.europa.eu/eli/reg/2016/679/oj — RGPD, art. 4(5) (pseudonymisation) et considérant 26 (données anonymes)
