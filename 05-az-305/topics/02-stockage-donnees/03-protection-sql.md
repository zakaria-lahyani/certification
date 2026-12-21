# Protection des données SQL — AZ-305
> Fiche détaillée du sujet « Protection SQL » de la mind map de [02 — Stockage des données](../02-stockage-donnees.md). Domaine officiel : **Design data storage solutions (20–25 %)** — *Recommend a solution for data protection* (bloc relationnel).

## L'essentiel en 5 lignes
- Principe : chaque mécanisme bloque un regard : TDE celui du voleur de disques, Always Encrypted celui des admins, DDM celui de l'écran.
- TDE chiffre base, journal et sauvegardes au repos ; la clé client (CMK) en Key Vault ou Managed HSM exige soft delete et purge protection.
- Always Encrypted chiffre côté client : deterministic permet l'égalité ; les enclaves VBS ajoutent LIKE, plages et tri, sur SQL Database, pas sur Managed Instance.
- DDM masque l'affichage (admins et db_owner voient tout) ; RLS filtre les lignes ; aucun des deux n'est du chiffrement.
- Ledger prouve la non-altération ; Auditing trace ; Defender for SQL détecte ; Entra-only et private endpoint ferment les accès.

## TDE et clé gérée par le client
### Ce que fait TDE
- Chiffrement/déchiffrement en temps réel des fichiers de données, du journal et des sauvegardes, transparent pour l'application.
- Activé par défaut pour toutes les nouvelles bases SQL Database (les bases créées avant mai 2017 peuvent ne pas l'être).
- Protège contre le vol de supports ou de sauvegardes, **pas** contre un utilisateur autorisé qui interroge la base : les données sortent en clair.

### Service-managed key ou customer-managed key

| | Service-managed | Customer-managed (BYOK) |
|---|---|---|
| Clé (TDE protector) | Certificat de serveur intégré, AES 256, rotation **annuelle** par Microsoft | Clé **RSA / RSA-HSM** (2048 ou 3072 bits) ou **AES** (128/192/256, SQL Database seulement, Key Vault Premium ou Managed HSM) |
| Où | Géré par Azure | **Azure Key Vault** ou **Managed HSM** |
| Niveau | — | **Logical server** (SQL DB) ou **instance** (MI) ; CMK **au niveau base** possible en SQL Database |
| Contrôle | Aucun | Rotation, **révocation**, séparation des rôles, audit des accès à la clé |
| Cas d'usage | Défaut | Conformité « nous gérons nos clés », kill switch |

### Prérequis CMK
- Key Vault ou Managed HSM avec **soft delete** et **purge protection** activés (sinon la configuration échoue).
- **Identité managée** du serveur (system-assigned ou user-assigned).
- Droits : rôle **Key Vault Crypto Service Encryption User** (RBAC) ou permissions **get, wrapKey, unwrapKey** (access policies) ; Managed HSM : **Managed HSM Crypto Service Encryption User** ou **Managed HSM Crypto User**.
- **Auto-rotation** désactivée par défaut ; si activée, le protector passe à la nouvelle version de clé sous 24 h.

### Révocation : le comportement à connaître
- Accès à la clé révoqué → en **10 minutes au plus**, la base refuse les connexions et passe **Inaccessible**.
- Erreurs Key Vault non transitoires (4XX) → inaccessible après **30 minutes** ; erreurs transitoires 5XX → tampon de **24 h**.
- Accès rétabli **dans les 30 minutes** → la base revient **en une heure** environ.
- Conséquence de conception : redondance du coffre, surveillance des accès, procédures de rotation testées. Lien avec la gestion des secrets : [Secrets](../01-identite-gouvernance-monitoring/06-secrets.md).

## Always Encrypted et secure enclaves
### Principe
- Les données sensibles sont chiffrées **dans le pilote client** ; le moteur ne manipule que du chiffré.
- Deux clés : **column encryption key (CEK)** chiffre les données ; **column master key (CMK)** chiffre les CEK et reste **hors du moteur** (Azure Key Vault, magasin de certificats Windows, HSM).
- Séparation des rôles : ceux qui gèrent les données (DBA) ne détiennent pas les clés.
- Always Encrypted (sans enclave) est disponible sur SQL Database, Managed Instance et SQL Server.

### Deterministic ou randomized

| | Deterministic | Randomized |
|---|---|---|
| Sortie | Même clair → même chiffré | Même clair → chiffré différent |
| Requêtes sans enclave | Égalité (point lookup), jointures d'égalité, GROUP BY, index | Aucune recherche, aucun regroupement, aucun index |
| Sécurité | Plus faible (motifs devinables sur peu de valeurs distinctes) | Plus forte |
| Exemple | Numéro de compte recherché par égalité | Montant, diagnostic |

### Secure enclaves
- Une **enclave** est une zone mémoire protégée côté serveur où le moteur peut déchiffrer et calculer.
- Ajoute : **LIKE** (pattern matching), comparaisons et **BETWEEN**, **IN**, **DISTINCT**, jointures, **ORDER BY / GROUP BY** (Azure SQL Database) sur colonnes randomized, et **chiffrement en place** (sans aller-retour des données vers le client).
- Types :

| | VBS (virtualization-based security) | Intel SGX |
|---|---|---|
| Matériel SQL Database | Standard-series et autres configurations vCore, DTU | **DC-series** uniquement |
| Attestation dans Azure SQL Database | **Non supportée** | **Microsoft Azure Attestation** obligatoire |
| Statut | Recommandé | **Fin de support le 31 octobre 2027** ; ensuite bascule automatique vers standard-series + VBS |

- Produits : les enclaves existent sur **SQL Server 2019+** (VBS) et **Azure SQL Database** (VBS ou SGX) ; **pas sur SQL Managed Instance**.
- Conséquence sur MI : **aucun LIKE ni aucune plage** sur une colonne chiffrée ; le chiffrement **deterministic** permet seulement l'**égalité**. Si la recherche partielle est indispensable, placer la table sensible dans **SQL Database avec enclaves VBS**.
- Une opération dans l'enclave exige une colonne **randomized** ; sur une colonne deterministic, seule l'égalité reste possible.
- HA et DR : chaque réplica (géo-secondaire compris) doit aussi supporter les enclaves, sinon les requêtes échouent après bascule.

### Quand choisir quoi

| Exigence | Choix |
|---|---|
| « Ni les DBA ni l'opérateur cloud ne doivent voir la donnée » | **Always Encrypted** |
| Recherche par égalité seulement | Always Encrypted **deterministic** |
| Recherche partielle, plages, tri | Always Encrypted **randomized + enclaves VBS** (SQL Database ou SQL Server, pas MI) |
| Même besoin sur Managed Instance | Impossible : égalité seulement (deterministic), ou déplacer la table vers SQL Database |
| Chiffrer une colonne existante sans sortir les données | Enclaves (**in-place encryption**) |

## Masquage dynamique et Row-Level Security
### Dynamic Data Masking (DDM)
- Masque le résultat des requêtes pour les utilisateurs non privilégiés, **sans modifier les données** ni l'application.
- Fonctions : **Default**, **Credit card** (`XXXX-XXXX-XXXX-1234`), **Email** (`aXX@XXXX.com`), **Random number**, **Custom text** (préfixe/suffixe exposés), **Datetime**.
- Voient les données non masquées : **server admin**, **Microsoft Entra admin**, rôle **db_owner**, et tout principal ayant **UNMASK** (au niveau base, schéma, table ou colonne).
- Ce n'est **pas** une barrière de sécurité : un utilisateur qui peut lancer des requêtes ad hoc peut déduire des valeurs par des filtres ; combiner avec permissions, Auditing, Always Encrypted pour les données critiques.

```sql
ALTER TABLE dbo.Customers
  ALTER COLUMN Email ADD MASKED WITH (FUNCTION = 'email()');
GRANT UNMASK ON dbo.Customers(Email) TO SupportLead;
```

### Row-Level Security (RLS)
- Filtre les **lignes** selon l'utilisateur ou le contexte de session (`SESSION_CONTEXT`, ex. `TenantId`).
- Une **fonction de prédicat** inline + une **security policy** : **filter predicate** (lignes invisibles en lecture) et **block predicate** (empêche d'écrire des lignes hors périmètre).
- Cas type : base **multi-tenant** partagée (une ligne = un tenant), commerciaux qui ne voient que leur région.

```sql
CREATE FUNCTION sec.fn_tenant(@TenantId int)
RETURNS TABLE WITH SCHEMABINDING AS
RETURN SELECT 1 AS ok WHERE @TenantId = CAST(SESSION_CONTEXT(N'TenantId') AS int);
GO
CREATE SECURITY POLICY sec.TenantPolicy
  ADD FILTER PREDICATE sec.fn_tenant(TenantId) ON dbo.Orders,
  ADD BLOCK PREDICATE sec.fn_tenant(TenantId) ON dbo.Orders
  WITH (STATE = ON);
```

## Ledger : la preuve de non-altération
- But : prouver qu'aucune donnée n'a été **altérée**, y compris par un administrateur, via des hachages chaînés.
- **Updatable ledger tables** : mises à jour et suppressions permises, historique conservé dans une table d'historique.
- **Append-only ledger tables** : insertions seulement ; UPDATE/DELETE bloqués au niveau API (journaux, événements de sécurité).
- **Ledger database** : toutes les tables sont ledger ; **ne peut jamais être reconvertie** en base normale.
- **Database digests** stockés hors de la base : **Azure Blob Storage avec immutability policy**, **Azure Confidential Ledger** (ou WORM on-prem pour SQL Server) ; génération et stockage **automatiques** possibles ; vérification avec une procédure de vérification du ledger.
- Différence avec l'Auditing : l'audit trace **qui a fait quoi** mais peut être désactivé par un admin ; le ledger rend la **falsification détectable**.

## Auditing, détection et identité
### Auditing
- Destinations : **compte Storage**, **Log Analytics workspace**, **Event Hubs**.
- Niveau **serveur** (s'applique à toutes les bases) ou **base** ; pour de gros OLTP, la doc recommande l'audit au niveau base.
- Peut écrire sur un conteneur **immuable** (option *Allow protected append writes* sur les append blobs).

### Microsoft Defender for SQL
- Plan de **Microsoft Defender for Cloud** : **SQL Vulnerability Assessment** + **Advanced Threat Protection** (injection SQL, accès anormaux).
- L'audit enregistre, Defender **détecte et alerte**.

### Identité et réseau
- **Microsoft Entra-only authentication** : désactive l'authentification SQL au niveau serveur ou instance (les logins SQL existants ne peuvent plus se connecter) ; un admin Entra doit être défini ; **Azure Policy** peut l'imposer à la création. Voir [Authentification](../01-identite-gouvernance-monitoring/03-authentification.md).
- **Identités managées** pour les applications (pas de mot de passe dans les chaînes de connexion).
- Réseau : **private endpoint** + accès public désactivé (SQL DB) ; MI est nativement dans un subnet. Bases réseau : [AZ-104 accès privé](../../../04-az-104/topics/04-reseau/05-acces-prive.md).

### Data Discovery & Classification
- Découvre et recommande des colonnes sensibles, applique des **labels** (niveau de sensibilité) et des **information types** ; visible dans l'audit (sensibilité des résultats de requête).
- La protection d'accès par labels Purview (preview) a été **retirée** ; Microsoft continue de supporter la fonction et encourage l'adoption de **Microsoft Purview** pour la gouvernance à l'échelle du parc.

## Défense en profondeur : un scénario complet
Énoncé type : base Finance sur SQL Database, numéros de carte illisibles par les DBA mais filtrables par recherche partielle, clés gérées et révocables par l'entreprise, aucun accès Internet, preuve d'intégrité des écritures comptables, traçabilité des accès.

| Couche | Choix | Raison |
|---|---|---|
| Réseau | Private endpoint, accès public désactivé | Pas d'exposition Internet |
| Identité | Entra-only authentication, identités managées, RBAC minimal | Plus de mots de passe SQL |
| Chiffrement au repos | TDE avec **CMK** dans Key Vault (soft delete + purge protection) | Clés gérées et révocables |
| Colonnes cartes | **Always Encrypted randomized + enclaves VBS** | DBA aveugles, LIKE possible |
| Affichage support | **DDM** sur e-mail et téléphone | Masquage sans changer l'app |
| Écritures comptables | Tables **ledger append-only**, digests en Blob immuable | Preuve de non-altération |
| Traçabilité | **Auditing** vers Log Analytics + Defender for SQL | Trace et détection |
| Inventaire | Data Discovery & Classification, Purview | Savoir où sont les données sensibles |

## Exemples CLI et Bicep (approfondissement)

Syntaxe utile pour un lab, hors du périmètre d'AZ-305 (l'examen ne teste pas la syntaxe).

**Définir une clé Key Vault comme TDE protector**

```bash
# Utiliser une clé du coffre comme TDE protector du serveur
az sql server key create -g rg-data -s sql-fin01 --kid "https://kv-fin.vault.azure.net/keys/tde/<version>"
az sql server tde-key set -g rg-data -s sql-fin01 --server-key-type AzureKeyVault \
  --kid "https://kv-fin.vault.azure.net/keys/tde/<version>"
```

**Serveur SQL sans accès public, authentification Entra-only (Bicep)**

```bicep
resource sqlServer 'Microsoft.Sql/servers@2023-08-01-preview' = {
  name: 'sql-fin01'
  location: 'westeurope'
  identity: { type: 'SystemAssigned' }
  properties: {
    publicNetworkAccess: 'Disabled'
    minimalTlsVersion: '1.2'
    administrators: {
      administratorType: 'ActiveDirectory'
      azureADOnlyAuthentication: true
      login: 'grp-sql-admins'
      sid: '<object-id-du-groupe>'
      tenantId: tenant().tenantId
    }
  }
}
```

## Tableaux de comparaison / de décision
### Exigence → fonction

| Exigence | Fonction | Pourquoi pas une autre |
|---|---|---|
| Chiffrer au repos bases, logs, sauvegardes | **TDE** | — |
| Contrôler / révoquer nos clés | **TDE avec CMK** (Key Vault / Managed HSM) | Service-managed = clé Microsoft |
| Même les admins ne voient pas la colonne | **Always Encrypted** | TDE et DDM laissent lire le clair |
| Idem + LIKE / plages / tri | **Always Encrypted + enclaves VBS** (SQL Database) | Deterministic = égalité seulement ; MI = pas d'enclaves |
| Affichage partiel (xxxx-1234) sans changer l'app | **DDM** | Pas du chiffrement |
| Un tenant ne voit que ses lignes | **RLS** | DDM masque des colonnes |
| Preuve de non-altération | **Ledger** | Audit désactivable |
| Tracer les accès | **Auditing** | — |
| Détecter une injection SQL | **Defender for SQL** | Audit = trace sans détection |
| Interdire les logins SQL | **Entra-only authentication** | — |
| Pas d'exposition Internet | **Private endpoint** + accès public désactivé | Service endpoint garde l'IP publique |
| Inventaire des données sensibles | **Data Discovery & Classification** / **Purview** | — |

### Qui voit le clair ?

| Mécanisme | Utilisateur applicatif autorisé | DBA / db_owner | Opérateur Azure | Voleur de sauvegarde |
|---|---|---|---|---|
| TDE seul | Oui | Oui | Non (au repos) | **Non** |
| DDM | Masqué | **Oui** | — | Selon TDE |
| Always Encrypted | Oui (via pilote + accès à la CMK) | **Non** | **Non** | Non |

## Pièges d'examen
- **TDE avec CMK = « les DBA ne voient pas les données »** : faux, un DBA lit en clair ; c'est Always Encrypted.
- **DDM pour protéger contre un admin** : faux, admins et db_owner voient tout.
- **Deterministic pour un LIKE** : non, il faut des enclaves.
- **Enclaves sur Managed Instance** : non supportées ; sur MI, une colonne chiffrée n'accepte que l'égalité (deterministic).
- **Enclaves SGX / DC-series pour un nouveau design** : fin de support 31/10/2027, choisir VBS.
- **CMK sans purge protection** : la configuration échoue.
- **Révoquer la clé TDE « pour tester »** : la base devient inaccessible en quelques minutes.
- **RLS confondu avec DDM** : RLS = lignes, DDM = colonnes affichées.
- **Ledger réversible** : une ledger database ne redevient pas normale.
- **Auditing = détection de menaces** : non, c'est Defender for SQL.
- **Service endpoint = pas d'IP publique** : faux, seul le private endpoint donne une IP privée.

## Questions flash
1. Que chiffre TDE ?
<details><summary>Réponse</summary>

Les fichiers de données, le journal de transactions et les **sauvegardes**, au repos.
</details>

2. Quelles options doivent être activées sur le Key Vault pour la TDE avec CMK ?
<details><summary>Réponse</summary>

**Soft delete** et **purge protection**.
</details>

3. Combien de temps après la révocation de la clé une base devient-elle inaccessible ?
<details><summary>Réponse</summary>

En **10 minutes** au plus pour une révocation ; 30 minutes pour d'autres erreurs Key Vault non transitoires.
</details>

4. Quelle forme d'Always Encrypted autorise une jointure d'égalité sans enclave ?
<details><summary>Réponse</summary>

**Deterministic**.
</details>

5. Quel type d'enclave choisir pour un nouveau projet et pourquoi ?
<details><summary>Réponse</summary>

**VBS** : les enclaves Intel SGX (DC-series) sont en fin de support le **31/10/2027**.
</details>

6. Qui voit les données non masquées avec DDM ?
<details><summary>Réponse</summary>

Server admin, Microsoft Entra admin, **db_owner** et les principaux ayant **UNMASK**.
</details>

7. Quelle fonction pour qu'un tenant ne lise que ses lignes dans une base partagée ?
<details><summary>Réponse</summary>

**Row-Level Security** (filter + block predicates).
</details>

8. Où sont stockés les digests du ledger ?
<details><summary>Réponse</summary>

Dans **Azure Blob Storage immuable** ou **Azure Confidential Ledger** (génération automatique possible).
</details>

9. Quelles destinations pour l'Auditing Azure SQL ?
<details><summary>Réponse</summary>

**Storage account**, **Log Analytics**, **Event Hubs**.
</details>

10. Quelle différence entre Auditing et Defender for SQL ?
<details><summary>Réponse</summary>

L'Auditing **enregistre** les événements ; Defender for SQL **évalue les vulnérabilités et détecte** les menaces (injection SQL, accès anormaux).
</details>

11. Une base sur SQL Managed Instance doit chiffrer une colonne avec Always Encrypted et permettre un LIKE. Est-ce possible ?
<details><summary>Réponse</summary>

**Non** : les secure enclaves ne sont pas supportées sur Managed Instance. Le chiffrement **deterministic** n'autorise que l'égalité. Pour le LIKE, il faut **Azure SQL Database avec enclaves VBS** (ou SQL Server 2019+).
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/azure-sql/database/transparent-data-encryption-tde-overview — périmètre TDE, défaut, AES 256, protector serveur/instance, CMK au niveau base
- https://learn.microsoft.com/en-us/azure/azure-sql/database/transparent-data-encryption-byok-overview — prérequis Key Vault/Managed HSM, types de clés, révocation (10 min, 30 min, 24 h), rôles, auto-rotation
- https://learn.microsoft.com/en-us/sql/relational-databases/security/encryption/always-encrypted-database-engine — deterministic vs randomized, CEK/CMK, magasins de clés
- https://learn.microsoft.com/en-us/sql/relational-databases/security/encryption/always-encrypted-enclaves — produits supportés (SQL Server 2019+ et SQL Database seulement), opérations permises (randomized requis), VBS vs SGX, attestation, fin de support SGX, réplicas HA/DR
- https://learn.microsoft.com/en-us/azure/azure-sql/database/service-tiers-sql-database-vcore — DC-series et bascule VBS après le 31/10/2027
- https://learn.microsoft.com/en-us/azure/azure-sql/database/dynamic-data-masking-overview — fonctions de masquage, UNMASK, utilisateurs non masqués
- https://learn.microsoft.com/en-us/sql/relational-databases/security/row-level-security — prédicats filter/block, security policy
- https://learn.microsoft.com/en-us/sql/relational-databases/security/ledger/ledger-overview — tables updatable/append-only, digests, irréversibilité
- https://learn.microsoft.com/en-us/azure/azure-sql/database/auditing-overview — destinations, niveaux, stockage immuable
- https://learn.microsoft.com/en-us/azure/azure-sql/database/azure-defender-for-sql — vulnerability assessment, threat protection
- https://learn.microsoft.com/en-us/azure/azure-sql/database/authentication-azure-ad-only-authentication — Entra-only, Azure Policy
- https://learn.microsoft.com/en-us/azure/azure-sql/database/data-discovery-and-classification-overview — labels, information types, retrait de la protection par labels
