# Révision express J-1 — AZ-104 Microsoft Azure Administrator

> Une page à relire la veille. Le détail est dans la [fiche de synthèse](fiche-synthese.md) et les topics.

## L'examen en 3 lignes

- **700 / 1000** pour réussir ; **100 min** de questions (120 min si des labs sont inclus) ; l'examen est **en anglais**.
- Format : QCM, études de cas, glisser-déposer, séries oui/non ; labs possibles mais non annoncés ; Microsoft Learn accessible pendant l'examen.
- Pondération : identités et gouvernance **20–25 %**, compute **20–25 %**, stockage 15–20 %, réseau 15–20 %, monitoring et sauvegarde 10–15 %.

## Les principes (un par topic)

| Topic | Le principe en une phrase | La question à se poser |
|---|---|---|
| [1. Identités et gouvernance](topics/01-identites-gouvernance.md) | Entra ID dit qui est qui, RBAC qui peut faire quoi et où, Policy et locks ce qui est permis, budgets ce que ça coûte. | Annuaire (rôle Entra), qui agit sur une ressource (RBAC), quelle configuration est permise (Policy), « personne ne supprime » (lock) ou argent (budget, Advisor) ? |
| [2. Stockage](topics/02-stockage.md) | Trois axes : qui entre (réseau, identité, SAS), combien de copies (redondance), combien de temps garder (niveaux, protection). | À quoi survivre, qui entre et pour combien de temps, à quelle fréquence lit-on ? Puis l'option **la moins chère** qui répond à tout. |
| [3. Compute](topics/03-compute.md) | Le service le moins cher qui coche toutes les exigences ; savoir ce qui se modifie après création ou impose de recréer. | Quel niveau **minimal** coche **toutes** les exigences ? L'action impose-t-elle de recréer, de désallouer ou de redémarrer ? |
| [4. Réseau virtuel](topics/04-reseau.md) | Chaque paquet suit trois décisions : le **DNS** choisit l'IP, la **route** choisit le chemin, le **NSG** autorise ou refuse. | Le problème porte-t-il sur le **nom** (DNS, zone liée), le **chemin** (route, peering non transitif) ou le **filtrage** (NSG, sonde) ? |
| [5. Monitoring et sauvegarde](topics/05-monitoring-sauvegarde.md) | Surveiller, c'est savoir et être prévenu ; protéger, c'est revenir en arrière (Backup) ou continuer ailleurs (Site Recovery). | Faut-il **savoir**, être **prévenu**, **revenir en arrière** ou **continuer ailleurs** ? Quel signal ou quelle charge l'énoncé cite-t-il ? |

## Les 20 chiffres clés

| Chiffre | Ce que c'est |
|---|---|
| 30 jours | Restauration d'un user ou d'un groupe Entra supprimé |
| 1 ou 2 | Méthodes requises pour SSPR (admins : toujours 2, two-gate) |
| 50 | Tags par ressource, RG ou abonnement (15 pour certaines ressources) |
| 10 000 et 6 | Management groups par tenant ; niveaux sous la racine |
| 7 jours | Vie maximale d'un user delegation SAS (clé de délégation) |
| 5 | Stored access policies max par conteneur, partage, file ou table |
| 30 / 90 / 180 jours | Durée minimale facturée Cool / Cold / Archive |
| 1–365 jours | Rétention du soft delete (blobs, conteneurs, partages) ; 7 par défaut |
| 99,95 % / 99,99 % / 99,9 % | SLA availability set (2 VM+) / zones (2 zones+) / VM seule tout en Premium SSD ou Ultra |
| 3 FD, 20 UD | Fault et update domains max d'un availability set (5 UD par défaut), figés à la création |
| 3 / 10 / 30 / 100 | Instances max App Service : Basic / Standard / Premium v2+ / Isolated v2 |
| 5 / 20 | Slots hors production : Standard / Premium et Isolated (Basic : aucun) |
| 2 h, 12 par jour | Sauvegarde custom App Service : intervalle minimal et maximum quotidien, tous niveaux |
| 5 | Adresses réservées par sous-réseau : /24 → 251, /26 → 59, /27 → 27, /29 → 3 |
| 100 à 4096 | Priorités NSG custom (le plus petit numéro gagne) ; défaut : 65000 VNet, 65001 AzureLoadBalancer, 65500 Deny all |
| /26 | Taille minimale de `AzureBastionSubnet` |
| 1 | Zone DNS privée avec autoregistration par VNet |
| 93 / 90 jours | Rétention des métriques de plateforme / de l'activity log gratuit |
| 4, 6, 8, 12, 24 h | Fréquences de la politique Enhanced (Standard : 1 sauvegarde par jour) |
| 14 → 180 jours | Soft delete du coffre de sauvegarde : 14 gratuits, extensible jusqu'à 180 |

## Les 10 pièges majeurs

1. **Piège** : spoke1 et spoke2 sont appairés au hub, donc ils se joignent → **Réponse** : le peering n'est jamais transitif ; peering direct, ou NVA/Firewall + UDR + IP forwarding.
2. **Piège** : une Policy **Deny** corrige les ressources existantes → **Réponse** : Deny bloque le nouveau ; corriger l'existant = **Modify** ou **DINE** + **remediation task**.
3. **Piège** : un rôle Azure (ou Contributor) suffit pour l'annuaire ou les droits → **Réponse** : mots de passe, licences, groupes = **rôle Entra** ; attribuer un rôle ou poser un lock = **Owner** ou **UAA**.
4. **Piège** : un Global Administrator voit les abonnements → **Réponse** : aucun droit RBAC par défaut ; il doit **élever son accès** (UAA à la racine `/`).
5. **Piège** : **Basic** pour des slots ou de l'autoscale App Service → **Réponse** : **Standard** minimum (Basic suffit pour TLS, VNet integration, backup).
6. **Piège** : *Move* déplace une VM vers une autre région → **Réponse** : *Move* change RG ou abonnement, jamais la région ; région = **Azure Resource Mover** (ou ASR).
7. **Piège** : **GRS** pour lire la région secondaire sans failover → **Réponse** : **RA-GRS / RA-GZRS** ; avec la perte d'une zone en plus → RA-GZRS.
8. **Piège** : une stored access policy révoque un account SAS ou un user delegation SAS → **Réponse** : service SAS seulement ; account SAS = régénérer la clé ; user delegation = révoquer les clés de délégation.
9. **Piège** : une règle Deny à 200 bloque une Allow à 100 → **Réponse** : le plus petit numéro gagne ; en entrée, NSG du **sous-réseau** puis de la **NIC**, un Allow aux deux.
10. **Piège** : blobs ou disques managés dans un Recovery Services vault → **Réponse** : **Backup vault** ; VM, SQL dans une VM, Azure Files, MARS = **Recovery Services vault**.

## Les noms qui ont changé

| Ancien nom | Nom actuel |
|---|---|
| Azure Active Directory (Azure AD) | **Microsoft Entra ID** |
| Log Analytics agent (MMA/OMS), retiré le 31/08/2024 | **Azure Monitor Agent (AMA)** + DCR |
| Action rule | **Alert processing rule** |
| Backup center, puis Azure Business Continuity Center | **Resiliency** |
| NSG flow logs (plus de création au 30/09/2027) | **VNet flow logs** + Traffic analytics |
| Connection monitor (classic), Network Performance Monitor | **Connection monitor** |
| IP publiques et Load Balancers **Basic**, retirés le 30/09/2025 | SKU **Standard** |
| ADE (Azure Disk Encryption), retrait le 15/09/2028 | **Encryption at host** |

## Réflexes du jour J

- Étude de cas : lire **d'abord la question**, puis chercher l'exigence dans le scénario.
- Séries oui/non et études de cas : **pas de retour en arrière** ; décider avant de valider. La pause ne stoppe pas le chrono.
- Prendre l'option **la moins chère** ou le niveau **minimal** qui coche **toutes** les exigences.
- Éliminer d'office toute réponse « Basic SKU », « MMA », « NSG flow logs » ou « classic » pour un nouveau déploiement.
- Microsoft Learn est lent : seulement pour un chiffre ou une syntaxe précise. Choix multiples et ordonnancement : souvent des points seulement si **tout** est juste.
