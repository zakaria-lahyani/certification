# Stratégie Delta Sharing sécurisée — DP-750
> Fiche détaillée du sujet « Delta Sharing » de [02 — Sécurité et gouvernance Unity Catalog](../02-securite-gouvernance.md). Objectif(s) officiel(s) : **Design and implement a secure strategy for Delta Sharing**.

## L'essentiel en 5 lignes
- Principe : un partage sûr empile **cinq couches** : qui gère, quoi partager, comment s'authentifier, depuis quel réseau, comment surveiller et révoquer.
- Minimiser : partager des **vues** ou des **partitions filtrées par `CURRENT_RECIPIENT`**, jamais une table brute contenant des colonnes inutiles au destinataire.
- Authentifier : **D2D** sans secret ; en **D2O**, préférer **OIDC federation** (Entra ID) au **bearer token** d'au plus un an.
- Réseau : **IP access lists** du recipient (D2O, IPv4, 100 entrées max) ; stockage derrière firewall avec **SecureConnect** (NSP ou NCC).
- Surveiller : événements `deltaSharing*` dans **`system.access.audit`** uniquement, pas dans les diagnostic settings Azure.

## Vocabulaire : Delta Sharing ou OpenSharing ?
- Le programme DP-750 dit **Delta Sharing**. Sur learn.microsoft.com, la fonction s'appelle désormais **OpenSharing** (URL `/azure/databricks/opensharing/`). C'est le même produit.
- Les objets SQL ne changent pas : `SHARE`, `RECIPIENT`, `PROVIDER`, `GRANT SELECT ON SHARE`.
- Certaines options de CLI gardent l'ancien nom, par exemple `--delta-sharing-recipient-token-lifetime-in-seconds` sur `databricks metastores update`.
- La syntaxe complète (`CREATE SHARE`, `ALTER SHARE ... ADD TABLE`, `CREATE RECIPIENT ... USING ID`, activation du token) est dans [DE Pro — OpenSharing](../../../02-databricks-de-professional/topics/02-ingestion-acquisition/05-opensharing.md). Cette fiche ne la répète pas : elle traite la **stratégie de sécurité**.

## Choisir le bon mécanisme avant de partager
| Situation | Mécanisme | Pourquoi |
|---|---|---|
| Équipe dans le **même metastore** | Simples **grants UC** (`GRANT SELECT ON TABLE`) | Pas besoin de share : les données sont déjà dans le même périmètre de gouvernance |
| Autre metastore du **même compte** (autre région Azure) | **D2D** | Toujours possible entre metastores ; pas de token ; seules les données nécessaires traversent les régions |
| Partenaire sur **Databricks** (autre compte, autre cloud) | **D2D** via son *sharing identifier* | Aucun secret à transmettre, gouvernance UC des deux côtés |
| Partenaire **hors Databricks** (pandas, Power BI, Spark OSS) | **D2O** | Protocole ouvert ; authentification token ou OIDC |
| Partenaire **Power BI + Entra ID**, pas de secret longue durée | **D2O OIDC federation** | JWT Entra échangé contre un token Databricks court |
| Analyse croisée **sans voir les lignes** de l'autre | **Clean Rooms** | OpenSharing expose les données ; Clean Rooms n'expose que les résultats autorisés |

- Règle d'examen : si l'énoncé évoque « *no long-lived secret* », « *rotate credentials* » ou un partenaire déjà sur Databricks, la réponse n'est **pas** un bearer token.

## Couche 1 : déléguer la gestion sans donner le metastore admin
- Le **metastore admin** peut tout faire, mais en faire un rôle courant viole le moindre privilège.
- Privilèges délégables au niveau du metastore :

| Privilège | Permet |
|---|---|
| `CREATE SHARE` | Créer un share (le créateur en devient **owner**) |
| `CREATE RECIPIENT` | Créer un recipient (idem, owner) |
| `CREATE PROVIDER` | Déclarer un provider côté destinataire (D2O hors Databricks ou D2D) |
| `USE SHARE` | Voir et lister **tous** les shares du metastore |
| `USE RECIPIENT` | Voir et lister **tous** les recipients du metastore |
| `SET SHARE PERMISSION` | Accorder un share à un recipient, avec `USE SHARE` |

- **Accorder un share à un recipient** exige, sauf metastore admin : (`USE SHARE` + `SET SHARE PERMISSION`) **ou** être owner du share, **et** (`USE RECIPIENT` **ou** être owner du recipient).
- **Ajouter une table à un share** : être owner du share (ou avoir les droits délégués) **et** avoir `SELECT` sur la table, plus `USE CATALOG` et `USE SCHEMA`.
- Activer le partage **hors de l'organisation** : case *Allow OpenSharing with parties outside your organization* du metastore, cochée par un **account admin** dans l'account console. Le partage entre metastores du même compte est actif par défaut.
- Dans un workspace activé automatiquement pour UC, les **workspace admins** ont `CREATE SHARE` et `CREATE RECIPIENT` par défaut : à revoir si l'on veut centraliser.
- Bonne pratique : faire posséder shares et recipients par un **groupe** (par exemple `grp-sharing-admins`), pas par une personne. Le départ d'un employé ne bloque plus la rotation des tokens, réservée au propriétaire du recipient.

## Couche 2 : minimiser ce qui sort
### Ce qu'on partage
- **Vue plutôt que table** : une vue qui ne sélectionne que les colonnes utiles limite l'exposition.
- **Partition filtrée par recipient** : `PARTITION (country = CURRENT_RECIPIENT().country)` dans `ALTER SHARE ... ADD TABLE` ; un seul share pour tous les pays.
- **Vue dynamique** : `CURRENT_RECIPIENT('country')` dans une clause `WHERE` (filtre de lignes) ou un `CASE WHEN` (masque de colonne). Requiert **DBR 14.2+**.

```sql
-- Propriété portée par le recipient
ALTER RECIPIENT partner_ca SET PROPERTIES ('country' = 'CA');

-- Filtre de lignes par destinataire
CREATE VIEW sales.shared.orders_by_country AS
  SELECT order_id, amount, country
  FROM sales.core.orders
  WHERE country = CURRENT_RECIPIENT('country');

-- Masque de colonne par destinataire
CREATE VIEW sales.shared.customers_masked AS
  SELECT customer_id,
         CASE WHEN CURRENT_RECIPIENT('country') = 'US' THEN email ELSE 'REDACTED' END AS email
  FROM sales.core.customers;
```

- Le fournisseur **ne peut pas interroger directement** une vue qui utilise `CURRENT_RECIPIENT` : pour la tester, il se la partage à lui-même et la lit comme destinataire.
- Un fournisseur **ne peut pas** créer une vue qui référence une vue dynamique.

### Ce qui bloque ou contourne la sécurité
- **Tables avec row filter ou column mask** (posés directement par `ALTER TABLE ... SET ROW FILTER` / `SET MASK`) : **non partageables**. Il faut une vue dynamique à la place.
- **Tables sous politique ABAC** : partageables, mais seulement par un *privileged user* = owner du share **et** exclu des politiques ABAC de l'asset. La politique **ne gouverne pas** le destinataire : il voit **tout** l'asset.
- **Metric views** qui référencent des tables sous ABAC : non partageables ; si une metric view référence des tables à row filter, column mask ou ABAC et est partagée quand même, les destinataires sont bloqués.
- **Schéma entier** ajouté au share : tous les assets présents **et futurs** du schéma sont partagés, toujours avec l'historique complet. Pratique, mais contraire à la minimisation.

### Historique et jetons cloud
- `WITH HISTORY` est le **défaut** pour une table sur DBR **16.2+** (avant : `WITHOUT HISTORY`) et toujours pour un schéma. Il permet time travel, streaming et CDF.
- Une table partagée `WITH HISTORY` **sans** partition filter peut être lue par **cloud tokens** : des identifiants temporaires, en lecture seule, limités au répertoire racine de la table.
- Conséquence de sécurité documentée : ces identifiants donnent accès au **Delta log**, donc à l'historique des commits, à l'identité des committers et aux **données supprimées non encore purgées par `VACUUM`**.
- Décision : pour une table qui a subi une purge RGPD (droit à l'oubli), **`VACUUM`** avant de partager, ou partager `WITHOUT HISTORY`, ou passer par une vue.

## Couche 3 : authentifier le destinataire
| Mode | Secret | Durée | Recommandé quand |
|---|---|---|---|
| **D2D** (sharing identifier) | Aucun | Sans objet | Le destinataire a un metastore UC |
| **D2O OIDC federation** | JWT émis par l'IdP du destinataire (Entra ID, Okta…) | Courte, imposée par l'IdP | Partenaire Entra ID, Power BI, exigence « pas de secret long » |
| **D2O bearer token** | Fichier credential téléchargé **une seule fois** | **1 an maximum** | Client sans IdP compatible |

- **Durée par défaut des tokens** : réglée au niveau du metastore par un **account admin** (`databricks metastores update <metastore-id> --delta-sharing-recipient-token-lifetime-in-seconds <s>`). Le changement ne s'applique pas aux recipients existants avant leur prochaine rotation.
- **Rotation** : `databricks recipients rotate-token <name> <seconds>` ; au plus **deux tokens** actifs (le nouveau et l'ancien) ; `0` = l'ancien expire immédiatement. Seul le **propriétaire** du recipient peut faire la rotation.
- **Tokens historiques sans expiration** : expiration forcée le **25 février 2027** (date confirmée sur learn.microsoft.com, auparavant annoncée au 8 décembre 2026).
- Le lien d'activation transmis au partenaire doit passer par un **canal sécurisé** ; s'il est perdu ou fuite, faire une rotation.

## Couche 4 : restreindre le réseau
### IP access lists du recipient
- Concernent les recipients **D2O** uniquement ; liste **d'autorisation** seulement (pas de liste de blocage), **IPv4**, **100** adresses IP ou plages CIDR au maximum par recipient.
- Indépendantes des IP access lists du **workspace**.
- Elles filtrent l'API REST du protocole, l'**URL d'activation** et le **téléchargement du fichier credential**.
- Configuration par **Catalog Explorer** (onglet *IP access list* du recipient) ou **CLI** (`databricks recipients create|update --json` avec `ip_access_list.allowed_ip_addresses`) ; lecture avec `DESCRIBE RECIPIENT`.
- Droits : `CREATE RECIPIENT` si la liste est posée à la création, **owner** du recipient ensuite. Vider la liste rouvre l'accès depuis partout.
- Sans SecureConnect, l'IP access list protège **les endpoints OpenSharing**, pas le stockage : les URL de stockage restent joignables depuis n'importe quelle IP. Avec SecureConnect, elle s'applique aussi au stockage.

```bash
databricks recipients update --json='{
  "name": "rcp_partner_d2o",
  "ip_access_list": { "allowed_ip_addresses": ["203.0.113.10", "198.51.100.0/24"] }
}'
```

### SecureConnect : stockage Azure derrière un firewall
- But : partager des tables dont le compte ADLS Gen2 **refuse l'accès public**, sans ouvrir le firewall.
- Deux variantes documentées :
  - **Network Security Perimeter (NSP)** : ajouter au profil d'accès du stockage les service tags `AzureDatabricksServerless.<region>` et `AzureDatabricks`.
  - **NCC** (Network Connectivity Configuration) attaché au metastore, avec des **private endpoints** `blob` et `dfs` vers le compte de stockage.
- La consommation est facturée au fournisseur avec un identifiant `recipient_id` dans les données de facturation, ce qui permet la refacturation par partenaire.
- Statut de disponibilité non précisé dans la page lue (à vérifier).

## Couche 5 : surveiller, révoquer, maîtriser le coût
### Surveiller
- Événements d'audit du service `unityCatalog` : gestion (`createShare`, `updateSharePermissions`, `createRecipient`, `rotateRecipientToken`…) et lectures.
- L'événement de lecture dépend du mode d'accès :

| Scénario | Événement côté fournisseur |
|---|---|
| D2O par URL pré-signée, ou table **sans** historique vers D2D | `deltaSharingQueriedTable` (CDF : `deltaSharingQueriedTableChanges`) |
| Table **avec** historique vers D2D, ou D2O par cloud token | `generateTemporaryTableCredential` |
| Volume partagé | `generateTemporaryVolumeCredential` |

- Les refus dus à l'IP access list sont aussi journalisés.
- Ces événements sont **indisponibles via les diagnostic settings Azure** : on les lit dans **`system.access.audit`** (voir [04 — Audit](04-audit-logging-azure.md)).

```sql
SELECT event_time, action_name, user_identity.email,
       request_params.recipient_name, request_params.share
FROM system.access.audit
WHERE service_name = 'unityCatalog'
  AND (action_name LIKE 'deltaSharing%' OR action_name LIKE 'generateTemporary%')
  AND event_date >= current_date() - INTERVAL 7 DAYS;
```

### Révoquer
| Besoin | Action |
|---|---|
| Retirer **un destinataire** d'un share | `REVOKE SELECT ON SHARE s FROM RECIPIENT r` |
| Retirer **un asset** pour tout le monde | `ALTER SHARE s REMOVE TABLE t` |
| Token D2O compromis | Rotation avec expiration immédiate de l'ancien (`0`) |
| Fin de partenariat | `DROP RECIPIENT r` |
| Données à effacer chez le destinataire | Impossible à garantir : ce qui a été lu peut avoir été copié ; d'où la minimisation en amont |

- Attention : une **suppression en cascade** dans les tables sources (par exemple un `DROP` de schéma) contourne le share et casse les lectures des destinataires sans passer par `ALTER SHARE`.

### Coût et egress
- Même région Azure : pas d'egress. Cross-region ou cross-cloud : egress facturé au fournisseur ; option de **réplication** vers la région du destinataire pour les gros volumes lus souvent.
- Les vues dynamiques, materialized views, streaming tables et foreign tables partagées sont **matérialisées** ; le cache a un **TTL de 8 heures** par défaut (réglable par un account ou metastore admin, ou par recipient).
- Vues partagées : en D2D, le **destinataire** paie le serverless qui calcule la vue ; en D2O, c'est le **fournisseur**.

## Conventions de nommage et checklist
- Shares par domaine et usage : `shr_<domaine>_<partenaire>` ; recipients par partenaire et mode : `rcp_<partenaire>_d2d`, `rcp_<partenaire>_d2o`.
- Checklist avant `GRANT SELECT ON SHARE` :
  1. Le destinataire a-t-il un metastore UC ? Si oui, D2D.
  2. Chaque colonne partagée est-elle nécessaire ? Sinon, vue.
  3. Le destinataire doit-il voir toutes les lignes ? Sinon, partition ou vue dynamique avec `CURRENT_RECIPIENT`.
  4. L'historique contient-il des données purgées ? Si oui, `VACUUM` ou `WITHOUT HISTORY`.
  5. D2O : OIDC possible ? Sinon token à durée courte + IP access list.
  6. Stockage derrière firewall : SecureConnect configuré ?
  7. Owner du share et du recipient : un groupe.
  8. Requête d'audit planifiée sur `deltaSharing*` et `generateTemporary*`.

## Tableaux de comparaison / de décision
| L'énoncé dit… | Réponse |
|---|---|
| Chaque partenaire ne doit voir que ses lignes, un seul share | Partition `CURRENT_RECIPIENT().<prop>` ou vue dynamique `CURRENT_RECIPIENT('<prop>')` |
| La table a un row filter, on veut la partager | Impossible tel quel : vue dynamique |
| Partenaire Power BI, pas de secret longue durée | D2O **OIDC federation** avec Entra ID |
| Limiter l'accès D2O aux IP du partenaire | **IP access list** du recipient (100 max, IPv4) |
| Stockage ADLS sans accès public | **SecureConnect** (NSP ou NCC + private endpoints) |
| Déléguer la gestion des shares sans metastore admin | `CREATE SHARE`, `USE SHARE`, `SET SHARE PERMISSION`, `USE RECIPIENT` |
| Prouver qui a lu une table partagée | `system.access.audit` : `deltaSharingQueriedTable` ou `generateTemporaryTableCredential` selon le mode |
| Token D2O divulgué | `rotate-token <name> 0` |
| Les données supprimées ne doivent pas être lisibles via l'historique | `VACUUM` avant partage ou `WITHOUT HISTORY` |
| Partenaire interne dans le même metastore | Grants UC, pas de share |

| Mesure | Ce qu'elle protège | Ce qu'elle ne protège pas |
|---|---|---|
| Vue dynamique | Lignes et colonnes visibles | Une copie faite après lecture |
| IP access list | Endpoints OpenSharing D2O | Le stockage sans SecureConnect |
| OIDC federation | Fuite d'un secret long | Un compte Entra compromis chez le partenaire |
| `WITHOUT HISTORY` | Accès aux anciennes versions | Les données de la version courante |
| Audit | Traçabilité | Prévention (c'est un contrôle a posteriori) |

## Pièges d'examen
- **Partager une table à row filter ou column mask** : refusé. La sécurité par destinataire passe par une vue dynamique avec `CURRENT_RECIPIENT`.
- **Croire que l'ABAC protège le destinataire** : la politique ne s'applique pas au recipient, qui voit tout l'asset ; seul un owner exclu de la politique peut le partager.
- **Chercher les événements OpenSharing dans Log Analytics** : ils ne passent pas par les diagnostic settings, seulement par `system.access.audit`.
- **Bearer token « permanent »** : maximum un an ; les anciens tokens sans expiration expirent de force le 25/02/2027.
- **IP access list en D2D** : elle concerne les recipients D2O ; en D2D il n'y a pas de token à protéger.
- **Ajouter un schéma entier** pour aller vite : tout ce qui y sera créé plus tard est aussi partagé, avec historique.
- **Oublier le Delta log** : un partage `WITH HISTORY` par cloud token expose les données supprimées non purgées par `VACUUM`.
- **Ne chercher que `deltaSharingQueriedTable`** : une table partagée avec historique en D2D apparaît sous `generateTemporaryTableCredential`.
- **Faire du metastore admin l'opérateur des partages** : déléguer avec `CREATE SHARE`, `USE SHARE`, `SET SHARE PERMISSION`, `USE RECIPIENT`.
- **Tester sa vue dynamique en l'interrogeant directement** : impossible pour le fournisseur ; il faut se la partager.

## Questions flash
1. Quelle fonction SQL filtre une vue partagée selon le destinataire ?
<details><summary>Réponse</summary>

`CURRENT_RECIPIENT('<propriété>')`, qui lit une propriété posée par `ALTER RECIPIENT ... SET PROPERTIES`. Elle demande DBR 14.2 ou plus.
</details>

2. Peut-on partager une table qui porte un column mask posé avec `ALTER TABLE ... ALTER COLUMN ... SET MASK` ?
<details><summary>Réponse</summary>

Non. Les tables à row filter ou column mask ne sont pas partageables ; on partage une vue dynamique qui reproduit la logique avec `CURRENT_RECIPIENT`.
</details>

3. Une table protégée par une politique ABAC est partagée. Que voit le destinataire ?
<details><summary>Réponse</summary>

Tout l'asset : la politique ne gouverne pas le recipient. Le partage n'est possible que par un owner du share exclu de la politique.
</details>

4. Quelle est la durée maximale d'un bearer token D2O, et qui règle la durée par défaut ?
<details><summary>Réponse</summary>

Un an. La durée par défaut est un réglage du metastore modifié par un account admin.
</details>

5. Un token D2O a fuité. Quelle commande le neutralise immédiatement sans supprimer le recipient ?
<details><summary>Réponse</summary>

`databricks recipients rotate-token <name> 0` : un nouveau token est émis et l'ancien expire tout de suite.
</details>

6. Combien d'entrées peut contenir l'IP access list d'un recipient, et dans quel format ?
<details><summary>Réponse</summary>

100 adresses IP ou plages CIDR au maximum, en IPv4, en mode liste d'autorisation uniquement.
</details>

7. Le compte ADLS des tables partagées refuse l'accès public. Quelle fonctionnalité permet malgré tout le partage ?
<details><summary>Réponse</summary>

SecureConnect : soit un Network Security Perimeter avec les service tags `AzureDatabricksServerless.<region>` et `AzureDatabricks`, soit un NCC attaché au metastore avec des private endpoints `blob` et `dfs`.
</details>

8. Où lire l'événement `deltaSharingQueriedTable`, et pourquoi peut-il manquer pour une table lue en D2D ?
<details><summary>Réponse</summary>

Dans `system.access.audit` (service `unityCatalog`), pas via les diagnostic settings Azure. Une table partagée avec historique vers un destinataire Databricks est lue par cloud token : l'événement est alors `generateTemporaryTableCredential`.
</details>

9. Quels privilèges permettent d'accorder un share à un recipient sans être metastore admin ni owner ?
<details><summary>Réponse</summary>

`USE SHARE` et `SET SHARE PERMISSION` côté share, plus `USE RECIPIENT` côté recipient.
</details>

10. Pourquoi faire un `VACUUM` avant de partager `WITH HISTORY` une table purgée pour le RGPD ?
<details><summary>Réponse</summary>

Parce que la lecture par cloud token donne accès au répertoire de la table et au Delta log, y compris aux fichiers supprimés mais pas encore purgés.
</details>

## Points non confirmés
- Statut de disponibilité de **SecureConnect** (GA ou Preview) : non indiqué dans la page lue (à vérifier).
- Liste exacte des événements d'audit OpenSharing (`createShare`, `updateSharePermissions`, `rotateRecipientToken`…) : relevée dans la référence d'audit, très longue ; noms à reconfirmer avant l'examen (à vérifier).
- Répartition du coût des vues partagées (destinataire en D2D, fournisseur en D2O) : lue dans la documentation de partage de vues ; peut évoluer avec les offres serverless (à vérifier).

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/opensharing/ — vue d'ensemble OpenSharing (nouveau nom de Delta Sharing), D2D et D2O
- https://learn.microsoft.com/en-us/azure/databricks/opensharing/create-share — `WITH HISTORY` par défaut (DBR 16.2+), partitions et vues dynamiques `CURRENT_RECIPIENT`, ABAC et privileged user, cloud tokens et Delta log, metric views
- https://learn.microsoft.com/en-us/azure/databricks/opensharing/create-recipient — recipients D2D et D2O, propriétés
- https://learn.microsoft.com/en-us/azure/databricks/opensharing/access-list — IP access lists : 100 valeurs, IPv4, allow only, CLI, effet sans SecureConnect
- https://learn.microsoft.com/en-us/azure/databricks/opensharing/grant-access — privilèges pour accorder et révoquer un share
- https://learn.microsoft.com/en-us/azure/databricks/opensharing/set-up — activation par l'account admin, durée de vie des tokens, privilèges délégués, TTL de matérialisation 8 h
- https://learn.microsoft.com/en-us/azure/databricks/opensharing/audit-logs — événements de lecture selon le mode d'accès, erreurs journalisées
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-logs — indisponibilité des événements OpenSharing via les diagnostic settings
