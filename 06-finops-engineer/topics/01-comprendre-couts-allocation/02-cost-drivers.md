# Cost drivers — FinOps Certified Engineer
> Fiche détaillée du sujet « Cost drivers » de la mind map de [01 — Comprendre les coûts et les allouer](../01-comprendre-couts-allocation.md). Domaine officiel : **Data** (thème du cours FCE : comprendre ce qui est facturé), domaine Framework **Understand Usage & Cost** ; prépare *Optimizations* (fiches 02 et 03).

## L'essentiel en 5 lignes
- Cinq familles de leviers : **compute** (temps × taille, licences), **stockage** (Go-mois × tier × redondance + transactions + récupération), **transfert de données** (sortie Internet, inter-région, inter-zone, passerelles), **services managés** (tier, unités provisionnées), **support / marketplace**.
- L'entrée de données est gratuite chez les trois grands ; la **sortie** Internet et le trafic **entre régions** sont payants partout ; **entre zones** : payant sur AWS et GCP (0,01 $ par Go ou GiB), gratuit sur Azure.
- Une VM Azure arrêtée depuis l'OS reste **Stopped (allocated) = facturée** ; seule *Deallocated* arrête le compute, et les disques restent facturés.
- NAT Gateway et Private Endpoint facturent **l'heure + le Go traité** : passer par eux pour joindre le stockage du même cloud est une double peine (préférer gateway endpoint ou service endpoint).
- Premier levier egress : **rapprocher le compute de la donnée** ; puis réduire le volume, choisir le chemin, cacher, router dans la zone.

## Vue d'ensemble
| Levier | Ce qui est facturé | Piège classique pour l'ingénieur | Où le voir en FOCUS |
|---|---|---|---|
| **Compute** | Heures / secondes de VM, vCPU, vCore, DBU, au prorata | VM arrêtée depuis l'OS = toujours facturée | `ServiceCategory = 'Compute'`, `SkuPriceDetails.InstanceType`, `CoreCount` |
| **Stockage** | Go-mois × tier × redondance + transactions + récupération | Snapshots et versions qui s'accumulent ; frais de suppression anticipée | `ServiceCategory = 'Storage'`, `SkuPriceDetails.StorageClass`, `Redundancy` |
| **Transfert de données** | Sortie Internet, inter-région, inter-zone, passerelles | Le poste « surprise » ; invisible dans les schémas d'architecture | `ServiceCategory = 'Networking'`, `RegionId`, `ConsumedUnit` en Go |
| **Services managés / PaaS** | Tier, unités (DTU / vCore, RU/s, DBU), requêtes | Tier surdimensionné « au cas où » ; provisionné vs serverless mal choisi | `ServiceCategory = 'Databases'`, `'Analytics'`… |
| **Licences** | Windows, SQL Server, RHEL / SLES, Marketplace | Payer la licence deux fois alors qu'on a déjà les droits | `SkuPriceDetails.OperatingSystem`, lignes marketplace |
| **Support / Marketplace** | Plan de support (souvent un % de la dépense), SaaS tiers | Pas de tag → coût partagé à répartir | `ChargeCategory = 'Purchase'`, `ServiceProviderName` ≠ `InvoiceIssuerName` |

Bases Practitioner sur l'optimisation de l'usage et l'architecture : [Usage optimization](../../../03-finops-practitioner/topics/05-optimize-usage-cost/02-usage-optimization.md), [Architecting & placement](../../../03-finops-practitioner/topics/05-optimize-usage-cost/01-architecting-placement.md).

## Compute et licences
### Comment le compute est facturé
- **Temps × taille** : la VM est facturée tant qu'elle est allouée sur un hôte, au prorata (seconde ou heure selon fournisseur et OS).
- **Unités abstraites** pour le PaaS : vCore, DTU, DBU (Databricks), RU/s (Cosmos DB). On paie la capacité provisionnée, pas l'usage effectif, sauf en serverless.
- Le **modèle tarifaire** change le prix d'une même heure : on-demand, engagement (réservation, savings plan, CUD), spot. En FOCUS : `PricingCategory` = `Standard`, `Committed`, `Dynamic` (spot, prix variable), `Other`.

### États de VM Azure et facturation (piège récurrent)
| État | Compute facturé ? | Comment on y arrive |
|---|---|---|
| Running | Oui | Démarrage |
| **Stopped** (*Stopped (Allocated)*, *PoweredOff*) | **Oui** | `PowerOff` ou **arrêt depuis l'OS invité** |
| Deallocating | Non | Transition |
| **Deallocated** (*Stopped (Deallocated)*, *Hibernated (Deallocated)*) | **Non** | Stop depuis le portail, `az vm deallocate`, API |

- Disques et réseau (IP publique, par exemple) **continuent** d'être facturés même désalloués.

```bash
# Arrêter et libérer le compute (la VM n'est plus facturée en compute)
az vm deallocate --resource-group rg-dev --name vm-build-01
# Lister l'état d'alimentation de toutes les VM d'une subscription
az vm list -d --query "[].{name:name, power:powerState}" -o table
```

### Kubernetes managé : frais de control plane
| Service | Frais fixe par cluster | Particularité |
|---|---|---|
| Amazon EKS | **0,10 $/h** (support standard) ; **0,60 $/h** en support étendu | Tiers *Provisioned Control Plane* en plus (XL à 8XL) |
| GKE | **0,10 $/h**, facturé à la seconde | Crédit gratuit de **74,40 $** par compte de facturation et par mois (≈ un cluster Autopilot ou zonal) |

Ces frais sont un **overhead partagé** du cluster (voir [Kubernetes](06-kubernetes.md)). Un cluster EKS resté sur une version en support étendu coûte 6 fois plus cher en control plane.

### Licences
- Windows Server, SQL Server, RHEL / SLES sont inclus dans le prix horaire « license-included ».
- Si l'organisation possède déjà les droits (Software Assurance, abonnements), utiliser **Azure Hybrid Benefit** ou le **BYOL** évite de payer deux fois (voir [Licensing & SaaS](../../../03-finops-practitioner/topics/05-optimize-usage-cost/04-licensing-saas.md)).
- Vérifier les licences **avant** une migration : un lift & shift en license-included d'un parc déjà licencié double le coût de licence.

## Stockage et transactions
### Ce qui compose la facture de stockage
| Composante | Unité | Remarque |
|---|---|---|
| Capacité | Go-mois × **tier** × **redondance** | LRS < ZRS < GRS ; Hot > Cool > Cold > Archive en prix de capacité |
| Transactions | Par 10 000 opérations (lecture, écriture, liste) | Les tiers froids ont des transactions **plus chères** |
| Récupération | Par Go lu (Cool, Cold, Archive) ; réhydratation Archive | Lire souvent un tier froid coûte plus que rester en Hot |
| Suppression anticipée | Prorata des jours restants | Azure : Cool **30 j**, Cold **90 j**, Archive **180 j** minimum |
| Snapshots, versions, soft delete | Go-mois | S'accumulent sans bruit ; à couvrir par des règles de cycle de vie |

### Réflexes d'ingénieur
- Choisir le tier selon le **profil d'accès**, pas seulement le prix au Go : un tier froid lu tous les jours est un mauvais calcul.
- Politiques de **cycle de vie** (lifecycle management) pour descendre de tier et supprimer les versions / snapshots anciens.
- Formats colonnes compressés (Parquet, Delta) : moins de Go stockés **et** moins de Go transférés (voir [Stockage](../02-optimisation-usage/05-stockage.md)).
- Snapshots orphelins (VM supprimée, snapshot conservé) : cas typique de ligne **sans tag** dans un compte sandbox.

### Exemple chiffré : tier froid mal choisi (prix fictifs)
Données de 10 To lues intégralement une fois par mois.
- Hot : 10 000 Go × 0,018 = **180 €/mois**, lecture gratuite.
- Cool : 10 000 × 0,010 = 100 € + récupération 10 000 Go × 0,01 = 100 € → **200 €/mois**.
Conclusion : à ce rythme de lecture, Cool coûte plus cher que Hot. (Prix illustratifs, à remplacer par la grille du fournisseur.)

## Egress et inter AZ
### Patterns de transfert
| Flux | Facturé ? | Remarque |
|---|---|---|
| Entrée depuis Internet (ingress) | Non (AWS, Azure, GCP) | Le service qui reçoit (LB, NAT, firewall) peut facturer au Go traité |
| Même zone, IP privée | Non | Placer les services bavards dans la même zone si la résilience le permet |
| **Entre zones** d'une région | **AWS : 0,01 $/Go dans chaque sens** ; **GCP : 0,01 $/GiB** ; **Azure : gratuit** | Clusters multi-AZ, réplication de bases, Kafka, pods K8s qui se parlent entre zones |
| **Entre régions** | Oui partout | Azure : 0,02 $/Go intra-continent Amérique du Nord / Europe ; GCP : 0,02 $/GiB intra-Europe, 0,05 $/GiB Amérique du Nord ↔ Europe |
| **Sortie Internet** | Oui, par paliers dégressifs | AWS : 100 Go/mois gratuits (agrégés tous services et régions) ; Azure : 100 Go/mois gratuits ; GCP Premium : 0,12 $/GiB sur le premier palier vers l'Amérique du Nord |
| NAT Gateway | Heure **+ Go traité** | Trafic vers le stockage du même cloud via NAT = double peine |
| Private Endpoint / PrivateLink | Heure **+ Go traité** | Alternative gratuite pour le stockage : **gateway endpoint** S3 / DynamoDB (AWS), **service endpoint** (Azure) |
| VNet / VPC peering | Au Go (Azure : entrée **et** sortie ; global peering plus cher) | Hub-and-spoke : le hub concentre le trafic → coût partagé |
| CDN | Au Go livré (moins cher que l'egress de l'origine) | Réduit l'egress de l'origine et la latence |

- AWS : le transfert entre S3 (ou DynamoDB, Glacier) et EC2 dans la **même région** est gratuit, mais si un autre service est sur le chemin (NAT), ses frais de traitement s'appliquent. Les ALB / CLB en IP privée ne facturent pas le transfert vers les instances du même VPC.
- GCP : *« All traffic to and from external IPv4 addresses leaves the zone »* : une IP externe entre deux VM de la même zone fait payer le transfert ; les frais VM-à-VM sont imputés au **projet de la VM émettrice**.
- Prix au 21/12/2026, région de référence US ; toujours relire la grille du fournisseur avant un calcul d'examen « réel ».

### Exemples chiffrés
1. **Spark inter-région** : un cluster en région A lit 50 To/mois d'un stockage en région B (GCP, intra-Europe, 0,02 $/GiB). 50 To ≈ 51 200 GiB × 0,02 = **1 024 $/mois**, supprimés en rapprochant compute et donnée.
2. **Kafka multi-AZ sur AWS** : 10 To/mois répliqués entre zones. Facturation dans chaque sens : 10 000 Go × (0,01 + 0,01) = **200 $/mois** de transfert inter-AZ. Sur Azure, ce flux serait gratuit.
3. **NAT vers S3** : 20 To/mois de pods privés vers S3 via un NAT Gateway. Le transfert S3 ↔ EC2 même région est gratuit, mais le NAT facture chaque Go traité ; un **gateway endpoint** S3 (sans frais) supprime ce poste.

### Réduire l'egress (ordre de réflexion)
1. **Rapprocher le compute de la donnée** (même région ; même zone pour les flux massifs non critiques).
2. **Réduire le volume** : filtrer et agréger à la source, compresser, formats colonnes, *predicate pushdown*.
3. **Choisir le bon chemin** : gateway / service endpoint plutôt que NAT, peering plutôt que transit Internet.
4. **Cacher** : CDN, cache applicatif, réplica en lecture seulement si le volume lu le justifie.
5. **Topologie Kubernetes** : `spec.trafficDistribution: PreferSameZone` (stable depuis Kubernetes 1.33) ou l'annotation `service.kubernetes.io/topology-mode: Auto` pour garder le trafic dans la zone.
6. Ne répliquer entre régions que si le **SLA / RPO** l'exige ; chiffrer le coût de la DR.

```yaml
# Préférer les endpoints de la zone du client (Kubernetes >= 1.33 : stable)
apiVersion: v1
kind: Service
metadata:
  name: orders-api
spec:
  selector:
    app: orders-api
  ports:
    - port: 80
  trafficDistribution: PreferSameZone
```

Limites du routage topologique : il faut environ **3 endpoints ou plus par zone**, il suppose un trafic proportionnel au CPU allouable de chaque zone et cohabite mal avec l'autoscaling ; une zone qui reçoit tout le trafic peut être surchargée.

## Services managés
| Type | Unité de facturation | Levier d'ingénieur |
|---|---|---|
| Base relationnelle managée | vCore ou DTU × heures, stockage, sauvegardes | Rightsizer le tier ; serverless avec pause automatique pour un usage intermittent |
| Base NoSQL | RU/s provisionnées ou consommées | Autoscale ou serverless selon le profil ; partitionnement |
| Plateforme data | DBU × durée × type de compute | Job compute plutôt qu'all-purpose ; auto-termination ; serverless (voir [Coûts Databricks](../../../02-databricks-de-professional/topics/05-cost-performance/07-couts.md)) |
| API de modèles IA | Tokens (entrée, sortie, cache) | Cache de prompt, modèle adapté à la tâche ; en FOCUS 1.5 : `TokenDirection`, `TokenCacheAction` dans `SkuPriceDetails` |
| Observabilité | Go ingérés, rétention | Échantillonnage, niveaux de log, rétention adaptée |

Arbitrage provisionné vs serverless : le provisionné gagne quand l'usage est **régulier et élevé** ; le serverless quand il est **intermittent** ou imprévisible. Le choix se justifie avec l'**Iron Triangle** coût / vitesse / qualité (voir [Iron Triangle](../02-optimisation-usage/01-iron-triangle.md)).

## Trouver les cost drivers dans la donnée (SQL sur FOCUS)
```sql
-- Top catégories et sous-catégories (coût amorti, usage du mois)
SELECT ServiceCategory, ServiceSubcategory,
       ROUND(SUM(EffectiveCost), 2) AS effective,
       ROUND(100 * SUM(EffectiveCost) / SUM(SUM(EffectiveCost)) OVER (), 1) AS pct
FROM focus
WHERE ChargeCategory = 'Usage' AND ChargeClass IS NULL
  AND BillingPeriodStart = DATE '2027-10-01'
GROUP BY ALL ORDER BY effective DESC LIMIT 20;

-- Poids du réseau par région (egress, inter-région, passerelles)
SELECT RegionId, ServiceName, ConsumedUnit,
       SUM(ConsumedQuantity) AS qty, SUM(EffectiveCost) AS effective
FROM focus
WHERE ServiceCategory = 'Networking' AND ChargeCategory = 'Usage'
GROUP BY ALL ORDER BY effective DESC;

-- Licences : part du compute facturée en Windows (si SkuPriceDetails renseigné)
SELECT json_extract_string(SkuPriceDetails, '$.OperatingSystem') AS os,
       SUM(EffectiveCost) AS effective
FROM focus
WHERE ServiceCategory = 'Compute' AND ChargeCategory = 'Usage'
GROUP BY ALL ORDER BY effective DESC;
```
- `SkuPriceDetails` est un objet JSON de propriétés **stables** du SKU (`CoreCount`, `InstanceType`, `MemorySize`, `OperatingSystem`, `StorageClass`, `Redundancy`, `GpuCount`…), pas un prix. Il peut être null : vérifier son taux de remplissage par fournisseur avant de s'y fier.
- Depuis FOCUS 1.5, `ServiceSubcategory` a une valeur **Bare Metal** distincte de **Virtual Machines** : une série historique « Virtual Machines » peut baisser au passage en 1.5 sans changement d'usage.

## Tableaux de comparaison / de décision
| Symptôme dans la facture | Driver probable | Première action |
|---|---|---|
| Ligne « data transfer » qui grimpe avec un nouveau job | Inter-région ou sortie Internet | Rapprocher compute et donnée |
| Coût NAT élevé, trafic surtout vers le stockage | Passage par NAT | Gateway / service endpoint |
| Coût inter-AZ élevé sur un cluster K8s (AWS, GCP) | Trafic pod-à-pod entre zones | `trafficDistribution: PreferSameZone` |
| VM « arrêtées » toujours facturées | Stopped (allocated) | Désallouer via l'API |
| Stockage qui croît sans nouvelles données | Snapshots, versions, soft delete | Cycle de vie |
| Tier froid plus cher que prévu | Lectures et récupérations fréquentes | Revenir en Hot ou revoir l'accès |
| Licence Windows / SQL sur un parc déjà licencié | License-included | Hybrid Benefit / BYOL |
| Base managée à 10 % de CPU en permanence | Tier surdimensionné | Rightsizing ou serverless |

## Pièges d'examen
- « Le trafic entre zones est gratuit partout » → **faux** : payant sur AWS (dans chaque sens) et GCP ; gratuit sur Azure.
- « L'ingress est la source principale des coûts réseau » → **faux** : c'est la **sortie** et le trafic **entre zones / régions**.
- « Passer par un NAT Gateway pour joindre le stockage du même cloud est neutre » → **faux** : Go traité facturé.
- « Une VM arrêtée depuis l'OS ne coûte rien » → **faux** : *Stopped (allocated)* reste facturée ; et les disques restent facturés même désalloués.
- « Archive est toujours le moins cher » → pas si la donnée est lue souvent ou supprimée avant la durée minimale.
- « Acheter un engagement réduit le coût d'egress » → **non** : l'engagement porte sur le compute, pas sur le transfert.
- « Grossir le cluster pour finir plus vite réduit l'egress » → **non** : le volume transféré reste le même.
- Confondre `PricingCategory = Dynamic` (prix variable, ex. spot) et `Committed` (engagement).
- Oublier les frais de control plane Kubernetes dans le coût du cluster (overhead partagé).

## Questions flash
1. Quels flux de données sont en général gratuits ?
<details><summary>Réponse</summary>

L'entrée depuis Internet et le trafic en IP privée dans la même zone (et, sur Azure, entre zones d'une même région).
</details>

2. Combien coûte le trafic inter-AZ sur AWS ?
<details><summary>Réponse</summary>

0,01 $/Go **dans chaque sens** (EC2, RDS, Redshift, ElastiCache… dans la même région) ; donc 0,02 $/Go pour un aller simple facturé des deux côtés.
</details>

3. Quelle alternative gratuite au NAT Gateway pour joindre S3 depuis un sous-réseau privé ?
<details><summary>Réponse</summary>

Un **gateway endpoint** S3 (ou DynamoDB). Sur Azure : un **service endpoint** pour le stockage.
</details>

4. Quel état de VM Azure arrête la facturation du compute ?
<details><summary>Réponse</summary>

**Deallocated** (*Stopped (Deallocated)*). *Stopped* (arrêt depuis l'OS ou `PowerOff`) reste facturé.
</details>

5. Durées minimales de rétention avant frais de suppression anticipée sur Azure Blob ?
<details><summary>Réponse</summary>

Cool 30 jours, Cold 90 jours, Archive 180 jours.
</details>

6. Frais de control plane EKS en support standard et étendu ?
<details><summary>Réponse</summary>

0,10 $/cluster/h en standard, 0,60 $/cluster/h en support étendu.
</details>

7. Quel est le premier levier pour réduire l'egress d'un traitement qui lit des données dans une autre région ?
<details><summary>Réponse</summary>

Rapprocher le compute de la donnée (même région).
</details>

8. Quelle valeur de `PricingCategory` signale du spot ?
<details><summary>Réponse</summary>

**Dynamic** (prix variable fixé par le fournisseur).
</details>

9. Quel champ Kubernetes stable depuis la 1.33 préfère les endpoints de la même zone ?
<details><summary>Réponse</summary>

`spec.trafficDistribution: PreferSameZone` sur le Service.
</details>

10. 10 To répliqués entre deux AZ AWS par mois : coût du transfert ?
<details><summary>Réponse</summary>

10 000 Go × (0,01 + 0,01) = **200 $** ; gratuit sur Azure.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/virtual-machines/states-billing — états de VM et facturation (Stopped facturé, Deallocated non facturé, disques et réseau continuent)
- https://aws.amazon.com/about-aws/global-infrastructure/global-network/faqs — transfert inter-AZ facturé en entrée et en sortie ; S3 ↔ EC2 même région gratuit ; ALB / CLB en IP privée gratuits
- https://aws.amazon.com/blogs/architecture/exploring-data-transfer-costs-for-aws-managed-databases — 0,01 $/Go in et 0,01 $/Go out entre AZ
- https://aws.amazon.com/ec2/pricing/on-demand/ — 100 Go/mois de sortie Internet gratuits
- https://azure.microsoft.com/en-us/pricing/details/bandwidth/ — ingress gratuit, même zone et même région gratuits, inter-région intra-continent 0,02 $/Go, 100 Go/mois gratuits
- https://cloud.google.com/vpc/network-pricing — inter-zone 0,01 $/GiB, inter-région, IP externe = sortie de zone, imputation au projet émetteur
- https://aws.amazon.com/eks/pricing/ — 0,10 $ et 0,60 $ par cluster et par heure
- https://cloud.google.com/kubernetes-engine/pricing — 0,10 $/cluster/h, crédit de 74,40 $/mois
- https://kubernetes.io/docs/concepts/services-networking/topology-aware-routing/ — `topology-mode: Auto`, `trafficDistribution` stable en 1.33, limites
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/sku-price-details/ — propriétés de `SkuPriceDetails`
- https://www.finops.org/insights/introducing-focus-1-5/ — sous-catégorie Bare Metal séparée de Virtual Machines
