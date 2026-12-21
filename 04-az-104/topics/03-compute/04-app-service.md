# App Service — AZ-104
> Fiche détaillée du sujet « App Service » de la mind map de [03 — Compute](../03-compute.md). Domaine officiel : **Deploy and manage Azure compute resources (20–25 %)** — sous-partie *Create and configure Azure App Service* (provisionner un plan App Service, configurer son scaling, créer une App Service, configurer certificats et TLS, mapper un nom DNS personnalisé existant, configurer la sauvegarde, les paramètres réseau et les slots de déploiement).

## L'essentiel en 5 lignes
- Le **plan** = les machines qui hébergent les apps ; son **niveau** fixe les fonctions disponibles, et toutes ses apps scalent ensemble.
- Niveaux minimaux : **Basic** pour TLS, VNet integration et backup ; **Standard** pour slots et autoscale ; **Premium** pour automatic scaling, 20 slots, 30 instances.
- Domaine (pas en Free) : **CNAME** pour un sous-domaine, **A** pour l'apex, **TXT `asuid`** pour prouver ; le certificat managé gratuit n'accepte pas de wildcard.
- **Backup** dès Basic : automatique toutes les heures, ou custom (2 h minimum, 12 par jour, 10 Go) ; restaurer arrête l'app : passer par un slot.
- **Swap** : préchauffe la source puis échange le routage, sans coupure ; domaines, TLS, scale, identités, VNet integration et réglages cochés restent sur leur slot.

## Plan App Service : niveaux et scaling

### Niveaux et limites

| Niveau | Catégorie | Instances max | Slots (hors prod) | Domaine perso | TLS | Autoscale |
|---|---|---|---|---|---|---|
| Free F1 | partagé | 1 (partagée) | — | **non** | non | non |
| Shared D1 (Windows) | partagé | 1 (partagée) | — | oui | non | non |
| **Basic** B1–B3 | dédié | **3** | — | oui (500) | SNI illimité | non (manuel) |
| **Standard** S1–S3 | dédié | **10** | **5** | oui | SNI + 1 IP SSL | **oui** |
| **Premium** v2 / v3 / v4 | dédié | **30** (v1 : 20) | **20** | oui | SNI + 1 IP SSL | oui + automatic scaling |
| **Isolated v2** (ASE v3) | isolé | **100** | 20 | oui | oui | oui |

| Fonction | Niveau minimal |
|---|---|
| Domaine personnalisé | Shared (Windows) |
| TLS sur domaine, certificat managé gratuit, Always On | **Basic** |
| VNet integration, private endpoint (100 par app), backup | **Basic** |
| Slots de déploiement, autoscale par règles | **Standard** |
| Automatic scaling, plus de 5 slots, plus de 10 instances | **Premium v2/v3/v4** |
| Isolement réseau complet, plus de 30 instances | **Isolated v2** |

- Free : 60 minutes CPU par jour ; Shared : 240 minutes ; Linux n'existe pas en Shared.
- Une app appartient à **un** plan, dans la région du plan ; on peut la déplacer vers un autre plan du même groupe de ressources et de la même région (même webspace).
- Descendre de niveau échoue si les apps utilisent une fonction absente du niveau cible (exemple : plus de slots que le niveau cible n'en permet).

```bash
az appservice plan create -g rg-web -n plan-web --sku S1 --is-linux --number-of-workers 2
az webapp list-runtimes --os linux -o table
az webapp create -g rg-web -p plan-web -n app-contoso01 --runtime "NODE:22-lts"
az appservice plan update -g rg-web -n plan-web --sku P1V3      # scale up
```

```powershell
New-AzAppServicePlan -ResourceGroupName rg-web -Name plan-web -Location francecentral -Tier Standard -NumberofWorkers 2 -WorkerSize Small
New-AzWebApp -ResourceGroupName rg-web -Name app-contoso01 -AppServicePlan plan-web -Location francecentral
```

### Réseau : VNet integration (Basic+), private endpoint, restrictions d'accès
- **VNet integration = trafic sortant** de l'app vers le VNet (bases privées, private endpoints, VNet appairés, ExpressRoute) ; aucun accès entrant privé.
- Disponible à partir de **Basic** ; VNet dans la **même région** que l'app.
- Sous-réseau **dédié**, **délégué** à `Microsoft.Web/serverFarms` ; /28 minimum pour un sous-réseau existant, /27 minimum s'il est créé par le portail, **/26 recommandé** (une IP par instance, doublée pendant un scale up/down).
- **2 intégrations** par plan, **1** par app ; NSG (règles sortantes), UDR et NAT Gateway s'appliquent au sous-réseau.
- Réglage **Outbound internet traffic** / *Route All* (`vnetRouteAllEnabled`) : tout le sortant passe par le VNet.
- DNS : zones DNS privées liées au VNet. Liens : [VNet et sous-réseaux](../04-reseau/01-vnet-sous-reseaux.md), [DNS](../04-reseau/06-dns.md).

| Sens | Fonction | À retenir |
|---|---|---|
| Entrant public filtré | **Access restrictions** | règles Allow/Deny par priorité : IP/CIDR, service tag, sous-réseau (service endpoint), en-têtes HTTP ; règles séparées pour le site SCM (Kudu) |
| **Entrant privé** | **Private endpoint** | IP privée dans un VNet ; les access restrictions ne s'appliquent pas à ce trafic. Lien : [Accès privé](../04-reseau/05-acces-prive.md) |
| **Sortant** | **VNet integration** | sous-réseau délégué, même région |
| Sortant vers on-prem sans VNet | Hybrid Connections | relais par port TCP |

```bash
az webapp vnet-integration add -g rg-web -n app-contoso01 --vnet vnet-app --subnet snet-appsvc
az webapp config access-restriction add -g rg-web -n app-contoso01 \
  --rule-name allow-office --action Allow --ip-address 203.0.113.0/24 --priority 100
az network private-endpoint create -g rg-web -n pe-app \
  --vnet-name vnet-app --subnet snet-pe \
  --private-connection-resource-id $(az webapp show -g rg-web -n app-contoso01 --query id -o tsv) \
  --group-id sites --connection-name pe-app-conn
```

### Scale out : manuel, autoscale (Standard+)

| Méthode de scale out | Niveau | Portée | Déclenchement |
|---|---|---|---|
| **Manuel** | Basic+ | tout le plan | nombre d'instances fixé |
| **Autoscale** (Azure Monitor) | **Standard+** | tout le plan | règles sur métriques (CPU, mémoire, file HTTP…) et plannings |
| **Automatic scaling** | **Premium v2/v3/v4** | **par app** | trafic HTTP, géré par la plateforme |

- **Scale up** = changer de niveau ou de taille ; **scale out** = ajouter des instances.
- Autoscale : profil min/max/défaut, règles par paires (scale-out et scale-in), jusqu'à 20 profils et 10 règles par profil ; alertes dans [Azure Monitor](../05-monitoring-sauvegarde/01-azure-monitor.md).

```bash
az monitor autoscale create -g rg-web --resource plan-web \
  --resource-type Microsoft.Web/serverfarms --name as-plan-web \
  --min-count 2 --max-count 8 --count 2
az monitor autoscale rule create -g rg-web --autoscale-name as-plan-web \
  --condition "CpuPercentage > 70 avg 10m" --scale out 1
az monitor autoscale rule create -g rg-web --autoscale-name as-plan-web \
  --condition "CpuPercentage < 30 avg 10m" --scale in 1
```

### Automatic scaling (Premium v2–v4)
- Scale out piloté par le **trafic HTTP**, sans règle à écrire ; **un seul** mode de scale out actif par plan.
- Réglages : **maximum burst** (plafond du plan, jusqu'à 30), **always ready instances** par app (≥ 1), **prewarmed instances** (1 par défaut).
- Désactive l'**ARR affinity** ; incompatible avec des Function Apps dans le même plan ; ne s'applique pas au trafic des slots.

```bash
az appservice plan update -g rg-web -n plan-web --elastic-scale true --max-elastic-worker-count 10
az webapp update -g rg-web -n app-contoso01 --minimum-elastic-instance-count 2 --prewarmed-instance-count 1
```

## Domaine personnalisé : CNAME, A et TXT

### Enregistrements à créer

| Cas | Mappage | Vérification |
|---|---|---|
| Sous-domaine `www.contoso.com` | **CNAME** `www` → `app-contoso01.azurewebsites.net` (recommandé) ou **A** vers l'IP entrante | **TXT** `asuid.www` = ID de vérification du domaine |
| Apex `contoso.com` | **A** `@` → IP entrante de l'app (pas de CNAME à l'apex) | **TXT** `asuid` |
| Wildcard `*.contoso.com` | **CNAME** `*` | **TXT** `asuid` |
| Migration sans coupure | TXT seul d'abord, puis bascule du CNAME/A | TXT `asuid.<sous-domaine>` |

- Niveau payant requis (pas Free) ; seules les zones DNS **publiques** sont prises en charge.
- L'ID de vérification se lit dans **Custom domains** (Custom Domain Verification ID) ; le TXT n'est pas strictement obligatoire mais **fortement recommandé** contre le *subdomain takeover*.
- L'IP entrante peut changer (suppression/recréation, changement de webspace) : préférer le CNAME quand c'est possible.

```bash
az webapp show -g rg-web -n app-contoso01 --query customDomainVerificationId -o tsv
az network dns record-set cname set-record -g rg-dns -z contoso.com -n www -c app-contoso01.azurewebsites.net
az network dns record-set txt add-record -g rg-dns -z contoso.com -n asuid.www -v <verification-id>
az webapp config hostname add -g rg-web --webapp-name app-contoso01 --hostname www.contoso.com
```

## Certificats et TLS

### Options de certificat

| Option | Coût | Niveau | Wildcard | Exportable | Renouvellement |
|---|---|---|---|---|---|
| **App Service managed certificate** | gratuit | Basic+ | **non** | **non** | automatique |
| App Service certificate | payant (émis par GoDaddy) | Basic+ | oui (SKU wildcard) | oui (secret Key Vault) | automatique, par an |
| Import depuis **Key Vault** | selon l'émetteur | Basic+ | oui | — | synchronisation auto sous 24 h |
| Upload **PFX** privé | selon l'émetteur | Basic+ | oui | — | manuel |
| Certificat public `.cer` | — | Basic+ | — | — | manuel (pour les appels sortants) |

Contraintes du certificat managé :
- Émis par DigiCert ; un certificat gratuit par domaine ; domaine de 64 caractères max.
- Pas de wildcard, pas de DNS privé, non exportable, pas disponible en ASE.
- **Apex** : enregistrement **A**, app accessible depuis Internet (pas de restrictions d'accès), incompatible avec Traffic Manager.
- **Sous-domaine** : CNAME **directement** vers `<app>.azurewebsites.net`.
- Si la zone a des enregistrements CAA : ajouter `0 issue digicert.com`.

Import depuis Key Vault :
- Donner au fournisseur de ressources App Service (`Microsoft.Azure.WebSites`, application `abfa0a7c-a6b6-4736-8310-5855508787cd`) le rôle **Key Vault Certificate User**, ou une access policy *Get* sur secrets et certificats.
- Les certificats importés sont partagés dans le **webspace** (groupe de ressources + région + OS).

PFX uploadé : protégé par mot de passe, chaîne complète (intermédiaires et racine) ; pour un binding TLS, EKU *Server Authentication* et émis par une autorité de confiance. Jusqu'à 1 000 certificats privés par webspace.

### Bindings et TLS
- **SNI SSL** : plusieurs bindings, navigateurs modernes ; **IP SSL** : un binding par IP dédiée (Standard+).
- **HTTPS Only** redirige HTTP vers HTTPS ; **version TLS minimale** par défaut **1.2** ; **1.3** pris en charge ; 1.0/1.1 seulement pour compatibilité.
- *Minimum TLS cipher suite* (Basic+) ; TLS de bout en bout front-end → worker ; certificats client (mTLS) possibles.

```bash
az webapp config ssl create -g rg-web -n app-contoso01 --hostname www.contoso.com      # certificat managé
az webapp config ssl import -g rg-web -n app-contoso01 --key-vault kv-web --key-vault-certificate-name cert-contoso
az webapp config ssl upload -g rg-web -n app-contoso01 --certificate-file ./contoso.pfx --certificate-password <mdp>
az webapp config ssl bind -g rg-web -n app-contoso01 --certificate-thumbprint <thumbprint> --ssl-type SNI
az webapp update -g rg-web -n app-contoso01 --https-only true
az webapp config set -g rg-web -n app-contoso01 --min-tls-version 1.2
```

## Sauvegarde (Basic et plus)

### Automatique ou custom

| | Automatique | Custom |
|---|---|---|
| Niveaux | Basic, Standard, Premium, Isolated | Basic, Standard, Premium, Isolated |
| Configuration | aucune ; ne peut pas être arrêtée | compte de stockage + conteneur (accès **SAS**, identité managée non prise en charge) |
| Fréquence | toutes les heures, non configurable | manuelle ou planifiée : toutes les **2 h** au minimum et **12 sauvegardes par jour** au plus (manuelles + planifiées), quel que soit le niveau |
| Rétention | 30 jours, non modifiable | 0 à 30 jours ou illimitée ; sauvegarde à la demande conservée indéfiniment |
| Stockage | plateforme, même datacenter que l'app (pas un plan de reprise) | compte de stockage choisi |
| Taille max | 30 Go | **10 Go** dont 4 Go de base liée |
| Téléchargeable | non | oui (fichiers dans le compte de stockage) |
| Base liée | non | option retirée des nouvelles configurations ; les configurations existantes la sauvegardent jusqu'au **31 mars 2028** |
| Partielle | non | oui, fichier `_backup.filter` dans `%HOME%\site\wwwroot` |
| Par le VNet | — | oui (compte de stockage derrière pare-feu) |

- En **Basic**, seul le slot **production** est sauvegardé.
- Base liée : retrait de l'option pour MySQL et PostgreSQL en novembre 2025, pour Azure SQL et SQL Server en avril 2026 ; MySQL et PostgreSQL **Flexible Server** ne sont pas pris en charge ; impossible aussi via VNet. Utiliser les sauvegardes natives des bases.
- Rétention automatique : jours 1 à 3, toutes les sauvegardes horaires ; jours 4 à 14, une sur trois ; jours 15 à 30, une sur six.
- Au-delà de 10 Go (ou 4 Go de base), la sauvegarde custom échoue : exclure des fichiers avec `_backup.filter`.
- Chaque sauvegarde est **complète**, pas incrémentale.
- **Non restauré** : fonctions réseau, authentification, identités managées, domaines personnalisés, TLS, scale, slots.
- Restaurer **arrête** l'app ou le slot cible et écrase ses fichiers : restaurer vers un **slot** de préproduction, vérifier, puis **swap**.
- Ne pas confondre avec Azure Backup des VM : [Coffres](../05-monitoring-sauvegarde/04-coffres.md).

```bash
az webapp config backup create -g rg-web --webapp-name app-contoso01 \
  --container-url "https://stbackup.blob.core.windows.net/webbackups?<sas>" --backup-name bk-manual
az webapp config backup update -g rg-web --webapp-name app-contoso01 \
  --container-url "https://stbackup.blob.core.windows.net/webbackups?<sas>" \
  --frequency 2h --retain-one true --retention 10
az webapp config backup list -g rg-web --webapp-name app-contoso01 -o table
az webapp config snapshot list -g rg-web -n app-contoso01        # sauvegardes automatiques
az webapp config snapshot restore -g rg-web -n app-contoso01 --time <horodatage> --slot staging
```

## Slots de déploiement

### Créer et utiliser un slot
- **Standard** (5 slots hors production), **Premium** et **Isolated** (20).
- Un slot est une app live avec son nom d'hôte : `app-contoso01-staging.azurewebsites.net` (nom du site 40 caractères max, nom du slot 19).
- Un nouveau slot est **vide** ; on peut cloner la **configuration** d'un autre slot (app settings, connection strings, version du langage, WebSockets, version HTTP, 32/64 bits), pas le contenu.
- Les slots partagent les instances du plan : scaler le plan scale tous les slots.
- Trafic en production vers un slot : 0 % par défaut.

```bash
az webapp deployment slot create -g rg-web -n app-contoso01 --slot staging --configuration-source app-contoso01
az webapp deployment slot list -g rg-web -n app-contoso01 -o table
```

```powershell
New-AzWebAppSlot -ResourceGroupName rg-web -Name app-contoso01 -Slot staging
Switch-AzWebAppSlot -ResourceGroupName rg-web -Name app-contoso01 -SourceSlotName staging -DestinationSlotName production
```

### Swap sans coupure
Étapes du swap (source = staging, cible = production) :
1. Les réglages **collants** de la cible sont appliqués aux instances de la source.
2. Toutes les instances de la source **redémarrent** (fin de la phase 1 en *swap with preview*).
3. Initialisation du cache local, si activé.
4. **Préchauffage** : requête HTTP sur `/` ou chemins `applicationInitialization` ; réglages `WEBSITE_SWAP_WARMUP_PING_PATH` et `WEBSITE_SWAP_WARMUP_PING_STATUSES`.
5. **Échange du routage** : la source devient la production, sans requête perdue.
6. L'ancienne production (désormais dans le slot source) reçoit les réglages de la source et redémarre.

- Toujours **cibler la production** ; **rollback** = refaire le swap.
- **Swap with preview** (`--action preview`, puis `swap` ou `reset`) : pause après la phase 1 pour tester ; indisponible si l'authentification App Service est activée.
- **Auto swap** : swap automatique après chaque déploiement sur le slot ; pas sur Linux ni Web App for Containers.
- **Routage d'une part du trafic** vers un slot (tests en production) : cookie `x-ms-routing-name`, paramètre `?x-ms-routing-name=staging`.

```bash
az webapp deployment slot swap -g rg-web -n app-contoso01 --slot staging --target-slot production
az webapp deployment slot swap -g rg-web -n app-contoso01 --slot staging --action preview
az webapp deployment slot swap -g rg-web -n app-contoso01 --slot staging --action swap
az webapp deployment slot swap -g rg-web -n app-contoso01 --slot staging --action reset
az webapp deployment slot auto-swap -g rg-web -n app-contoso01 --slot staging --auto-swap-slot production
az webapp traffic-routing set -g rg-web -n app-contoso01 --distribution staging=15
```

### Réglages échangés ou collants au slot

| Échangé (suit le code) | Non échangé (reste attaché au slot) |
|---|---|
| Version du langage, 32/64 bits, WebSockets | **Domaines personnalisés** |
| **App settings et connection strings** non marqués collants | Certificats non publics et réglages TLS |
| Stockage monté non marqué collant | **Scale**, **identités managées**, **VNet integration** |
| Handler mappings, path mappings | Endpoints de publication |
| Certificats publics | Planificateurs WebJobs |
| Contenu WebJobs | HTTPS Only, version TLS, certificats client (*) |
| Hybrid connections, service endpoints, Azure CDN | Restrictions d'IP (*), Always On (*), CORS (*), logs de diagnostic (*) |
| — | Réglages `*_EXTENSION_VERSION`, réglages Service Connector |

(*) échangeables si `WEBSITE_OVERRIDE_PRESERVE_DEFAULT_STICKY_SLOT_SETTINGS=0` est défini sur **tous** les slots (tout ou rien).

- Rendre un réglage collant : case **Deployment slot setting** dans le portail, ou `--slot-settings` en CLI.

```bash
az webapp config appsettings set -g rg-web -n app-contoso01 --slot staging --slot-settings ENV_NAME=staging
az webapp config appsettings set -g rg-web -n app-contoso01 --slot staging --settings FEATURE_X=on
```

```powershell
Set-AzWebAppSlotConfigName -ResourceGroupName rg-web -Name app-contoso01 -AppSettingNames ENV_NAME
```

## Tableaux de comparaison / de décision

### Quel niveau minimal ?

| Exigence | Niveau |
|---|---|
| Domaine personnalisé + HTTPS au moindre coût | Basic |
| Accès privé à une base via VNet | Basic (VNet integration) |
| Préproduction avec swap | Standard |
| Autoscale par CPU ou planning | Standard |
| Scale out automatique par trafic HTTP, par app | Premium v2/v3/v4 |
| 15 slots | Premium |
| 50 instances | Isolated v2 |

### Quel certificat ?

| Besoin | Certificat |
|---|---|
| HTTPS gratuit sur `www.contoso.com` | certificat managé |
| Wildcard `*.contoso.com` | App Service certificate, Key Vault ou PFX |
| Certificat à exporter ou réutiliser ailleurs | App Service certificate ou Key Vault |
| Renouvellement centralisé par l'équipe sécurité | import Key Vault |

### Quelle fonction réseau ?

| Besoin | Fonction |
|---|---|
| L'app appelle une base dans un VNet | VNet integration |
| Les clients joignent l'app par IP privée | private endpoint |
| Autoriser seulement les IP du bureau | access restrictions |
| Forcer tout le sortant par un pare-feu | VNet integration + Route All + UDR |

## Pièges d'examen
- **Free** ne permet aucun domaine personnalisé ; **Shared** permet un domaine mais pas de TLS ; le certificat managé démarre en **Basic**.
- Slots : **Standard** minimum ; autoscale : **Standard** ; automatic scaling : **Premium v2/v3/v4** ; VNet integration et backup : **Basic**.
- **VNet integration** = **sortant** uniquement ; pour l'entrant privé : **private endpoint**.
- Apex = enregistrement **A** (pas de CNAME) ; sous-domaine = **CNAME** ; vérification = **TXT `asuid`**.
- Certificat managé : **pas de wildcard**, non exportable, pas en ASE.
- Restaurer une sauvegarde **arrête** l'app cible : restaurer dans un slot, puis swap ; en Basic, seul le slot production est sauvegardé.
- Après un swap, **domaines**, **TLS**, **scale**, **identités managées** et **VNet integration** restent sur leur slot ; une connection string non collante **part** avec le code.
- Auto swap indisponible sur **Linux** et Web App for Containers.
- Toutes les apps d'un plan scalent ensemble : isoler une app gourmande dans son propre plan.

## Questions flash
1. Quel niveau minimal pour des slots de déploiement et l'autoscale par règles ?
<details><summary>Réponse</summary>

Standard (5 slots, 10 instances).
</details>

2. Quel niveau minimal pour la VNet integration et la sauvegarde ?
<details><summary>Réponse</summary>

Basic.
</details>

3. Quels enregistrements DNS pour mapper `contoso.com` (apex) à une app ?
<details><summary>Réponse</summary>

Un enregistrement A `@` vers l'IP entrante de l'app et un TXT `asuid` avec l'ID de vérification du domaine.
</details>

4. Le certificat managé gratuit peut-il couvrir `*.contoso.com` ?
<details><summary>Réponse</summary>

Non : pas de wildcard ; utiliser un App Service certificate, un certificat Key Vault ou un PFX.
</details>

5. Quel rôle donner à App Service pour importer un certificat depuis un Key Vault en mode RBAC ?
<details><summary>Réponse</summary>

Key Vault Certificate User, attribué au principal `Microsoft.Azure.WebSites` du fournisseur App Service.
</details>

6. L'app doit joindre une base SQL derrière un private endpoint dans un VNet. Quelle fonction ?
<details><summary>Réponse</summary>

VNet integration (sortant), sur un sous-réseau dédié délégué à `Microsoft.Web/serverFarms`, avec la zone DNS privée liée au VNet.
</details>

7. Une connection string doit rester propre à chaque slot. Que faire ?
<details><summary>Réponse</summary>

Cocher Deployment slot setting (ou `--slot-settings` en CLI) : elle devient collante et n'est pas échangée.
</details>

8. Après un swap staging → production, le domaine `www.contoso.com` est-il passé sur l'ancien slot staging ?
<details><summary>Réponse</summary>

Non : les domaines personnalisés ne sont jamais échangés, ils restent sur le slot production.
</details>

9. Comment tester une app en conditions de production avant de finir le swap ?
<details><summary>Réponse</summary>

Swap with preview : `--action preview`, tester, puis `--action swap` ou `--action reset`.
</details>

10. Pourquoi restaurer une sauvegarde vers un slot plutôt que vers la production ?
<details><summary>Réponse</summary>

La restauration arrête l'app cible et écrase ses fichiers ; restaurer dans un slot puis swap évite l'interruption.
</details>

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétences au 17 avril 2026, sous-partie App Service
- https://learn.microsoft.com/en-us/azure/app-service/overview-hosting-plans — catégories de plans, partage des instances, déplacement d'app
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits — limites App Service par niveau (instances, slots, domaines, TLS, backup)
- https://learn.microsoft.com/en-us/azure/app-service/manage-scale-up — scale up
- https://learn.microsoft.com/en-us/azure/app-service/manage-automatic-scaling — automatic scaling, maximum burst, always ready, prewarmed
- https://learn.microsoft.com/en-us/azure/app-service/overview-vnet-integration — VNet integration, sous-réseau délégué, tailles, Route All
- https://learn.microsoft.com/en-us/azure/app-service/networking/private-endpoint — private endpoint
- https://learn.microsoft.com/en-us/azure/app-service/app-service-ip-restrictions — access restrictions
- https://learn.microsoft.com/en-us/azure/app-service/app-service-web-tutorial-custom-domain — CNAME, A, TXT asuid, wildcard
- https://learn.microsoft.com/en-us/azure/app-service/configure-ssl-certificate — certificat managé, Key Vault, PFX, limites
- https://learn.microsoft.com/en-us/azure/app-service/configure-ssl-app-service-certificate — App Service certificate : Basic+, GoDaddy, Key Vault, wildcard
- https://learn.microsoft.com/en-us/azure/app-service/configure-ssl-bindings — SNI, IP SSL, HTTPS Only, version TLS
- https://learn.microsoft.com/en-us/azure/app-service/overview-tls — TLS 1.2 par défaut, 1.3, cipher suites
- https://learn.microsoft.com/en-us/azure/app-service/manage-backup — sauvegardes automatiques et custom, restauration, base liée
- https://learn.microsoft.com/en-us/azure/app-service/deploy-staging-slots — slots, étapes du swap, réglages échangés, preview, auto swap, routage
