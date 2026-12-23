# Stickers — AZ-104 Microsoft Azure Administrator

> Un post-it par topic : ce qu'il y a à apprendre, ce qu'il ne faut pas oublier. Une minute par sticker. Le détail est dans chaque topic.

| # | Topic | Poids |
|---|---|---|
| [01](#topic-01) | Identités et gouvernance | 20–25 % |
| [02](#topic-02) | Stockage | 15–20 % |
| [03](#topic-03) | Compute | 20–25 % |
| [04](#topic-04) | Réseau virtuel | 15–20 % |
| [05](#topic-05) | Monitoring et sauvegarde | 10–15 % |

---

<a id="topic-01"></a>
## 01 · Identités et gouvernance

> **Le principe** : Entra ID dit qui est qui, RBAC qui peut faire quoi et où, Policy et locks ce qui est permis, budgets ce que ça coûte.

```mermaid
mindmap
  root((Identités et gouvernance))
    Entra ID
      Choisir groupe Security ou M365
      Licencier par groupe dynamique
      Configurer B2B et SSPR
    Azure RBAC
      Distinguer rôle Entra et Azure
      Choisir Owner, Contributor ou UAA
      Lire les droits effectifs hérités
      Créer un rôle custom JSON
    Gouvernance
      Choisir deny ou remédiation
      Poser CanNotDelete ou ReadOnly
      Hériter les tags par Policy
      Distinguer move et changement tenant
    Coûts
      Créer budget Actual ou Forecasted
      Agir via action group
      Lire les recommandations Advisor
```

**À ne pas oublier**
- Rôles, locks et policies : **Owner** ou **UAA**, jamais **Contributor** (RBAC Administrator : rôles ; Resource Policy Contributor : policies).
- Group-based licensing **ignore les groupes imbriqués** ; une attribution directe sans **usage location** échoue.
- SSPR : **un seul groupe** dans le portail ; admins en **two-gate** : 2 méthodes, **pas de questions de sécurité**.
- Un **CanNotDelete** sur une ressource bloque la suppression de **tout son RG** ; ReadOnly bloque `listKeys`, pas les données.
- Tags : **50 max**, **non hérités** ; ni tag ni lock sur un **management group**.
- Un *move* **change l'ID**, garde la **région**, perd les attributions ; *Change directory* efface RBAC et rôles custom.
- Un budget **notifie seulement** (données sous **8–24 h**) : pour désallouer, **action group** + runbook ou Logic App.

**Phrase-clé** : « Policy = QUOI, RBAC = QUI, Lock = PAS TOUCHE »

→ [Topic complet](topics/01-identites-gouvernance.md)

---

<a id="topic-02"></a>
## 02 · Stockage

> **Le principe** : un compte de stockage se règle sur trois axes : qui entre (réseau, identité, SAS), combien de copies (redondance), combien de temps garder (niveaux, protection).

```mermaid
mindmap
  root((Stockage Azure))
    Accès
      Choisir le bon type SAS
      Révoquer policy, clé ou délégation
      Choisir VNet rule ou private endpoint
      Régler Azure Files par identité
    Compte
      Choisir la redondance minimale
      Distinguer SKU et conversion
      Préparer object replication
      Chiffrer avec CMK ou infrastructure
    Données
      Choisir Hot Cool Cold Archive
      Réhydrater sans frais anticipés
      Associer soft delete et versioning
      Écrire une règle lifecycle
```

**À ne pas oublier**
- **User delegation SAS** : **7 jours** max, marche même Shared Key désactivé ; stored access policy = **service SAS** seulement, **5 max**.
- **Archive** refusé en ZRS, GZRS, RA-GZRS, jamais niveau par défaut ; durées minimales **30 / 90 / 180 jours** (Cool / Cold / Archive).
- Lire le secondaire sans failover = **RA-** ; LRS ↔ ZRS = **conversion** sous **72 h**, pas un changement de SKU.
- Pare-feu : une **IP rule** ne voit pas la **même région**, refuse les IP privées ; un **SAS ne contourne jamais** le pare-feu.
- Le **lifecycle ne réhydrate jamais** ; `prefixMatch` commence par le **nom du conteneur** ; l'action **la moins chère** gagne.
- Snapshots de partage **supprimés avec le partage** ; contre la suppression du compte, seul un **lock CanNotDelete** protège.
- Entra Kerberos : **pas Linux** ; un **SAS ne monte pas** un partage ; port **445**, **SMB 3.x** hors Azure.

**Phrase-clé** : « La pièce, le quartier, la ville »

→ [Topic complet](topics/02-stockage.md)

---

<a id="topic-03"></a>
## 03 · Compute

> **Le principe** : prendre le service le moins cher qui coche toutes les exigences, et savoir ce qui se modifie après création ou impose de recréer.

```mermaid
mindmap
  root((Compute AZ-104))
    ARM et Bicep
      Lire et modifier un template
      Choisir Incremental ou Complete
      Exporter RG ou historique
      Convertir avec decompile ou build
    VM
      Choisir zones ou availability set
      Redimensionner ou désallouer
      Choisir le type de disque
      Activer encryption at host
    Conteneurs
      Choisir ACI ou Container Apps
      Choisir la SKU ACR
      Régler le scale to zero
    App Service
      Choisir le niveau minimal
      Mapper un domaine personnalisé
      Configurer slots et swap
      Distinguer VNet integration et private endpoint
```

**À ne pas oublier**
- **Basic** suffit pour TLS, VNet integration, backup, private endpoint ; slots et autoscale exigent **Standard**.
- La **VNet integration** est **sortante** ; l'entrant privé passe par un **private endpoint**.
- Un **resize redémarre** la VM ; taille absente de la liste → **désallouer** ; *Move* ne change jamais la **région** (Resource Mover).
- **Ultra / Premium SSD v2** jamais en disque OS ; un disque s'agrandit mais ne se **réduit jamais**.
- Encryption at host : VM **désallouée**, **impossible après ADE** ; chiffre aussi disque temporaire et caches, ce que SSE ne fait pas.
- Container Apps : règles **CPU/mémoire ne descendent pas à 0** ; ACI sans autoscale, restart policy **Always** par défaut.
- Backup custom : **2 h minimum, 12 par jour**, quel que soit le niveau ; apex = enregistrement **A** + TXT `asuid`, jamais CNAME.

**Phrase-clé** : « Set = rack, Zone = bâtiment »

→ [Topic complet](topics/03-compute.md)

---

<a id="topic-04"></a>
## 04 · Réseau virtuel

> **Le principe** : chaque paquet suit trois décisions : le DNS choisit l'IP, la route choisit le chemin, le NSG autorise ou refuse le passage.

```mermaid
mindmap
  root((Réseau Azure))
    VNet et IP
      Calculer les IP utilisables
      Donner une sortie NAT gateway
    Peering et routage
      Contourner la non-transitivité
      Régler le gateway transit
      Trouver la route gagnante
    NSG et ASG
      Lire priorités et règles par défaut
      Suivre sous-réseau puis NIC
    Accès privé et DNS
      Choisir service ou private endpoint
      Lier la zone privatelink
      Choisir la SKU Bastion
      Créer un alias à l'apex
    Load Balancer
      Dépanner la sonde puis NSG
      Placer HA ports sur ILB
    Network Watcher
      IP flow verify pour la règle
      Next hop pour la route
```

**À ne pas oublier**
- **5 IP réservées** par sous-réseau : /29 = **3**, /27 = **27**, /26 = **59** ; GatewaySubnet **/27**, AzureBastionSubnet **/26**.
- Peering **non transitif** ; *Allow forwarded traffic* se coche côté VNet qui **reçoit** ; *Use remote gateways* refusé si le spoke a sa passerelle.
- Route table sur le **sous-réseau**, jamais une NIC ; à préfixe égal **UDR > BGP > système** ; next hop passerelle = **VPN seulement**.
- NSG : **plus petit numéro gagne** ; entrant sous-réseau puis NIC, **sortant NIC puis sous-réseau** ; ne jamais bloquer `AzureLoadBalancer`.
- Private endpoint : **un par sous-ressource** (blob et file = 2) ; sans zone `privatelink` liée, le nom résout l'**IP publique**.
- **Pas de CNAME à l'apex** ; autoregistration vers **une seule** zone privée par VNet ; le DNS Azure ne traverse pas le peering.
- Nouveau VNet (API après le **31/03/2026**) : **sous-réseau privé**, sortie par **NAT gateway** ; IP et LB **Basic retirés**.

**Phrase-clé** : « L'ami de mon ami n'est pas mon ami »

→ [Topic complet](topics/04-reseau.md)

---

<a id="topic-05"></a>
## 05 · Monitoring et sauvegarde

> **Le principe** : surveiller, c'est savoir et être prévenu (métriques, logs, alertes) ; protéger, c'est pouvoir revenir en arrière (Backup) ou continuer ailleurs (Site Recovery).

```mermaid
mindmap
  root((Monitor et Backup))
    Monitor et insights
      Choisir métrique ou log
      Créer un diagnostic setting
      Collecter l'OS avec AMA DCR
    Alertes
      Choisir metric, log ou activity
      Brancher un action group
      Supprimer via processing rule
    Coffres
      Choisir RSV ou Backup vault
      Choisir Standard ou Enhanced
    Restauration
      Choisir l'option de restauration
      Restaurer en région appairée
    Site Recovery
      Enchaîner failover, commit, re-protect
      Choisir Latest ou Latest processed
    Rapports backup
      Router les alertes intégrées
      Activer les Backup Reports
```

**À ne pas oublier**
- Blobs, disques managés, PostgreSQL, AKS → **Backup vault** ; VM, SQL en VM, **Azure Files**, MARS, ASR → **Recovery Services vault**.
- Coffre de sauvegarde dans la **même région** que la source ; coffre ASR **hors de la région source**.
- Redondance du coffre **figée à la première sauvegarde** ; CRR = **GRS + option**, en *Create VM* ou *Restore disks* seulement.
- Pas de **diagnostic setting**, pas de resource log ; destination Storage ou Event Hubs dans la **même région** que la ressource.
- Activity log alert **stateless**, fermée à la main ; metric alert résolue après **3 évaluations OK** ; alerte supprimée **reste visible**.
- **Premium SSD v2 / Ultra** → politique **Enhanced**, sans retour en Standard ; soft delete **14 jours** gratuits, jusqu'à **180**.
- ASR : **Commit** puis **Re-protect** avant le failback ; *Latest processed* = **RTO le plus court**.

**Phrase-clé** : « Backup remonte le temps, Site Recovery change de lieu »

→ [Topic complet](topics/05-monitoring-sauvegarde.md)

---
