# Secrets, certificats et clés : Key Vault, Managed HSM — AZ-305
> Fiche détaillée du sujet « Secrets » de la mind map de [01 — Identité, gouvernance et monitoring](../01-identite-gouvernance-monitoring.md). Domaine officiel : **Design identity, governance, and monitoring solutions (25–30 %)** — *Design authentication and authorization solutions* : Recommend a solution to manage secrets, certificates, and keys.

## L'essentiel en 5 lignes

- **Principe : plus on veut garder seul le contrôle des clés, plus on monte en gamme** : Key Vault Standard, puis Premium, puis Managed HSM.
- **Premium** = minimum recommandé pour la CMK ; **Managed HSM** = mono-tenant, souveraineté, **clés uniquement** ; **Cloud HSM** = PKCS#11 sur VM.
- Accès : **Azure RBAC** (défaut des nouveaux coffres depuis l'API 2026-02-01) ; **access policies** legacy, un Contributor peut s'y donner accès.
- **Soft delete** toujours actif (7 à 90 jours) ; **purge protection** à activer, **irréversible**, exigée par la plupart des intégrations CMK.
- **Un coffre par app, environnement et région**, accès par managed identity et private endpoint, **autorotation**, journal **AuditEvent**.

> Prérequis : l'attribution des rôles est dans [05 — Autorisation](05-autorisation.md), la journalisation dans [01 — Logs](01-logs.md). Le chiffrement des bases (TDE avec CMK) est repris dans [02 — Protection SQL](../02-stockage-donnees/03-protection-sql.md), celui des blobs dans [02 — Protection des blobs](../02-stockage-donnees/06-protection-blobs.md).

## Choisir le service de gestion des clés

| Exigence | Service | Objets | Conformité | Coût |
|---|---|---|---|---|
| Secrets d'app, certificats, clés logicielles | **Key Vault Standard** | Clés asymétriques, secrets, certificats | FIPS 140-2 niveau 1 | $ |
| **CMK** (Storage, SQL TDE, disques) protégées par HSM, multi-tenant | **Key Vault Premium** | + clés HSM | **FIPS 140-3 niveau 3** pour les clés HSM Platform 2 (Platform 1 : 140-2 niveau 2) ; PCI DSS, 3DS | $$ |
| HSM **mono-tenant**, **contrôle cryptographique exclusif**, souveraineté, TLS offload (F5, NGINX keyless), EKM | **Managed HSM** | **Clés uniquement** | FIPS 140-3 niveau 3 | $$$ |
| Apps **PKCS#11 / JCA/JCE / CNG** sur VM : lift and shift, Oracle/SQL TDE sur IaaS, signature de code, PKI | **Azure Cloud HSM** | Clés, certificats | FIPS 140-3 niveau 3 | — |
| Traitement de paiement, **PCI PIN** | **Azure Payment HSM** | Clés de paiement | FIPS 140-2 niveau 3 (v2 en préversion : 140-3 niveau 3) | — |
| Clé maîtresse qui doit rester **physiquement hors de Microsoft** | Managed HSM **External Key Management (EKM)** | Wrap/unwrap seulement | — | — |

Règles officielles de choix :
- **Premium** est le **minimum recommandé** pour la CMK.
- **Managed HSM** quand la **souveraineté** des clés est exigée (le client détient le security domain).
- **Cloud HSM** n'a **pas d'intégration PaaS** : uniquement pour des apps sur VM qui parlent PKCS#11/JCE/CNG. Il succède à **Dedicated HSM** (plus de nouveaux clients ; support des clients existants jusqu'au **31 juillet 2028**).
- **EKM** = dernier recours : wrap/unwrap uniquement, **hors SLA**, la disponibilité dépend de votre HSM externe.
- Reprise après sinistre : **automatique** pour Key Vault (réplication régionale gérée), **manuelle** pour Managed HSM (sauvegarde et restauration du HSM, ou multi-région).

## Contrôler l'accès à Key Vault : RBAC plutôt qu'access policies

### RBAC ou access policies ?

| Critère | **Azure RBAC** (recommandé) | Access policies (legacy) |
|---|---|---|
| Granularité | Par coffre **ou par objet** (un secret) | Par coffre |
| Qui peut donner l'accès aux données | Owner, User Access Administrator, RBAC Administrator | **Contributor, Key Vault Contributor** ou toute identité avec `Microsoft.KeyVault/vaults/write` : risque d'**élévation de privilège** |
| PIM, deny assignments, conditions | **Oui** | Non |
| Audit centralisé des attributions | Activity log Azure | Propriété du coffre |
| Défaut | **Nouveaux coffres à partir de l'API 2026-02-01** | Anciens coffres |

### Rôles data plane à connaître

| Rôle | Usage |
|---|---|
| **Key Vault Secrets User** | L'app lit les secrets (managed identity) |
| **Key Vault Secrets Officer** | Gérer les secrets |
| **Key Vault Crypto Service Encryption User** | Service Azure qui utilise une clé CMK (wrap/unwrap) |
| **Key Vault Crypto User** / **Crypto Officer** | Opérations / gestion des clés |
| **Key Vault Certificates Officer** | Gérer les certificats |
| **Key Vault Reader** | Lire les métadonnées, pas les valeurs |
| **Key Vault Administrator** | Tout le plan de données |
| **Key Vault Data Access Administrator** | Attribuer **uniquement** des rôles Key Vault (condition intégrée) |
| **Key Vault Purge Operator** | Purger un coffre supprimé |
| **Key Vault Contributor** | Plan de contrôle seulement (**aucun** accès aux données en mode RBAC) |

### Consommer les secrets sans secret
- App Service, Functions, Container Apps : **managed identity** + **Key Vault references** `@Microsoft.KeyVault(SecretUri=https://kv-app-prod.vault.azure.net/secrets/DbPassword/)`.
- **App Configuration** pour la configuration non secrète, avec références Key Vault pour les valeurs secrètes.
- Accès humains sensibles : **PIM** avec approbation et MFA sur les rôles Key Vault.

## Soft delete, purge protection et clés gérées par le client (CMK)

### Soft delete et purge protection

| Paramètre | Soft delete | Purge protection |
|---|---|---|
| Défaut | **Activé**, ne peut pas être désactivé | **Désactivée** |
| Effet | Coffre ou objet supprimé récupérable pendant la rétention | **Aucune purge** possible avant la fin de la rétention, même par un admin |
| Rétention | **7 à 90 jours** (90 par défaut), fixée **à la création**, non modifiable | Même rétention |
| Réversibilité | — | **Irréversible** : une fois activée, personne ne peut la désactiver, pas même Microsoft |
| Exigée par | — | La plupart des intégrations **CMK** (Azure Storage, etc.) |

Conséquences de conception :
- Le **nom** d'un coffre supprimé n'est **pas réutilisable** pendant la rétention : prévoir des noms uniques en IaC.
- Purger un coffre (sans purge protection) exige le rôle **Key Vault Purge Operator** ou l'équivalent.
- À la suppression du coffre, les **attributions RBAC** et les **abonnements Event Grid** sont supprimés : il faut les recréer après récupération.

### Concevoir une CMK
1. Coffre **Premium** (ou **Managed HSM** si souveraineté), **soft delete + purge protection**.
2. **Managed identity** du service (Storage, SQL, Cosmos DB, disques via Disk Encryption Set) avec **Key Vault Crypto Service Encryption User**.
3. **Politique de rotation automatique** de la clé ; le service suit la dernière version si l'on n'épingle pas de version.
4. Réseau : private endpoint, accès public désactivé, **trusted Microsoft services** si nécessaire.
5. Surveiller : expiration de clé (Event Grid), AuditEvent, alertes sur la disponibilité du coffre (clé inaccessible = données inaccessibles).

## Managed HSM : un HSM mono-tenant dont le client garde le contrôle

### Ce qui le distingue
- Pool HSM **mono-tenant**, **FIPS 140-3 niveau 3** (matériel Marvell LiquidSecurity), haute disponibilité intégrée.
- **Local RBAC** propre au HSM : les administrateurs de management group, d'abonnement ou de RG **ne peuvent pas** s'octroyer l'accès aux clés.
- **Security domain** : à l'activation, le client fournit **au moins 3 paires de clés RSA** et un **quorum** (nombre minimal de clés pour le déchiffrer, partage de secret de Shamir ; quorum maximal **10**). Le HSM n'est actif qu'après le téléchargement du security domain.
- **Perdre le security domain ou son quorum = perdre toutes les clés** : Microsoft ne peut ni le récupérer ni accéder aux clés. Clés privées stockées **hors ligne**, sur des supports séparés, dans des lieux différents ; revue au moins trimestrielle ; **PIM** sur le rôle Managed HSM Administrator.
- **Clés uniquement** : pas de secrets ni de certificats → garder un Key Vault pour ceux-ci.
- Private endpoints, **résidence des données** dans la région, **Secure Key Release** (libérer une clé uniquement vers un environnement attesté, confidential computing).
- Intégrations CMK : Storage, SQL, disques, etc.

## Concevoir et sécuriser Key Vault (bonnes pratiques Microsoft)

| Domaine | Recommandation |
|---|---|
| Découpage | **Un coffre par application, par région, par environnement** ; **un par tenant client** dans un SaaS multitenant |
| Contenu | Secrets, clés, certificats ; **pas** de configuration (App Configuration) ni de **données client** (Cosmos DB, Storage) |
| Certificats | Stocker comme **certificats Key Vault** (pas comme secrets) avec **autorotation** auprès d'une CA intégrée |
| Réseau | **Private endpoint** + accès public désactivé ; firewall ; **Network Security Perimeter** (en mode appliqué, `SecuredByPerimeter` prime sur les trusted services) ; TLS 1.2/1.3 |
| Identités | **Managed identities**, **RBAC**, **PIM** avec approbation et MFA |
| Rotation | **Autorotation** des clés ; certificats autorenouvelés ; secrets : Event Grid (*SecretNearExpiry*) + Function (modèles « une » ou « deux » credentials) |
| Journalisation | Diagnostic setting **AuditEvent** → Log Analytics ; alertes ; **Defender for Key Vault** (accès anormaux) ; événements **Event Grid** |
| Gouvernance | **Azure Policy** (RBAC obligatoire, purge protection, expiration des secrets, private link) |
| Récupération | Soft delete + purge protection ; **sauvegarde** des objets critiques |

### Rotation : quel mécanisme pour quel objet ?

| Objet | Mécanisme | Remarque |
|---|---|---|
| Clé (CMK) | **Politique de rotation** du coffre (`rotation-policy`) : nouvelle version à intervalle ou avant expiration | Les services qui suivent la version la plus récente n'ont rien à changer |
| Certificat | **Certificat Key Vault** avec CA intégrée (DigiCert, GlobalSign) ou CA interne : **autorenouvellement** à un pourcentage de la durée de vie | App Service, Application Gateway, Front Door savent lire le certificat depuis le coffre |
| Secret avec **une** credential (mot de passe SQL unique) | Event Grid *SecretNearExpiry* → Function qui régénère le mot de passe et met à jour le secret | Courte fenêtre d'indisponibilité possible |
| Secret avec **deux** credentials (clés d'accès Storage key1/key2) | Rotation alternée des deux clés via Function | Pas d'interruption |
| Secret qui pourrait disparaître | **Le supprimer** : managed identity + RBAC à la place | La meilleure rotation est l'absence de secret |

### Scénario de conception commenté
Exigences : SaaS multitenant, 40 clients, chaque client exige que ses données soient chiffrées par **sa** clé, qu'aucun administrateur Azure de l'éditeur ne puisse l'utiliser hors service, et l'app ne doit stocker aucun secret.

| Exigence | Choix |
|---|---|
| Une clé par client, rayon d'impact limité | **Un coffre par tenant client** (recommandation multitenant) |
| Clés HSM, CMK sur Storage et SQL | Coffres **Premium**, purge protection, rotation automatique |
| Un client « souverain » exige un HSM dédié et le contrôle exclusif | **Managed HSM** pour ce client (security domain détenu par le client) |
| Aucun secret dans l'app | **User-assigned managed identity** avec **Key Vault Crypto Service Encryption User** sur chaque coffre |
| Pas d'accès Internet aux coffres | Private endpoints, accès public désactivé |
| Prouver qui a utilisé quelle clé | AuditEvent → Log Analytics, alertes, Defender for Key Vault |

## Tableaux de comparaison / de décision

### Exigence → service

| Exigence de l'énoncé | Réponse | Pourquoi pas les autres |
|---|---|---|
| Stocker la chaîne de connexion d'une app, budget minimal | **Key Vault Standard** + managed identity + Key Vault reference | HSM inutile |
| CMK pour Storage avec clés HSM, FIPS 140-3 L3 | **Key Vault Premium** (Platform 2) | Standard = clés logicielles |
| Les admins Azure ne doivent jamais pouvoir accéder aux clés ; HSM dédié | **Managed HSM** | Key Vault = multi-tenant, RBAC Azure |
| Migrer une app Java utilisant PKCS#11 vers une VM Azure | **Cloud HSM** | Key Vault n'expose pas PKCS#11 |
| Terminal de paiement, PIN | **Payment HSM** | — |
| Stocker aussi des certificats TLS avec Managed HSM | Ajouter un **Key Vault** | Managed HSM = clés uniquement |
| Empêcher la perte définitive d'une clé CMK | **Purge protection** | Soft delete seul : purge possible |
| Contributor ne doit pas pouvoir lire les secrets | **Mode RBAC** | Access policies : auto-attribution possible |
| Équipe sécurité délègue l'octroi des rôles Key Vault seulement | **Key Vault Data Access Administrator** | Owner : trop large |

## Pièges d'examen
- **Managed HSM pour des secrets ou des certificats** : non, clés uniquement.
- **Cloud HSM pour la CMK d'un compte Storage** : non, pas d'intégration PaaS ; Key Vault Premium ou Managed HSM.
- **Dedicated HSM** dans une nouvelle conception : plus de nouveaux clients → Cloud HSM.
- **Désactiver soft delete** : impossible ; et la rétention ne se modifie pas après la création.
- **Purge protection activée par défaut** : faux, il faut l'activer, et elle est exigée par la CMK Storage.
- **Key Vault Contributor lit les secrets** : non en mode RBAC (plan de contrôle seulement) ; en mode access policies, il peut s'en donner l'accès, d'où le risque.
- **Un coffre partagé par toute l'entreprise** : contraire à la recommandation (un par app, environnement, région).
- **Configuration applicative dans Key Vault** : non, App Configuration ; Key Vault garde les secrets.
- **Recréer un coffre du même nom** juste après suppression : bloqué pendant la rétention du soft delete.
- **EKM comme choix par défaut de souveraineté** : non, dernier recours, hors SLA.

## Questions flash
1. Quel SKU de Key Vault est le minimum recommandé pour une CMK ?
<details><summary>Réponse</summary>

**Premium** (clés protégées par HSM).
</details>

2. Quel est le modèle d'accès par défaut des nouveaux coffres depuis l'API 2026-02-01 ?
<details><summary>Réponse</summary>

**Azure RBAC**.
</details>

3. Pourquoi les access policies présentent-elles un risque d'élévation de privilège ?
<details><summary>Réponse</summary>

Toute identité avec `Microsoft.KeyVault/vaults/write` (Contributor, Key Vault Contributor) peut se donner l'accès aux données.
</details>

4. Plage et valeur par défaut de la rétention soft delete ? Peut-on la changer ?
<details><summary>Réponse</summary>

**7 à 90 jours**, **90** par défaut, fixée à la création et **non modifiable** ensuite.
</details>

5. Quel paramètre est exigé par la plupart des intégrations CMK ?
<details><summary>Réponse</summary>

La **purge protection**.
</details>

6. Quels objets Managed HSM stocke-t-il ?
<details><summary>Réponse</summary>

**Des clés uniquement** (ni secrets ni certificats).
</details>

7. Pourquoi un administrateur d'abonnement ne peut-il pas lire les clés d'un Managed HSM ?
<details><summary>Réponse</summary>

Le Managed HSM a son **local RBAC** que les admins de MG, abonnement ou RG ne peuvent pas contourner, et le client détient le **security domain**.
</details>

8. Quel service pour une application sur VM qui utilise PKCS#11 ?
<details><summary>Réponse</summary>

**Azure Cloud HSM** (successeur de Dedicated HSM, pas d'intégration PaaS).
</details>

9. Quel découpage de coffres Microsoft recommande-t-il ?
<details><summary>Réponse</summary>

**Un coffre par application, par environnement et par région** ; un par tenant client dans un SaaS multitenant.
</details>

10. Qu'est-ce qui est perdu quand on supprime puis récupère un coffre ?
<details><summary>Réponse</summary>

Les **attributions RBAC** et les **abonnements Event Grid** : à recréer.
</details>

## Exemples CLI, PowerShell et Bicep (approfondissement)

Syntaxe de mise en œuvre : utile en lab, rarement demandée telle quelle à l'AZ-305 (examen de conception).

### Soft delete, purge protection et clés gérées par le client (CMK) — Concevoir une CMK

```bash
az keyvault create -g rg-sec -n kv-orders-prod-weu --location westeurope \
  --sku premium --enable-rbac-authorization true \
  --enable-purge-protection true --retention-days 90 \
  --public-network-access Disabled

az keyvault key create --vault-name kv-orders-prod-weu -n cmk-storage --kty RSA-HSM --size 3072
az keyvault key rotation-policy update --vault-name kv-orders-prod-weu -n cmk-storage --value rotation.json
```

```bicep
resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: 'kv-orders-prod-weu'
  location: location
  properties: {
    tenantId: tenant().tenantId
    sku: { family: 'A', name: 'premium' }
    enableRbacAuthorization: true
    enablePurgeProtection: true
    softDeleteRetentionInDays: 90
    publicNetworkAccess: 'Disabled'
  }
}
```

### Managed HSM : un HSM mono-tenant dont le client garde le contrôle — Ce qui le distingue

```bash
az keyvault create --hsm-name mhsm-contoso -g rg-sec -l westeurope \
  --administrators <object-id-admin> --retention-days 90
az keyvault security-domain download --hsm-name mhsm-contoso \
  --sd-wrapping-keys cert0.cer cert1.cer cert2.cer --sd-quorum 2 \
  --security-domain-file mhsm-contoso-sd.json
```

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — compétence « Recommend a solution to manage secrets, certificates, and keys » (as of April 17, 2026)
- https://learn.microsoft.com/en-us/azure/security/fundamentals/key-management-choose — Standard, Premium, Managed HSM, Cloud HSM, Payment HSM, EKM, niveaux FIPS, recommandations, reprise après sinistre
- https://learn.microsoft.com/en-us/azure/key-vault/general/rbac-access-policy — RBAC recommandé, défaut API 2026-02-01, risque des access policies
- https://learn.microsoft.com/en-us/azure/key-vault/general/soft-delete-overview — soft delete obligatoire, 7–90 jours, purge protection, Purge Operator, nom non réutilisable, RBAC et Event Grid supprimés
- https://learn.microsoft.com/en-us/azure/key-vault/general/key-vault-recovery — purge protection impossible à désactiver une fois activée, y compris par Microsoft
- https://learn.microsoft.com/en-us/azure/key-vault/general/secure-key-vault — un coffre par app/région/environnement, réseau, NSP, rotation, journalisation, Defender, Policy
- https://learn.microsoft.com/en-us/azure/key-vault/managed-hsm/overview — mono-tenant, local RBAC, security domain, FIPS 140-3 L3, Secure Key Release
- https://learn.microsoft.com/en-us/azure/key-vault/managed-hsm/security-domain — au moins 3 paires RSA, quorum (max 10), perte du security domain = clés perdues, stockage hors ligne
- https://learn.microsoft.com/en-us/azure/dedicated-hsm/overview — fin d'onboarding de Dedicated HSM, support jusqu'au 31 juillet 2028, Cloud HSM successeur
- https://learn.microsoft.com/en-us/azure/role-based-access-control/delegate-role-assignments-overview — Key Vault Data Access Administrator et sa condition intégrée
