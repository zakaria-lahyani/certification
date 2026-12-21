# Gaspillage : ressources orphelines et inactives — FinOps Certified Engineer
> Fiche détaillée du sujet « Gaspillage » de la mind map de [02 — Optimiser l'usage](../02-optimisation-usage.md). Domaine officiel : **Optimizations** (côté usage ; capability **Usage Optimization**, activité *Waste reduction*).

## L'essentiel en 5 lignes
- *Waste reduction* (Framework) : supprimer volumes orphelins (*stranded volumes*), **snapshots en excès**, sandboxes inactives, licences redondantes, sièges SaaS inactifs, et **automatiser** le nettoyage là où le gaspillage revient.
- **Disque non attaché** : facturé sur sa **taille provisionnée** (arrondie au palier supérieur), pas sur les données ; Azure `diskState = Unattached`, AWS `status = available`, Google Cloud : disque idle après **15 jours** sans attache.
- **IP publique libre** : Azure Standard (statique) facturée, Basic retirée le 30/09/2025 ; AWS **0,005 $/h** par IPv4 publique, en usage **ou** inactive (≈ 3,65 $/mois) ; Google Cloud : IP idle après 15 jours.
- **Snapshots** : un snapshot incrémental Azure est facturé sur la **taille utilisée** (le premier est complet, les suivants = delta) ; le gaspillage vient d'une **rétention non définie**.
- Cycle sûr : **détecter → notifier le propriétaire (tag Owner) → délai → supprimer** (snapshot de sécurité si besoin) → **prévenir** par politique ; c'est le premier levier car il réduit coût **et** carbone sans arbitrage.

## Définitions et typologie
| Catégorie | Définition | Levier |
|---|---|---|
| **Orphelin** | Ressource détachée de ce qui la justifiait (disque sans VM, IP sans NIC) | **Suppression** |
| **Inactif (idle)** | Ressource attachée mais sans activité (VM à ~0 % CPU, NAT gateway sans trafic) | **Arrêt** ou suppression |
| **Surdimensionné** | Ressource utilisée mais trop grande | **Rightsizing** ([02](02-rightsizing.md)) |
| **Allumé hors besoin** | Ressource utile seulement à certaines heures | **Scheduling** ([03](03-allumer-si-utile.md)) |
| **Données inutiles** | Données compressibles non compressées, froides en tier chaud, rétention infinie | **Stockage** ([05](05-stockage.md)) |

- Le Framework classe aussi dans le gaspillage les **licences redondantes** et les **sièges SaaS inactifs** (Licensing & SaaS), et les tokens ou appels d'IA inutiles (voir [08 — IA et GenAI](08-ia-genai.md)).
- Pourquoi c'est le premier levier : **aucun arbitrage** Iron Triangle (la ressource ne sert à rien), effort faible, gain immédiat, et le **carbone** baisse autant que le coût (voir [10 — Sustainability](10-sustainability.md)).

## Disques non attachés
### Pourquoi ils coûtent
- Azure : un disque managé est facturé selon sa **taille provisionnée**, arrondie à l'offre de taille immédiatement supérieure, au prorata horaire, **quelle que soit la quantité de données écrites**. Exemple doc : un Standard SSD de **200 Gio** est facturé comme un **E15 (256 Gio)**.
- Premium SSD v2 et Ultra Disk : facturés à la Gio provisionnée **plus** les IOPS et le débit au-delà du socle gratuit (Premium SSD v2 : **3 000 IOPS** et **125 Mo/s** gratuits).
- Origine typique : VM supprimée sans ses disques, disque de données détaché lors d'un test, restauration temporaire jamais nettoyée.

### Détecter
| Fournisseur | Signal |
|---|---|
| **Azure** | `properties.diskState = Unattached` (Resource Graph) ; Advisor |
| **AWS** | Volume EBS `status = available` ; Compute Optimizer : *unattached* si non attaché sur **32 jours**, *idle* si < 1 opération lecture/écriture par jour sur le lookback (14 j par défaut, jusqu'à 32 j), hors volume racine |
| **Google Cloud** | Recommender `google.compute.disk.IdleResourceRecommender` : disque **détaché depuis au moins 15 jours**, ou jamais attaché, vierge et créé il y a au moins 15 jours (hors disques liés à des pods GKE) ; recommandations rafraîchies toutes les 24 h |

```kusto
// Disques managés non attachés, avec propriétaire et âge
Resources
| where type =~ 'microsoft.compute/disks'
| where properties.diskState =~ 'Unattached'
| project name, resourceGroup, location, sku = tostring(sku.name),
          sizeGb = toint(properties.diskSizeGB), owner = tostring(tags.Owner),
          created = todatetime(properties.timeCreated)
| order by sizeGb desc
```
```bash
# AWS : volumes EBS non attachés
aws ec2 describe-volumes --filters Name=status,Values=available \
  --query "Volumes[].{ID:VolumeId,Size:Size,Type:VolumeType,Created:CreateTime}" --output table
# Google Cloud : recommandations de disques inactifs
gcloud recommender recommendations list --project=PROJECT_ID --location=ZONE \
  --recommender=google.compute.disk.IdleResourceRecommender
```

### Exemple chiffré
40 disques non attachés coûtent **600 €/mois** ; par prudence on garde un snapshot de chacun (données utilisées ≈ 1,2 To au total, **60 €/mois**, prix fictifs).
1. Économie brute : **600 €/mois**.
2. Coût du filet de sécurité : 60 €/mois pendant la période de grâce (ex. 90 jours).
3. Économie nette : 600 − 60 = **540 €/mois** pendant 3 mois, puis **600 €/mois** après suppression des snapshots.
4. Report : ce sont des **savings** (baisse du run rate par rapport à la baseline).

### Prévenir
```bash
# Créer une VM dont les disques et la NIC sont supprimés avec elle
az vm create -g rg-app -n vm-app01 --image Ubuntu2204 \
  --os-disk-delete-option Delete --data-disk-delete-option Delete \
  --nic-delete-option Delete --generate-ssh-keys
```
- Policy « tag Owner obligatoire » sur les disques ; TTL sur les environnements éphémères ; rapport hebdomadaire par propriétaire.

## IP publiques libres
### Pourquoi elles coûtent
- **Azure** : les adresses IPv4 publiques ont un coût « nominal », l'IPv6 publique est **gratuite**. Le SKU **Basic** a été **retiré le 30 septembre 2025** ; le SKU **Standard** est toujours **statique** : l'adresse reste réservée (et facturée) tant que la ressource existe, même non associée.
- **AWS** : **0,005 $/h** par adresse IPv4 publique, **en usage comme inactive** (les Elastic IP non associées sont facturées comme *idle*) ; facturation à la seconde, minimum 60 s.
- **Google Cloud** : une adresse externe non attachée depuis au moins **15 jours** est signalée par `google.compute.address.IdleResourceRecommender`.

### Détecter
```kusto
// IP publiques non associées (ni NIC / load balancer, ni NAT Gateway)
Resources
| where type =~ 'microsoft.network/publicipaddresses'
| where isempty(tostring(properties.ipConfiguration))
    and isempty(tostring(properties.natGateway))
| project name, resourceGroup, location, sku = tostring(sku.name),
          ip = tostring(properties.ipAddress), owner = tostring(tags.Owner)
```
```bash
# AWS : Elastic IP non associées
aws ec2 describe-addresses --query "Addresses[?AssociationId==null].[PublicIp,AllocationId]" --output table
```

### Exemple chiffré
25 Elastic IP non associées chez AWS :
1. Par IP : 0,005 × 730 = **3,65 $/mois**.
2. Total : 25 × 3,65 = **91,25 $/mois**, soit **1 095 $/an**.
3. Effort : une demi-journée pour un script de nettoyage → *fill-in* à **automatiser en masse** (voir [09 — Priorisation](09-priorisation.md)).
- Avant de libérer une IP **statique** : vérifier qu'aucune règle de pare-feu partenaire, aucun enregistrement DNS ni aucun certificat lié à l'adresse n'en dépend (on ne récupère pas la même adresse).

## Snapshots anciens
### Comment ils sont facturés (Azure)
- Les snapshots sont facturés sur la **taille utilisée** : un disque de 64 Gio avec 10 Gio de données → snapshot facturé **10 Gio**.
- **Incrémental** : le **premier** est une copie complète ; les suivants ne stockent que les **changements** depuis le précédent ; stockés en **Standard HDD** quel que soit le type du disque (ZRS si la région le permet, sinon LRS).
- Un snapshot **complet** peut être stocké en Premium SSD : plus cher. Pour déployer en masse depuis une image, préférer une image dans **Azure Compute Gallery**.
- Limites : jusqu'à **500 snapshots incrémentaux** par disque à un instant donné ; 7 snapshots incrémentaux par disque toutes les 5 minutes.
- AWS : Compute Optimizer recommande de **snapshotter puis supprimer** les volumes EBS inutilisés ; le snapshot devient alors lui-même un coût à gérer par rétention.

### Détecter
```kusto
// Snapshots plus vieux que la rétention (90 jours)
Resources
| where type =~ 'microsoft.compute/snapshots'
| extend created = todatetime(properties.timeCreated)
| where created < ago(90d)
| project name, resourceGroup, created, sizeGb = toint(properties.diskSizeGB),
          incremental = tobool(properties.incremental), owner = tostring(tags.Owner)
```

### Exemple chiffré : la rétention fait la facture
Disque avec **600 Gio** de données, ≈ **12 Gio** modifiés par jour, un snapshot incrémental quotidien ; stockage snapshot à **0,05 €/Gio-mois** (prix fictif, calcul simplifié en supposant des changements sans recouvrement).
| Rétention | Volume stocké | Coût / mois |
|---|---|---|
| 90 jours | 600 + 89 × 12 = **1 668 Gio** | 1 668 × 0,05 = **83,40 €** |
| 30 jours | 600 + 29 × 12 = **948 Gio** | 948 × 0,05 = **47,40 €** |
| Économie | | **36 €/mois par disque** ; × 50 disques = **1 800 €/mois** |

- Les sauvegardes « officielles » passent par un service de sauvegarde avec une **politique de rétention** ; les snapshots manuels sans date d'expiration sont la source principale du gaspillage.

## Autres ressources inactives
| Ressource | Signal de détection | Coût qui continue |
|---|---|---|
| VM arrêtée **non désallouée** | `PowerState/stopped` | Compute complet ([03](03-allumer-si-utile.md)) |
| VM inactive | Advisor shutdown : CPU P95 < 3 %, réseau < 2 % sur 7 j ; AWS : CPU **max < 5 %** et réseau **< 5 Mo/jour** sur 14 jours | Compute, disques |
| Load balancer / Application Gateway inactif | Backend pool vide, 0 trafic | Heures + règles |
| NAT gateway | AWS : disponible, **non associée** à une table de routage, aucune connexion ni paquet sur le lookback (attache analysée sur 32 j) | Heures fixes + Go traités |
| VPN gateway inactive | 0 Go traité | Heures fixes |
| App Service plan vide | `numberOfSites = 0` | Le plan, pas les apps |
| Base de données inactive | AWS RDS : aucune connexion, CPU et IO faibles ; DynamoDB provisionné sans capacité consommée sur 14 j | Instance + stockage |
| Service ECS sur Fargate | CPU et mémoire max **< 1 %** sur le lookback | vCPU et mémoire demandés |
| Endpoint SageMaker | **0 invocation** sur 14 jours | Instances de l'endpoint |
| NIC orpheline | Ni VM ni private endpoint | Gratuit, mais bruit et risque |

```kusto
// VMs arrêtées mais non désallouées (compute toujours facturé)
Resources
| where type =~ 'microsoft.compute/virtualmachines'
| extend power = tostring(properties.extended.instanceView.powerState.code)
| where power =~ 'PowerState/stopped'
| project name, resourceGroup, power, owner = tostring(tags.Owner)
```
```kusto
// App Service plans sans aucune app
Resources
| where type =~ 'microsoft.web/serverfarms'
| where toint(properties.numberOfSites) == 0
| project name, resourceGroup, sku = tostring(sku.name), owner = tostring(tags.Owner)
```
```kusto
// NIC orphelines
Resources
| where type =~ 'microsoft.network/networkinterfaces'
| where isnull(properties.virtualMachine) and isnull(properties.privateEndpoint)
| project name, resourceGroup
```

- AWS Compute Optimizer couvre aujourd'hui les ressources inactives suivantes : EC2, groupes Auto Scaling, EBS, ECS sur Fargate, Aurora et RDS, NAT Gateway, DynamoDB, ElastiCache, MemoryDB, DocumentDB, WorkSpaces, endpoints SageMaker ; rafraîchissement **quotidien** ; lookback par défaut **14 jours** (32 j pour l'attache EBS et NAT, 63 j pour WorkSpaces).

## Le cycle de nettoyage
| Étape | Ce qu'on fait | Pourquoi |
|---|---|---|
| 1. **Détecter** | Requêtes Resource Graph / Compute Optimizer / Recommender, rapport hebdomadaire | Visibilité continue |
| 2. **Notifier** | Ticket ou message au propriétaire (tag `Owner`), avec coût mensuel | Responsabilité décentralisée (principe 3) |
| 3. **Délai de grâce** | Ex. 14 jours ; tag `cleanup=scheduled` avec date | Éviter de casser une ressource utile |
| 4. **Supprimer** | Après accord ou expiration ; **snapshot de sécurité** si données | Gain réel |
| 5. **Prévenir** | Tags obligatoires, TTL, suppression des disques avec la VM, policies | Le gaspillage ne revient pas |

- Ressource **sans tag Owner** : remonter par le groupe de ressources, l'abonnement ou le journal d'activité (qui l'a créée) avant toute suppression.
- L'automatisation (détection planifiée, remédiation après délai, exceptions) est traitée dans [Remédiation](../05-automatisation-gouvernance/06-remediation.md) et [Policy as code](../05-automatisation-gouvernance/03-policy-as-code.md).
- Reporting : supprimer un orphelin existant = **savings** (baisse de facture) ; empêcher par policy un futur orphelin = **cost avoidance**, à reporter séparément (voir la fiche FOCP [Savings vs Avoidance](../../../03-finops-practitioner/topics/04-quantify-business-value/06-savings-vs-avoidance.md)).

## Tableaux de comparaison / de décision
### Seuils d'inactivité par outil
| Outil | Ressource | Critère |
|---|---|---|
| Azure Advisor | VM, VMSS | CPU P95 < 3 %, P100 moyenne 3 j ≤ 2 %, réseau sortant < 2 % (7 j par défaut) |
| AWS Compute Optimizer | EC2 | CPU max < 5 % et réseau < 5 Mo/jour sur 14 jours |
| AWS Compute Optimizer | EBS | Non attaché sur 32 jours ; ou < 1 opération/jour |
| Google Cloud Recommender | Disque, IP | Non attaché depuis 15 jours |
| Google Cloud Recommender | VM | Inactivité sur 1 à 14 jours (14 par défaut) |

### Supprimer, arrêter ou garder ?
| Situation | Décision |
|---|---|
| Orphelin sans données utiles | Supprimer après notification |
| Orphelin avec données | Snapshot (ou export) puis supprimer, snapshot avec date d'expiration |
| Ressource inactive mais nécessaire plus tard | Arrêter / désallouer, ou scheduling |
| Ressource de DR ou de secours | Garder, documenter (tag `purpose=dr`) |
| IP statique référencée par des partenaires | Garder ou planifier la migration |

## Pièges d'examen
- Supprimer un orphelin **sans contacter le propriétaire** = mauvaise pratique ; on notifie d'abord.
- Croire qu'un disque non attaché coûte selon les données écrites : c'est la **taille provisionnée**.
- Croire qu'une IP publique non associée est gratuite : facturée (Azure Standard, AWS 0,005 $/h).
- Croire que les snapshots incrémentaux sont gratuits : le premier est complet et les deltas s'accumulent sans rétention.
- Une VM *Stopped* depuis l'OS n'est pas « inactive gratuite » : elle reste facturée.
- Supprimer une ressource de DR jugée « inactive » : sous-utilisation **par conception**.
- Nettoyer une fois sans **prévenir** (tags, TTL, options de suppression) : le gaspillage revient.
- Reporter une suppression future évitée par une policy comme des savings : c'est de la **cost avoidance**.

## Questions flash
1. Quelles ressources le Framework cite-t-il dans *Waste reduction* ?
<details><summary>Réponse</summary>

Volumes orphelins, snapshots en excès, sandboxes inactives, licences redondantes, sièges SaaS inactifs ; avec automatisation du nettoyage si le gaspillage revient.
</details>

2. Un Standard SSD de 200 Gio contenant 20 Gio de données : sur quoi est-il facturé ?
<details><summary>Réponse</summary>

Sur l'offre **E15 (256 Gio)** : taille provisionnée arrondie au palier supérieur, quelle que soit la donnée écrite.
</details>

3. Prix horaire d'une IPv4 publique AWS inactive et coût mensuel de 25 d'entre elles ?
<details><summary>Réponse</summary>

**0,005 $/h** ; 25 × 0,005 × 730 = **91,25 $/mois**.
</details>

4. Quelle propriété Resource Graph identifie un disque Azure non attaché ?
<details><summary>Réponse</summary>

`properties.diskState = 'Unattached'`.
</details>

5. Comment est facturé un snapshot incrémental Azure ?
<details><summary>Réponse</summary>

Sur la **taille utilisée** ; le premier est complet, les suivants ne stockent que les changements ; stockage Standard HDD.
</details>

6. Critères d'inactivité d'une instance EC2 dans Compute Optimizer ?
<details><summary>Réponse</summary>

CPU **max < 5 %** et réseau **< 5 Mo/jour** sur **14 jours**.
</details>

7. Après combien de jours Google Cloud signale-t-il un disque ou une IP inactifs ?
<details><summary>Réponse</summary>

**15 jours** sans attache.
</details>

8. Les 5 étapes du cycle de nettoyage ?
<details><summary>Réponse</summary>

Détecter → notifier le propriétaire → délai de grâce → supprimer (snapshot de sécurité si besoin) → prévenir par politique.
</details>

9. Comment éviter les disques orphelins à la création d'une VM Azure ?
<details><summary>Réponse</summary>

Options de suppression avec la VM (`--os-disk-delete-option Delete`, `--data-disk-delete-option Delete`, `--nic-delete-option Delete`), plus tags obligatoires et TTL.
</details>

10. Pourquoi le nettoyage des orphelins est-il le premier levier ?
<details><summary>Réponse</summary>

Effort faible, gain immédiat, **aucun arbitrage** coût / qualité / vitesse, et baisse du carbone en même temps que du coût.
</details>

## Sources
- https://www.finops.org/framework/capabilities/usage-optimization/ — *Waste reduction* (stranded volumes, snapshots, sandboxes, licences, sièges SaaS), automatisation du nettoyage
- https://learn.microsoft.com/en-us/azure/virtual-machines/disks-types — facturation des disques managés à la taille provisionnée arrondie (200 Gio → E15), prorata horaire, snapshots sur taille utilisée, socle gratuit Premium SSD v2
- https://learn.microsoft.com/en-us/azure/virtual-machines/disks-incremental-snapshots — snapshots incrémentaux (premier complet, deltas, Standard HDD, ZRS/LRS, 500 par disque)
- https://learn.microsoft.com/en-us/azure/virtual-network/ip-services/public-ip-addresses — retrait du SKU Basic (30/09/2025), Standard statique, IPv4 facturée, IPv6 gratuite
- https://aws.amazon.com/vpc/pricing/ — 0,005 $/h par IPv4 publique en usage ou inactive
- https://docs.aws.amazon.com/compute-optimizer/latest/ug/view-idle-recommendations.html — ressources couvertes, critères d'inactivité, lookbacks 14 / 32 / 63 jours
- https://docs.cloud.google.com/compute/docs/viewing-and-applying-idle-resources-recommendations — disques et IP inactifs après 15 jours, rafraîchissement quotidien, identifiants des recommenders
- https://docs.cloud.google.com/compute/docs/instances/idle-vm-recommendations-overview — VMs inactives : observation de 1 à 14 jours (14 par défaut), CPU et réseau
- https://learn.microsoft.com/en-us/azure/advisor/advisor-cost-recommendations — critères d'arrêt des VMs inactives
- https://learn.microsoft.com/en-us/azure/virtual-machines/states-billing — VM *Stopped* toujours facturée

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0).
