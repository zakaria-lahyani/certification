# Comprendre les coûts et les allouer
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Cloud journey](01-comprendre-couts-allocation/01-cloud-journey.md) — besoins data et FinOps par stade d'adoption, maturité Crawl/Walk/Run, KPIs Data Ingestion, migrations lift & shift
- [Cost drivers](01-comprendre-couts-allocation/02-cost-drivers.md) — compute et licences, stockage, egress et inter-AZ chiffrés par fournisseur, services managés, SQL pour trouver les drivers
- [Données de facturation](01-comprendre-couts-allocation/03-donnees-facturation.md) — exports natifs AWS / Azure / GCP, billed vs amorti, pipeline idempotent, contrôles qualité
- [FOCUS](01-comprendre-couts-allocation/04-focus.md) — 4 colonnes de coût, ChargeCategory / ChargeClass, colonnes d'engagement, Tags et `x_`, nouveautés 1.5, requêtes SQL
- [Allocation](01-comprendre-couts-allocation/05-allocation.md) — hiérarchie, tags obligatoires, Azure Policy et activation des tags, non taggable, coûts partagés, KPIs
- [Kubernetes](01-comprendre-couts-allocation/06-kubernetes.md) — requests / usage / max, idle et overhead, labels, OpenCost, AWS split cost allocation, exercice chiffré
- [Anomalies](01-comprendre-couts-allocation/07-anomalies.md) — budget vs anomalie, détection Azure et AWS, détection SQL par segment, routage, corriger ou ajuster

## Ce qu'il faut maîtriser

**Topics officiels du cours couverts** : *Cloud Journey for Organizations*, *Data* et *FOCUS*, plus l'allocation vue par l'ingénieur.
**Capabilities du Framework** : Data Ingestion, Allocation, Reporting & Analytics, Anomaly Management (domaine *Understand Usage & Cost*).
**Bases déjà acquises au FOCP** (définitions, Crawl/Walk/Run, KPIs, showback/chargeback, 4 colonnes de coût) : voir la [fiche FOCP Understand Usage & Cost](../../03-finops-practitioner/topics/03-understand-usage-cost.md). Ici on va **plus loin** : export, schéma, SQL, pipeline, Kubernetes.

> ⚠️ Le contenu du cours FCE (learn.finops.org) n'a pas pu être lu directement. Les sections « Cloud journey » et les tableaux de décision sont une **synthèse** construite à partir du Framework, de la spec FOCUS et des docs fournisseurs.

### 1. Cloud Journey for Organizations : les besoins FinOps évoluent avec l'adoption

| Stade (synthèse) | Situation typique | Besoin data / FinOps de l'ingénieur | Maturité |
|---|---|---|---|
| **Premiers workloads** | 1 compte / 1 subscription, quelques équipes, facture lisible à la main | Console native, budgets, structure de comptes propre dès le départ, tags minimaux | Crawl |
| **Croissance** | Plusieurs comptes/subscriptions par produit et env, premiers engagements | **Exports** quotidiens, tags obligatoires, showback par équipe, coût **amorti**, détection d'anomalies native | Crawl → Walk |
| **Échelle** | Multi-cloud + SaaS (Databricks, Snowflake…), Kubernetes partagé, centaines d'équipes | **Pipeline** de données de coût, normalisation **FOCUS**, enrichissement CMDB, allocation K8s, unit economics, automatisation | Walk → Run |
| **Optimisation continue** | Le coût est une métrique d'ingénierie comme la latence | Coût dans les outils des devs (*data in the path*), estimation avant déploiement, garde-fous en CI/CD | Run |

- Règle Framework : on dimensionne la donnée à la **valeur actuelle** (une organisation mono-fournisseur peut se contenter des outils natifs).
- Les migrations « lift & shift » transportent le surdimensionnement on-prem : les premiers gros gains viennent de l'usage, pas du tarif.

### 2. Les cost drivers (leviers de coût)

| Levier | Ce qui est facturé | Piège classique pour l'ingénieur |
|---|---|---|
| **Compute** | Heures/secondes de VM, vCPU, vCore, DBU, au prorata | VM arrêtée depuis l'OS = toujours facturée (il faut *deallocate* / *stop* via l'API) |
| **Stockage** | Go-mois × tier × redondance + transactions + récupération (rehydration) | Snapshots et versions qui s'accumulent ; frais de suppression anticipée (tiers Cool/Cold/Archive) |
| **Transfert de données** | Sortie Internet, inter-région, inter-AZ (selon fournisseur), passerelles | L'entrée est en général gratuite ; c'est la **sortie** et le trafic **entre zones/régions** qui coûtent |
| **Services managés / PaaS** | Tier, unités (DTU/vCore, RU/s, DBU), requêtes | Tier surdimensionné « au cas où », provisionné vs serverless mal choisi |
| **Licences** | Windows, SQL Server, RHEL/SLES, Marketplace | Payer la licence deux fois alors qu'on a la Software Assurance → Hybrid Benefit / BYOL |
| **Support / Marketplace** | Plan de support (souvent % de la dépense), SaaS tiers | Pas de tag → coût partagé à répartir |

#### Patterns de transfert de données (data transfer / egress)

| Flux | Facturé ? | Remarque |
|---|---|---|
| Entrée depuis Internet (ingress) | En général non | Mais le service qui reçoit (LB, NAT, firewall) peut facturer au Go traité |
| Même zone (intra-AZ) | Non (IP privée) | Placer les services bavards dans la même zone si la résilience le permet |
| **Entre zones** d'une même région | **AWS et GCP : oui** (au Go, AWS facture dans chaque sens) · **Azure : gratuit depuis 2024** | Clusters multi-AZ, réplication de bases, Kafka, pods K8s qui se parlent entre zones |
| **Entre régions** | Oui, partout | Réplication géo (GRS, CRR), DR actif-actif, lecture cross-région |
| **Sortie Internet** | Oui, par paliers dégressifs (petit volume gratuit/mois) | Le poste « surprise » le plus courant |
| NAT Gateway | Heure **+ Go traité** | Trafic vers le stockage du même cloud qui passe par le NAT = double peine |
| Private Endpoint / PrivateLink | Heure **+ Go traité** | Alternative gratuite pour le stockage : **gateway endpoint** S3/DynamoDB (AWS), **service endpoint** (Azure) |
| VNet/VPC peering | Au Go (Azure : entrée **et** sortie ; global peering plus cher) | Hub-and-spoke : le hub concentre le trafic → coût partagé |
| CDN | Au Go livré (moins cher que l'egress origine) | Réduit l'egress de l'origine et la latence |

**Réduire l'egress (ordre de réflexion)** :
1. **Rapprocher le compute de la donnée** (même région, même zone pour les flux massifs non critiques).
2. **Réduire le volume** : filtrer/agréger à la source, compression, formats colonnes (Parquet/Delta), *predicate pushdown*.
3. **Choisir le bon chemin** : gateway/service endpoint plutôt que NAT, peering plutôt que transit Internet.
4. **Cacher** : CDN, cache applicatif, réplica en lecture seulement si le volume lu le justifie.
5. **Topologie K8s** : *topology-aware routing* pour garder le trafic dans la zone.
6. Ne répliquer entre régions que si le **SLA/RPO** l'exige ; mesurer le coût de la DR.

### 3. Comment fonctionne la facturation cloud

- **Granularité** : ligne = (compte, ressource, meter/SKU, période) ; heure, jour ou mois selon l'export. La donnée du jour est **estimée** et se stabilise ensuite : Azure ajoute des charges tardives jusqu'à **72 h** après la clôture du mois.
- **Billed vs amortized** : voir FOCP. Rappel : *billed* = facture/trésorerie ; *amortized* (`EffectiveCost`) = showback, unit economics, forecast.
- **Overwrite vs append** : les exports quotidiens réécrivent le **mois en cours** (month-to-date). Le pipeline doit **remplacer la partition** du mois, pas l'ajouter (sinon doublons).

#### Exports natifs à connaître

| Fournisseur | Export | Points clés |
|---|---|---|
| **AWS** | **Data Exports** : **CUR 2.0**, **FOCUS 1.0 with AWS columns**, **FOCUS 1.2 with AWS columns**, cost optimization recommendations, carbon emissions | Vers S3, rafraîchi **au moins 1×/jour** (jusqu'à 3× : à vérifier, la doc ne confirme que « au moins une fois par jour ») ; CUR 2.0 : granularité horaire/jour/mois, *Include resource IDs*, *Split cost allocation data* (ECS, EKS, NAT, S3…) ; Parquet ou CSV gzip/zip ; overwrite ou nouvelle version |
| **Azure** | **Cost Management exports** : *Cost and usage details* **(actual)**, **(amortized)**, **(FOCUS)**, price sheet, reservation details/recommendations/transactions | Vers un storage account ; daily month-to-date ou mensuel ; CSV (gzip) ou **Parquet (snappy)** ; partitionnement + `manifest.json` ; overwrite par défaut ; FOCUS = actual **et** amortized dans un seul jeu (version de dataset **1.2-preview**) ; pas de scope management group pour FOCUS ; backfill 13 mois (portail), 7 ans (API) |
| **GCP** | **Cloud Billing export to BigQuery** : *Standard usage cost*, *Detailed usage cost* (niveau ressource), *Pricing*, *CUD metadata*, **FOCUS usage cost (Preview)** | Alimenté plusieurs fois par jour ; backfill limité (mois précédent en multi-région US/EU) → **activer tôt** ; le pricing n'est jamais rétroactif |
| **SaaS** | Databricks `system.billing.usage` + `list_prices`, Snowflake, etc. | Plusieurs éditeurs publient aussi du FOCUS |

#### Décision : quel export pour quel besoin ?

| Besoin | Export conseillé | Pourquoi |
|---|---|---|
| Rapprocher la facture Azure/AWS | Actual / CUR 2.0 (`BilledCost` si FOCUS) | Correspond au montant payable |
| Showback par équipe avec réservations/savings plans | Amortized ou **FOCUS** (`EffectiveCost`) | Étale les engagements |
| Vue multi-cloud homogène | **FOCUS** de chaque fournisseur | Même schéma, même sémantique |
| Coût par ressource / par pod | CUR 2.0 *resource IDs* + *split cost allocation* ; GCP *detailed* ; Azure FOCUS (ResourceId) | Granularité ressource |
| Calculer le coût d'une archi avant déploiement | Price sheet / Pricing export (FOCUS 1.5 : dataset *SKU Price*, preview) | Prix négociés |
| Piloter les engagements | Reservation details/transactions, CUD metadata, colonnes `CommitmentDiscount*` | Couverture et utilisation |

### 4. FOCUS en profondeur

**État de la spec (décembre 2026)** :
- **v1.5** ratifiée le **3 décembre 2026** (annonce le 10). 5 datasets : **Cost and Usage**, Billing Period, Contract Commitment, Invoice Detail, SKU Price (preview). Nouveautés : `PrincipalId`, `CredentialId`, `RequesterDetails` (qui a déclenché la dépense), `AllocatedServiceName`, facturation des **modèles IA** (tokens), aucune colonne supprimée ou renommée.
  - **AI Model Billing** (*supported feature*, non preview) : 6 propriétés dans `SkuPriceDetails` : identité du modèle `ModelDeveloper`, `ModelFamily`, `ModelId`, `ModelVersion` ; comptage `TokenDirection` (entrée ou sortie du modèle) et `TokenCacheAction` (lecture cache, écriture cache, non caché). Un token caché rapporté sur sa propre ligne n'est compté qu'**une fois** dans `ConsumedQuantity`. Nouvelles unités de comptage : `Characters`, `Images`, `Messages`, `Pages`.
  - **Attribution par demandeur** : `PrincipalId` (utilisateur ou compte de service, stable malgré la rotation des secrets), `CredentialId` (clé d'API, session : audit), `RequesterDetails`. Le demandeur sur la facture n'est pas toujours celui qui en profite (plateforme partagée → `AllocatedServiceName`).
  - **6 raffinements qui changent les résultats des requêtes** : List/Contracted séparent remises négociées et programmes d'engagement ; *consumption currency* pour les crédits de plateforme sans code ISO 4217 ; cohérence des SKU par `ServiceProviderName` (un `SkuPriceId` par palier) ; `ContractedUnitPrice` absent pour les contrats forfaitaires ; durée d'engagement exprimée dans la plus grande unité entière (« 1 Year » et non « 12 Months ») ; `ServiceSubcategory` *Bare Metal* séparé de *Virtual Machines*.
  - Preview aussi : dataset **SKU Price** (23 colonnes), cas *Catalog Discovery and Price Estimation* et *Rate Optimization and Contract Evaluation*.
- **v1.3** : `ProviderName` → **`ServiceProviderName`** + `HostProviderName` ; colonnes **`Allocated*`** pour le *split cost allocation* calculé par le fournisseur.
- Ce que livrent les fournisseurs aujourd'hui : AWS FOCUS 1.0 et 1.2, Azure 1.2-preview, GCP en preview. **Un jeu FOCUS 1.0 contient encore `ProviderName`** (piège en lab).
- L'examen vise la **logique** des colonnes, stable depuis la 1.0. La version exacte couverte par le cours FCE n'a pas pu être vérifiée (à vérifier).

#### Colonnes par famille (Cost and Usage)

| Famille | Colonnes | Sert à | Exemples de valeurs |
|---|---|---|---|
| **Compte** | `BillingAccountId/Name/Type`, `SubAccountId/Name/Type` | Allocation par hiérarchie, rapprochement par facture | `BillingAccountType` = *Billing Profile* ; `SubAccountName` = *prod-data* |
| **Fournisseur** | `ServiceProviderName`, `HostProviderName`, `InvoiceIssuerName` | Qui vend / qui héberge / qui facture | SaaS acheté via marketplace : vendeur = *Databricks*, émetteur = *Microsoft* |
| **Période** | `BillingPeriodStart/End`, `ChargePeriodStart/End` | Filtrer par mois de facture vs par date d'usage | `2027-10-01T00:00:00Z` |
| **Nature de la charge** | `ChargeCategory`, `ChargeClass`, `ChargeFrequency`, `ChargeDescription` | Séparer usage, achats, taxes, crédits, corrections | `Usage/Purchase/Tax/Credit/Adjustment` ; `Correction` ; `One-Time/Recurring/Usage-Based` |
| **Coûts** | `BilledCost`, `EffectiveCost`, `ListCost`, `ContractedCost`, `BillingCurrency` | Facture, amorti, économies | voir règles ci-dessous |
| **Prix** | `ListUnitPrice`, `ContractedUnitPrice`, `PricingCategory`, `PricingCurrency*` | Vérifier les tarifs, détecter le spot | `PricingCategory` = `Standard`, `Dynamic` (spot…), `Committed`, `Other` |
| **Quantités** | `PricingQuantity`/`PricingUnit`, `ConsumedQuantity`/`ConsumedUnit` | Unit economics, rightsizing | Pricing : *730 Hours* ou *1 000 Requests* ; Consumed : *730 Hours* |
| **Engagements** | `CommitmentDiscountId/Name/Type/Category/Status/Quantity/Unit` | Couverture, utilisation, gaspillage | `Category` = `Spend` ou `Usage` ; `Status` = `Used`/`Unused` ; `Type` = *Savings Plan* |
| **Capacité** | `CapacityReservationId/Status` | Réservations de capacité (sans remise) | `Used`/`Unused` |
| **Ressource** | `ResourceId`, `ResourceName`, `ResourceType`, `RegionId/Name`, `AvailabilityZone` | Allocation fine, egress par région | `RegionId` = *westeurope* |
| **Service** | `ServiceCategory`, `ServiceSubcategory`, `ServiceName` | Vue par catégorie homogène multi-cloud | `Compute`, `Storage`, `Networking`, `Databases`, `Analytics`, `AI and Machine Learning`… (19 valeurs) |
| **SKU** | `SkuId`, `SkuPriceId`, `SkuMeter`, `SkuPriceDetails` | Lier au catalogue de prix | — |
| **Métadonnées** | `Tags` (JSON), `Allocated*` (1.3+) | **Allocation** | `{"team":"data","env":"prod"}` |
| **Facture** | `InvoiceId`, `InvoiceDetailId` (depuis 1.4) | Rapprochement ligne à ligne | — |
| **Personnalisées** | **`x_…`** | Colonnes propres au fournisseur | `x_SkuMeterCategory`, colonnes AWS de l'export FOCUS |

#### Règles FOCUS à savoir appliquer
- `EffectiveCost = BilledCost` pour **Tax** et **Credit**, pour l'usage **non couvert**, et pour un **Purchase qui ne couvre rien** (ex. forfait de support).
- `EffectiveCost = 0` sur un **Purchase destiné à couvrir** d'autres charges (achat d'engagement). L'usage couvert porte `BilledCost = 0` et `EffectiveCost` = sa part de l'achat.
- Sur la période de l'engagement, quand les deux côtés sont dans le dataset : **Σ EffectiveCost (achat + couvert) = Σ BilledCost**. Sur un mois de facture, les sommes peuvent différer (achat upfront, engagement qui chevauche deux périodes).
- La part **inutilisée** d'un engagement apparaît dans des lignes `CommitmentDiscountStatus = Unused` (souvent sans `ResourceId`) : c'est le gaspillage d'engagement.
- `ChargeClass = Correction` : la ligne corrige une période **déjà close** (refund, crédit modifié). À exclure des comparaisons « mois courant ».
- **Tags** : objet JSON ; seulement des tags *finalisés* (une valeur par clé) ; héritage compte → ressource résolu par le fournisseur (la ressource gagne) ; tags fournisseur préfixés.
- **Colonnes personnalisées** : préfixe **`x_`** obligatoire (depuis la 1.0), après les colonnes FOCUS (recommandation SHOULD de la 1.0 et de la 1.1).
- Économies : `ListCost − ContractedCost` = négociation ; `ContractedCost − EffectiveCost` = engagements ; `ListCost − EffectiveCost` = total. *Effective Savings Rate* = (List − Effective) / List.

#### Convertir et exploiter
- **Exports FOCUS natifs** d'abord (AWS, Azure, GCP, OCI, plusieurs SaaS).
- Sinon **FOCUS converters** (GitHub `finopsfoundation/focus_converters`, CLI Python) ou les outils du **Microsoft FinOps toolkit**.
- **FOCUS Use Cases library** (focus.finops.org/use-cases) : questions FinOps classées par capability avec la requête SQL associée (*Analyze tag coverage*, *Identify unused commitments*, *Commitment discount coverage rate*, *Effective cost by service and region*…).
- **FOCUS Sandbox** : requêtes SQL sur des données réelles anonymisées (AWS, GCP, OCI, Azure).
- **Normalisation multi-cloud, points d'attention** : une seule devise de reporting (`BillingCurrency` peut différer d'un fournisseur à l'autre → taux de change daté et documenté) ; comparer par `ServiceCategory` / `ServiceSubcategory`, pas par noms de services ; comparer des quantités seulement à `PricingUnit` / `ConsumedUnit` identiques ; mapper la hiérarchie (`SubAccountId` = compte AWS, subscription Azure, projet GCP) et les clés de tags (casse, alias) ; garder les `x_` pour le détail propre au fournisseur.
- Contrôle qualité : **FOCUS validator** (KPI Data Ingestion) + Σ `BilledCost` par `InvoiceId` = facture.

### 5. Pipeline de données de coût (vue data engineer)

| Étape | Ce qu'on fait | Choix d'ingénieur / pièges |
|---|---|---|
| **Ingest** | Exports natifs vers S3 / ADLS / BigQuery, ou API | Lire le `manifest.json` (Azure) ; respecter overwrite ; idempotence ; alerte si un export manque |
| **Normalize** | Mapper vers **FOCUS** (natif ou converter) | Devise, fuseau UTC, typage décimal (ne pas tronquer les coûts), colonnes `x_` conservées |
| **Enrich** | Joindre tags, **CMDB**, annuaire équipes, données business | Règles de correction des tags (casse, alias), tags synthétiques, mapping compte → BU, répartition des coûts partagés |
| **Store** | Delta / Parquet partitionné par `BillingPeriodStart` + fournisseur | Remplacer la partition du mois (MERGE / `replaceWhere`), garder l'historique brut (*bronze*) |
| **Query / Serve** | Vues amorties, dashboards, API, alertes | Indiquer **périmètre, devise, base de coût, dernier rafraîchissement** ; self-service |

Contrôles automatiques utiles : Σ BilledCost = facture ; nb de lignes / jour stable ; % non tagué ; données du jour J-1 présentes ; *ETL Processing Time* < intervalle de mise à jour.

### 6. Stratégie de tags (vue ingénieur)

- **Hiérarchie d'abord** : organization/OU/account (AWS), management group/subscription/resource group (Azure), organization/folder/project (GCP). Une subscription par produit × environnement = allocation fiable sans tag.
- **Jeu minimal obligatoire** : `CostCenter`, `Owner`, `Env`, `App`/`Product` (+ `DataClassification` si besoin). Valeurs **contrôlées** (liste), casse normalisée, clés identiques entre clouds et **labels Kubernetes**.
- **Enforcement au provisioning (shift left)** : tags par défaut dans les modules IaC (Terraform `default_tags`, Bicep), contrôle en CI (policy as code), Azure Policy `deny`/`modify`, AWS **Tag Policies** + SCP, GCP Org Policy.
- **Activer les tags côté facturation** : AWS exige d'**activer** les *cost allocation tags* (backfill possible jusqu'à 12 mois, à vérifier) ; Azure **tag inheritance** de Cost Management applique les tags de subscription/RG aux lignes de coût.
- On ne retague pas le passé dans la donnée de facturation (hors backfill/héritage fournisseur) : commencer **tôt**.
- **KPI tag coverage** = Σ coût des lignes avec les tags obligatoires / Σ coût taguable × 100 (calculé en `EffectiveCost`, sur l'usage). Cible Framework : *tagging compliance* > 90 %.

**Azure Policy appliquée aux tags** :

| Effet | Usage tag |
|---|---|
| `deny` | Bloquer la création d'un RG sans `CostCenter` (mode `All` car cible un RG) |
| `modify` | Ajouter / hériter un tag (mode `Indexed` pour les ressources) ; opérations `add` (n'écrase pas) ou `addOrReplace` (impose) |
| `audit` | Mesurer la conformité sans bloquer (étape *crawl*) |

```json
"policyRule": {
  "if": { "field": "tags['CostCenter']", "exists": "false" },
  "then": {
    "effect": "modify",
    "details": {
      "roleDefinitionIds": ["/providers/microsoft.authorization/roleDefinitions/b24988ac-6180-42a0-ab88-20f7382dd24c"],
      "operations": [{ "operation": "add", "field": "tags['CostCenter']",
                       "value": "[resourcegroup().tags['CostCenter']]" }]
    }
  }
}
```
`modify` corrige les nouvelles ressources ; pour l'existant il faut une **tâche de remédiation** (identité managée avec le rôle de `roleDefinitionIds`, ici Contributor).

#### Décision : que faire du non taggable ?

| Cas | Exemple | Traitement |
|---|---|---|
| Ressource non taggable mais dans un compte dédié | Disques managés de cluster, ressources enfants | **Hiérarchie** : le compte/subscription porte l'allocation |
| Charge sans ressource | Achat d'engagement, support, taxes | Achat : allouer via l'usage couvert (`EffectiveCost`) ; support/taxes : **règle de coût partagé** (proportionnelle) |
| Partage technique | Hub réseau, NAT, firewall, cluster K8s | **Proxy metric** (Go, flux, CPU) ou split fourni par le fournisseur (`Allocated*`, AWS split cost allocation) |
| Marketplace / SaaS | Licence tierce | Compte acheteur + `ServiceProviderName` ; mapping par contrat |
| API de modèles IA (tokens) | Facture directe d'un fournisseur de modèles, nouveaux SKU sans tags | **Une clé d'API par équipe / application / centre de coût**, passerelle IA qui journalise l'appelant ; FOCUS 1.5 `CredentialId` / `PrincipalId` ; showback avant chargeback (paper *AI FinOps Overview*) |
| Vraiment inconnu | Ressource orpheline | Rester **visible** comme non alloué, enquête (logs d'activité, propriétaire du compte), KPI *Uncategorized Cost %* |

### 7. Méthodes d'allocation par type de ressource

| Type de ressource | Méthode recommandée | Donnée |
|---|---|---|
| Ressource dédiée à une équipe | Directe (tag ou compte) | `Tags`, `SubAccountName` |
| Environnement complet (dev, sandbox) | Hiérarchie | Subscription / account / project |
| Engagement (RI, savings plan, CUD) | Amorti sur l'usage couvert ; **unused** → central ou au prorata | `EffectiveCost`, `CommitmentDiscountStatus` |
| Plateforme data partagée (Databricks, Spark) | Proxy : DBU ou temps de calcul par job/tag | `system.billing.usage`, tags de cluster/job |
| Cluster Kubernetes | Requests / usage / max + idle (voir §8) | OpenCost, split cost allocation |
| Réseau partagé, observabilité, sécurité | Proxy (Go, logs ingérés) ou proportionnel | Métriques de monitoring |
| Support, taxes, crédits globaux | Proportionnel à la dépense directe | `ChargeCategory` |

Méthodes de partage (proportional, even split, fixed, proxy, informed ignore) : détaillées dans la fiche FOCP. KPI : **Allocation Accuracy Index** = coûts directement attribués / coût total d'infrastructure × 100 ; validation : coûts partagés répartis / coûts partagés = 100 %.

### 8. Kubernetes et conteneurs

Problème : la facture voit des **nœuds** (VM), pas des pods. Il faut combiner facture + métriques K8s + labels.

| Méthode | Principe | + | − |
|---|---|---|---|
| **Requests** | Coût = ressources demandées × prix unitaire | Tout le réservé est payé → incite à ajuster les requests | Requests absentes ou sous-déclarées faussent tout |
| **Usage réel** | Coût = consommé | « Je paie ce que j'utilise » | L'**idle** reste non alloué ; incite à surprovisionner |
| **max(request, usage)** | Le plus grand des deux (OpenCost, AWS split cost allocation sur une base comparable) | Couvre le burst au-delà des requests | Plus complexe à expliquer |

- **Prix unitaire** : coût du nœud (amorti) réparti entre CPU et mémoire (ex. ratio de prix CPU/Go du fournisseur), éventuellement GPU.
- **Idle** = coût des nœuds − coût alloué aux workloads (OpenCost : *cluster idle cost*). Options : central (plateforme), réparti au prorata, ou montré à part pour pousser l'optimisation. Le paper FinOps pose la question « *Who pays for the rest (idle time / cycles)?* » : c'est une **décision explicite**.
- **Overhead partagé** : control plane managé (frais fixes par cluster, ex. 0,10 $/cluster/h sur EKS et GKE, voir fiche 02 § 8), `kube-system`, DaemonSets, ingress/LB, logs, monitoring, sécurité → coût partagé.
- **Dimensions** : namespace obligatoire sur les gros clusters, labels `team`/`app`/`env`/`cost-center` **alignés sur les tags cloud**.
- **Outils** : **OpenCost** (spec et outil open source CNCF, allocation par conteneur puis agrégation par namespace/label/controller), AWS **split cost allocation data** (EKS/ECS dans CUR), FOCUS `Allocated*`.
- Paper FinOps *Calculating Container Costs* : commencer simple (Crawl/Walk/Run), proportionnel au départ.

#### Décision : quelle méthode K8s ?

| Situation | Méthode |
|---|---|
| Requests bien posées, objectif : responsabiliser sur le réservé | **Requests** + idle montré à part |
| Workloads qui burstent au-delà des requests | **max(request, usage)** |
| Cluster mutualisé, équipes immatures, premier showback | **Proportionnel** simple (par CPU ou namespace), idle au central |
| Jobs batch/éphémères | Usage (ou request) × durée par job, label de job obligatoire |

### 9. Anomalies côté ingénieur

Cycle Framework : **détecter → notifier le bon propriétaire → analyser / catégoriser (vrai ou faux positif) → résoudre** (corriger l'environnement **ou** ajuster l'attendu) **→ documenter**.

| | Budget | Détection d'anomalie |
|---|---|---|
| Logique | Seuil fixe cumulé sur une période | Écart à ce qui était attendu (modèle sur l'historique) |
| Détecte | Dépassement d'enveloppe | Pic soudain, même sous le budget |
| Azure | Seuils **Actual** ou **Forecasted** (%), email / action group ; **ne bloque jamais** les ressources | Quotidien par subscription, modèle **WaveNet** sur **60 jours**, exécuté **36 h** après la fin de la journée UTC ; règle d'alerte au scope **subscription** uniquement (5 max) |

- Détecter **par sous-catégorie** (service × compte × tag), pas sur le total net (un crédit peut masquer un pic).
- Le **routage** s'appuie sur les métadonnées d'allocation : pas de tag, pas de propriétaire, pas d'action.
- Exclure ou traiter à part `ChargeClass = Correction` et les achats (`Purchase`) pour éviter les faux positifs.
- Les lancements prévus génèrent des anomalies → Engineering **prévient** en amont et documente.

## Mind map
```mermaid
mindmap
  root((Coûts et allocation))
    Cloud journey
      Premiers workloads
      Croissance multi comptes
      Échelle multi cloud
    Cost drivers
      Compute et licences
      Stockage et transactions
      Egress et inter AZ
      Services managés
    Données de facturation
      Exports natifs
      Billed vs amorti
      Pipeline ingest normalize enrich
    FOCUS
      Quatre colonnes de coût
      ChargeCategory et ChargeClass
      Colonnes engagement
      Tags et colonnes x
      Version 1.5
    Allocation
      Hiérarchie de comptes
      Tags obligatoires
      Enforcement au provisioning
      Non taggable
      Coûts partagés
    Kubernetes
      Requests vs usage
      Idle et overhead
      Namespace et labels
      OpenCost
    Anomalies
      Par sous catégorie
      Router via tags
      Corriger ou ajuster
```

## Cheat codes
- **« B-E-L-C »** : *Billed* = facture, *Effective* = amorti, *List* = catalogue, *Contracted* = négocié.
- **« L ≥ C ≥ E »** (en agrégé) : chaque écart = une remise (négociée, puis engagement). La part **Unused** réduit l'économie d'engagement.
- **« Un Petit Taxi Coûte Assez »** : `ChargeCategory` = Usage, Purchase, Tax, Credit, Adjustment ; `ChargeClass` = Correction (période close).
- **« Achat qui couvre = 0 effectif »** : seul l'achat **d'engagement** a `EffectiveCost = 0` ; un forfait de support garde `EffectiveCost = BilledCost`.
- **« Used / Unused »** : `CommitmentDiscountStatus = Unused` = gaspillage d'engagement.
- **« x_ = hors spec »** : toute colonne propre au fournisseur commence par `x_`.
- **« Vendeur, hébergeur, facturier »** : `ServiceProviderName`, `HostProviderName`, `InvoiceIssuerName`.
- **« FOCUS 1.0 = ProviderName, 1.3+ = ServiceProviderName »**.
- **« Daily export = remplacer le mois, pas l'ajouter »**.
- **« Entrer gratuit, sortir payant, traverser coûte »** : egress Internet, inter-région, inter-AZ (AWS/GCP).
- **« Compute près de la donnée »** : le premier levier egress.
- **« Hiérarchie = squelette, tags = détail, proxy = partagé »**.
- **« Deny le parent, Modify l'enfant, Remédier l'existant »**.
- **« max(request, usage) + idle explicite »** : le réflexe K8s.
- **« Budget = enveloppe, anomalie = surprise »**.
- **« Une clé, une équipe »** : allocation des API IA sans tags.
- **« Modèle et tokens dans SkuPriceDetails, appelant dans PrincipalId / CredentialId »** (FOCUS 1.5).

## Pièges d'examen
- Comparer des équipes ou calculer un coût unitaire → **`EffectiveCost`** ; rapprocher la facture → **`BilledCost`**.
- « Toute ligne `Purchase` a un EffectiveCost nul » → **faux** : seulement les achats qui couvrent d'autres charges (engagements).
- « Σ EffectiveCost = Σ BilledCost sur chaque mois » → **pas forcément** : vrai sur l'ensemble achat + usage couvert de la période d'engagement, pas pour un achat upfront vu sur un seul mois.
- Coût du mois doublé après quelques jours → export quotidien **ajouté** au lieu de **remplacé**.
- « Le trafic entre zones est gratuit partout » → **faux** : facturé sur AWS et GCP ; gratuit sur Azure depuis 2024.
- « Passer par un NAT Gateway pour atteindre le stockage du même cloud est neutre » → **faux** : Go traité facturé ; utiliser un gateway/service endpoint.
- « Allouer K8s à l'usage réel répartit 100 % du coût » → **faux** : l'idle reste à traiter.
- « Un tag ajouté aujourd'hui recolore tout l'historique » → **non** en général (sauf backfill/héritage proposé par le fournisseur).
- « Tagué = alloué » → **non** : un cluster tagué `platform` reste un coût **partagé** à répartir entre équipes.
- `audit` mesure, `deny` bloque, `modify` corrige : « sans bloquer les déploiements » → `modify` ou `audit`.
- Une VM « Stopped » sans *deallocated* reste facturée ; les disques restent facturés même désalloués.
- Une anomalie peut être légitime : « ajuster l'attendu et documenter », pas « supprimer la ressource ».
- Un Azure budget **n'arrête rien**.
- FOCUS = **spécification**, pas un outil ; le *converter* et le *validator* sont des outils autour.
- Coûts d'API IA impossibles à taguer → la réponse est l'**instrumentation** (clé d'API par équipe, passerelle), pas « laisser en non alloué ».
- FOCUS 1.5 : les infos de modèle IA et de tokens sont des **propriétés de `SkuPriceDetails`**, pas de nouvelles colonnes de premier niveau ; les colonnes d'identité (`PrincipalId`, `CredentialId`) disent **qui a appelé**, pas qui en tire la valeur.

## Lab guidé

**Durée : 60–90 min · Coût : 0 €** (DuckDB en local ; ou Databricks Free Edition).
Objectif : répondre à des questions d'allocation en SQL sur des données FOCUS.

### Étape 0 — Préparer (5 min)
- DuckDB : `winget install DuckDB.cli` (ou `pip install duckdb` et l'API Python). Lancer `duckdb lab.duckdb`.
- Variante Databricks : créer un notebook SQL ; remplacer `json_extract_string(Tags,'$.team')` par `get_json_object(Tags,'$.team')`. `GROUP BY ALL` et `FILTER (WHERE …)` fonctionnent aussi.

### Étape 1 — Créer un mini-jeu FOCUS contrôlé (10 min)
15 lignes, octobre 2027, un savings plan mensuel de 1 000 € (`sp-001`) dont 100 € inutilisés, un cluster K8s partagé, des lignes sans tag, une taxe, un crédit, une correction.

```sql
CREATE OR REPLACE TABLE focus_lab (
  ChargePeriodStart DATE, ChargeCategory VARCHAR, ChargeClass VARCHAR, ChargeFrequency VARCHAR,
  ServiceProviderName VARCHAR, ServiceName VARCHAR, ServiceCategory VARCHAR, SubAccountName VARCHAR,
  ResourceId VARCHAR, RegionId VARCHAR, PricingCategory VARCHAR,
  CommitmentDiscountId VARCHAR, CommitmentDiscountType VARCHAR, CommitmentDiscountStatus VARCHAR,
  ListCost DECIMAL(12,2), ContractedCost DECIMAL(12,2), BilledCost DECIMAL(12,2), EffectiveCost DECIMAL(12,2),
  Tags VARCHAR);
INSERT INTO focus_lab VALUES
('2027-10-01','Usage',NULL,'Usage-Based','CloudA','Virtual Machines','Compute','prod-web','vm-web-01','westeurope','Standard',NULL,NULL,NULL,1200,1080,1080,1080,'{"team":"web","env":"prod"}'),
('2027-10-01','Usage',NULL,'Usage-Based','CloudA','Virtual Machines','Compute','prod-web','vm-web-02','westeurope','Committed','sp-001','Savings Plan','Used',1500,1350,0,900,'{"team":"web","env":"prod"}'),
('2027-10-01','Usage',NULL,'Usage-Based','CloudA','Virtual Machines','Compute','shared',NULL,'westeurope','Committed','sp-001','Savings Plan','Unused',0,0,0,100,NULL),
('2027-10-01','Purchase',NULL,'Recurring','CloudA','Savings Plan','Compute','shared','sp-001',NULL,'Committed','sp-001','Savings Plan',NULL,1000,1000,1000,0,NULL),
('2027-10-01','Usage',NULL,'Usage-Based','CloudA','Databricks','Analytics','prod-data','dbx-ws-01','westeurope','Standard',NULL,NULL,NULL,2000,1800,1800,1800,'{"team":"data","env":"prod"}'),
('2027-10-01','Usage',NULL,'Usage-Based','CloudA','Storage','Storage','prod-data','adls-01','westeurope','Standard',NULL,NULL,NULL,400,400,400,400,'{"team":"data","env":"prod"}'),
('2027-10-01','Usage',NULL,'Usage-Based','CloudA','Bandwidth','Networking','prod-data','adls-01','westeurope','Standard',NULL,NULL,NULL,300,300,300,300,'{"team":"data","env":"prod"}'),
('2027-10-01','Usage',NULL,'Usage-Based','CloudA','Bandwidth','Networking','shared','vnet-hub','westeurope','Standard',NULL,NULL,NULL,150,150,150,150,NULL),
('2027-10-01','Usage',NULL,'Usage-Based','CloudA','Kubernetes Service','Compute','prod-platform','aks-01','westeurope','Standard',NULL,NULL,NULL,2400,2400,2400,2400,'{"team":"platform","env":"prod"}'),
('2027-10-01','Usage',NULL,'Usage-Based','CloudA','Storage','Storage','dev-sandbox','snap-old-42','westeurope','Standard',NULL,NULL,NULL,250,250,250,250,NULL),
('2027-10-01','Tax',NULL,'Recurring','CloudA','Tax','Other','shared',NULL,NULL,NULL,NULL,NULL,NULL,0,0,500,500,NULL),
('2027-10-01','Credit',NULL,'One-Time','CloudA','Credits','Other','prod-ml',NULL,NULL,NULL,NULL,NULL,NULL,0,0,-200,-200,'{"team":"ml"}'),
('2027-10-01','Usage',NULL,'Usage-Based','CloudA','GPU VMs','AI and Machine Learning','prod-ml','gpu-01','swedencentral','Standard',NULL,NULL,NULL,1600,1600,1600,1600,'{"team":"ml","env":"prod"}'),
('2027-10-01','Purchase',NULL,'Recurring','CloudA','Support','Other','shared',NULL,NULL,'Standard',NULL,NULL,NULL,600,600,600,600,NULL),
('2027-10-01','Usage','Correction','Usage-Based','CloudA','Databricks','Analytics','prod-data','dbx-ws-01','westeurope','Standard',NULL,NULL,NULL,-50,-50,-50,-50,'{"team":"data","env":"prod"}');
```

### Étape 2 — 8 requêtes d'allocation (30 min)
Résultats attendus vérifiés avec DuckDB.

```sql
-- Q1. Billed vs effective par ChargeCategory (et totaux)
SELECT ChargeCategory, SUM(BilledCost) AS billed, SUM(EffectiveCost) AS effective
FROM focus_lab GROUP BY ALL ORDER BY billed DESC;

-- Q2. Coût amorti par catégorie de service (usage + achats)
SELECT ServiceCategory, SUM(EffectiveCost) AS effective,
       ROUND(100 * SUM(EffectiveCost) / SUM(SUM(EffectiveCost)) OVER (), 1) AS pct
FROM focus_lab WHERE ChargeCategory IN ('Usage','Purchase')
GROUP BY ALL ORDER BY effective DESC;

-- Q3. Coût par tag team : billed vs amorti
SELECT COALESCE(json_extract_string(Tags,'$.team'),'(untagged)') AS team,
       SUM(BilledCost) AS billed, SUM(EffectiveCost) AS effective
FROM focus_lab GROUP BY ALL ORDER BY effective DESC;

-- Q4. Tag coverage sur l'usage (en EffectiveCost)
SELECT SUM(EffectiveCost) AS total_usage,
       SUM(EffectiveCost) FILTER (WHERE json_extract_string(Tags,'$.team') IS NULL) AS untagged,
       ROUND(100.0 * SUM(EffectiveCost) FILTER (WHERE json_extract_string(Tags,'$.team') IS NOT NULL)
             / SUM(EffectiveCost), 1) AS tag_coverage_pct
FROM focus_lab WHERE ChargeCategory = 'Usage';

-- Q5. Liste des lignes d'usage sans tag (à investiguer)
SELECT ServiceName, ResourceId, SubAccountName, EffectiveCost
FROM focus_lab
WHERE ChargeCategory = 'Usage' AND json_extract_string(Tags,'$.team') IS NULL
ORDER BY EffectiveCost DESC;

-- Q6. Couverture des engagements (compute éligible, base ContractedCost)
SELECT SUM(ContractedCost) FILTER (WHERE CommitmentDiscountStatus = 'Used') AS covered,
       SUM(ContractedCost) FILTER (WHERE ServiceCategory = 'Compute' AND ChargeCategory = 'Usage'
                                  AND COALESCE(CommitmentDiscountStatus,'') <> 'Unused') AS eligible,
       ROUND(100.0 * covered / eligible, 1) AS coverage_pct
FROM focus_lab;

-- Q7. Utilisation de l'engagement
SELECT CommitmentDiscountId,
       SUM(EffectiveCost) FILTER (WHERE CommitmentDiscountStatus = 'Used')   AS used_cost,
       SUM(EffectiveCost) FILTER (WHERE CommitmentDiscountStatus = 'Unused') AS unused_cost,
       ROUND(100.0 * used_cost / (used_cost + unused_cost), 1) AS utilization_pct
FROM focus_lab WHERE CommitmentDiscountStatus IS NOT NULL GROUP BY ALL;

-- Q8. Décomposition des économies (usage hors corrections)
SELECT SUM(ListCost) AS list, SUM(ContractedCost) AS contracted, SUM(EffectiveCost) AS effective,
       SUM(ListCost) - SUM(ContractedCost)      AS negotiated_savings,
       SUM(ContractedCost) - SUM(EffectiveCost) AS commitment_savings,
       ROUND(100.0 * (SUM(ListCost) - SUM(EffectiveCost)) / SUM(ListCost), 1) AS esr_pct
FROM focus_lab WHERE ChargeCategory = 'Usage' AND ChargeClass IS NULL;
```

**Résultats attendus**

| Requête | Résultat | À retenir |
|---|---|---|
| Q1 | Usage 7 930 / **8 930** · Purchase **1 600 / 600** · Tax 500 / 500 · Credit −200 / −200 · **Total 9 830 = 9 830** | Le savings plan (1 000 €) passe de Purchase (billed) à Usage (effective) ; le support (600 €) reste en Purchase |
| Q2 | Compute 4 480 (47,0 %) · Analytics 1 750 · AI and ML 1 600 · Storage 650 · Other 600 · Networking 450 | — |
| Q3 | data 2 450/2 450 · platform 2 400/2 400 · **web 1 080 / 1 980** · (untagged) 2 500 / 1 600 · ml 1 400/1 400 | En billed, web semble ne pas payer ses VM couvertes |
| Q4 | total 8 930 · untagged 500 · **coverage 94,4 %** | Le cluster tagué `platform` compte comme tagué mais reste partagé |
| Q5 | snap-old-42 250 · vnet-hub 150 · ligne Unused (sans ResourceId) 100 | Snapshot orphelin = action d'optimisation ; hub = coût partagé ; unused = gaspillage d'engagement |
| Q6 | covered 1 350 · eligible 4 830 · **coverage 28,0 %** | Faible couverture → potentiel d'engagement **après** rightsizing |
| Q7 | sp-001 : used 900 · unused 100 · **utilization 90,0 %** | — |
| Q8 | list 9 800 · contracted 9 330 · effective 8 980 · négociation 470 · engagement 350 · **ESR 8,4 %** | L'économie d'engagement = (1 350 − 900) − 100 unused |

### Étape 3 — Rejouer sur un vrai échantillon FOCUS (15 min)
- Télécharger `focus_sample.csv` (1 000 lignes, FOCUS **1.0**, AWS + Microsoft + Oracle, septembre 2024) depuis le dépôt GitHub `FinOps-Open-Cost-and-Usage-Spec/FOCUS-Sample-Data`, dossier `FOCUS-1.0/`.
- Charger (les nulls sont écrits `NULL`) :

```sql
CREATE TABLE focus_raw AS
SELECT * FROM read_csv('focus_sample.csv', header = true, nullstr = 'NULL');
SELECT ProviderName, ChargeCategory, COUNT(*) AS n,
       ROUND(SUM(BilledCost),2) AS billed, ROUND(SUM(EffectiveCost),2) AS effective
FROM focus_raw GROUP BY ALL ORDER BY 1, 2;
```
- Adapter Q2 à Q5 : `ProviderName` (et non `ServiceProviderName`, colonne 1.3+), clés de tags `application`, `environment`, `business_unit`.
- **Forme attendue** : ~5 lignes (AWS Usage/Credit, Microsoft Usage, Oracle Usage/Adjustment) ; montants très faibles (quelques USD) ; 4 lignes `Used` d'un *Savings Plan* ; billed ≠ effective sur AWS (savings plan, crédit).
- Option : avec une subscription Azure EA/MCA, créer un export **Cost and usage details (FOCUS)** en Parquet vers un storage account (coût : centimes de stockage), puis le lire avec `read_parquet`. Non disponible pour les subscriptions pay-as-you-go (MOSP).
- Option : rejouer une requête de la **FOCUS Use Cases library** (ex. *Analyze tag coverage*).

### Étape 4 — Exercice papier Kubernetes (15 min)
Cluster partagé `aks-01` : **2 400 €/mois** (ligne Q3 *platform*), capacité **48 vCPU / 192 GiB**. Convention : 1 600 € pour le CPU (**33,33 €/vCPU**), 800 € pour la mémoire (**4,1667 €/GiB**).

| Namespace | Request vCPU / GiB | Usage moyen vCPU / GiB |
|---|---|---|
| web | 16 / 64 | 10 / 40 |
| data | 8 / 32 | 12 / 36 |
| ml | 8 / 16 | 4 / 8 |
| kube-system | 4 / 8 | 4 / 8 |

Travail : coût par namespace selon (a) requests, (b) usage, (c) max(request, usage) ; idle de chaque méthode ; puis répartir idle + `kube-system` au prorata de (c) entre web, data, ml.

<details><summary>Solution</summary>

| Namespace | (a) Requests | (b) Usage | (c) max |
|---|---|---|---|
| web | 800,00 | 500,00 | 800,00 |
| data | 400,00 | 550,00 | 550,00 (CPU 12 × 33,33 + mém. 36 × 4,17) |
| ml | 333,33 | 166,67 | 333,33 |
| kube-system | 166,67 | 166,67 | 166,67 |
| **Alloué** | 1 700,00 | 1 383,33 | 1 850,00 |
| **Idle** | **700,00** | **1 016,67** | **550,00** |

Répartition (c) : coût partagé = idle 550 + kube-system 166,67 = **716,67 €** ; base web + data + ml = 1 683,33.

| Équipe | Direct (c) | Part | Partagé | **Total** |
|---|---|---|---|---|
| web | 800,00 | 47,52 % | 340,59 | **1 140,59** |
| data | 550,00 | 32,67 % | 234,16 | **784,16** |
| ml | 333,33 | 19,80 % | 141,91 | **475,25** |
| **Total** | | | 716,67 | **2 400,00** ✓ |

Lecture : à l'usage, data (qui dépasse ses requests) paierait plus que web alors que web bloque 16 vCPU. Le max fait payer le burst **et** le réservé ; l'idle restant reste à décider (central ou prorata).
</details>

### Étape 5 — Cleanup (2 min)
- DuckDB : `DROP TABLE focus_lab; DROP TABLE focus_raw;` puis supprimer `lab.duckdb` et le CSV.
- Azure (si utilisé) : supprimer l'export (Cost Management → Exports → Delete) et le container/storage account.
- Databricks : supprimer les tables et arrêter le compute.

## Questions d'entraînement

**Q1. [Data]** An organization runs workloads on two cloud providers and a SaaS data platform. Engineers need hourly, resource-level cost data in one schema to build team showback. What is the best data source?
- A) Monthly PDF invoices from each provider
- B) FOCUS-formatted cost and usage exports from each provider, loaded into a central data store
- C) Screenshots of each provider's cost console exported weekly
- D) A monthly summary by service downloaded from each billing portal

<details><summary>Réponse</summary><b>B.</b> Les exports FOCUS donnent la granularité ressource/heure dans un schéma commun, idéal pour un dépôt central. A : la facture est agrégée et non exploitable par ressource. C : ni automatisable ni normalisé. D : granularité mensuelle par service, insuffisante pour l'allocation par équipe.</details>

**Q2. [FOCUS]** In a FOCUS dataset, which rows represent the portion of a commitment discount that was paid for but not used?
- A) Rows where ChargeCategory is Credit
- B) Rows where CommitmentDiscountStatus is Unused
- C) Rows where PricingCategory is Dynamic
- D) Rows where ChargeClass is Correction

<details><summary>Réponse</summary><b>B.</b> <code>CommitmentDiscountStatus = Unused</code> marque la part inutilisée d'un engagement. A : un crédit est un avoir du fournisseur. C : Dynamic = prix variable (ex. spot). D : Correction = rectification d'une période close.</details>

**Q3. [FOCUS]** Which calculation isolates the savings generated only by commitment discounts?
- A) ListCost − ContractedCost
- B) ListCost − BilledCost
- C) ContractedCost − EffectiveCost
- D) BilledCost − EffectiveCost

<details><summary>Réponse</summary><b>C.</b> ContractedCost inclut déjà la négociation ; l'écart avec EffectiveCost vient des engagements. A : c'est la remise négociée. B : mélange négociation et effet de trésorerie des achats. D : différence de base (facturé vs amorti), pas une économie.</details>

**Q4. [FOCUS]** A provider wants to add its own column, not defined by FOCUS, to its FOCUS export. What does the specification require?
- A) The column name must start with the prefix x_
- B) The column must replace an existing FOCUS column with a similar meaning
- C) Custom columns are forbidden in a conformant dataset
- D) The column must be stored inside the Tags column

<details><summary>Réponse</summary><b>A.</b> Les colonnes personnalisées doivent porter le préfixe <code>x_</code> pour éviter les collisions avec les futures colonnes FOCUS. B : on ne détourne pas une colonne normée. C : elles sont autorisées. D : Tags contient les tags utilisateur et fournisseur, pas des colonnes de schéma.</details>

**Q5. [Data]** A daily cost export rewrites month-to-date data each day. After a week, the team's dashboard shows costs several times higher than the provider's portal. What is the most likely cause?
- A) The provider applied a price increase
- B) The pipeline appends each daily file instead of replacing the month's partition
- C) Tags were removed from resources
- D) The dashboard uses EffectiveCost instead of BilledCost

<details><summary>Réponse</summary><b>B.</b> Chaque fichier quotidien contient tout le mois à date ; les empiler crée des doublons. Il faut remplacer la partition du mois. A : la hausse serait visible aussi dans le portail. C : des tags manquants changent la répartition, pas le total. D : billed et effective ne diffèrent pas d'un facteur plusieurs.</details>

**Q6. [Data]** Commitment purchases and the enterprise support fee cannot carry resource tags. What is the recommended handling?
- A) Exclude them from showback reports
- B) Allocate commitments through amortized cost on covered usage, and distribute support with an explicit shared-cost rule
- C) Assign them all to the team with the highest spend
- D) Wait until the provider supports tags on these charges

<details><summary>Réponse</summary><b>B.</b> L'amortissement (EffectiveCost) porte l'engagement sur l'usage couvert, et le support suit une règle de partage explicite (souvent proportionnelle). A : masquer des coûts fausse le showback. C : arbitraire, sans lien avec la consommation. D : on n'attend pas, on applique une règle documentée.</details>

**Q7. [Data]** In a shared Kubernetes cluster, one team regularly bursts above its CPU requests while another reserves large requests it rarely uses. Which allocation basis charges both behaviors fairly?
- A) Actual usage only
- B) Requests only
- C) The greater of requests and usage for each workload
- D) Even split across namespaces

<details><summary>Réponse</summary><b>C.</b> max(request, usage) fait payer le réservé à celui qui surdimensionne et le burst à celui qui dépasse (méthode de la spec OpenCost). A : la sur-réservation ne serait pas payée. B : le burst au-delà des requests serait gratuit. D : ignore toute consommation réelle.</details>

**Q8. [Data]** A cluster costs 10,000 per month. Workload allocations based on requests total 7,000. How should the remaining 3,000 be treated?
- A) Ignored, since it is not linked to any workload
- B) As idle cost, handled through an explicit decision: platform budget or proportional redistribution
- C) As a provider billing error to dispute
- D) Charged entirely to the kube-system namespace owner

<details><summary>Réponse</summary><b>B.</b> C'est l'idle (capacité payée non allouée). Il doit rester visible et suivre une règle explicite. A : l'ignorer fait tomber l'allocation sous 100 %. C : c'est de la capacité réelle facturée, pas une erreur. D : kube-system est un overhead parmi d'autres, il ne porte pas tout l'idle.</details>

**Q9. [Cloud Journey for Organizations]** A startup has just moved its first workloads to a single cloud account. Which FinOps data investment is most appropriate now?
- A) Build a multi-cloud FOCUS data lake with CMDB enrichment
- B) Use native cost tools, set budgets and establish account structure and mandatory tags early
- C) Purchase three-year commitments for all current resources
- D) Deploy a third-party Kubernetes cost platform

<details><summary>Réponse</summary><b>B.</b> On dimensionne la donnée à la valeur actuelle : outils natifs, budgets, bonne structure et tags dès le début (on ne retague pas le passé). A : surdimensionné pour un seul compte. C : engagement prématuré, avant de connaître l'usage. D : aucun cluster partagé mentionné.</details>

**Q10. [Data]** A Spark cluster in region A reads 50 TB per month from object storage in region B. Data transfer is now the second largest cost line. What is the most effective first action?
- A) Buy a commitment discount for the cluster
- B) Run the compute in the same region as the data, or move the data next to the compute
- C) Route the traffic through a NAT gateway
- D) Increase the cluster size to finish jobs faster

<details><summary>Réponse</summary><b>B.</b> Le transfert inter-région est facturé au Go : rapprocher compute et donnée supprime le poste. A : réduit le prix du compute, pas celui du transfert. C : ajoute des frais de traitement au Go. D : le volume transféré reste le même.</details>

**Q11. [FOCUS]** A company buys a SaaS product through a cloud provider's marketplace. In FOCUS, how do ServiceProviderName and InvoiceIssuerName typically differ?
- A) Both contain the cloud provider
- B) ServiceProviderName is the SaaS vendor; InvoiceIssuerName is the cloud provider that issues the invoice
- C) ServiceProviderName is the cloud provider; InvoiceIssuerName is the SaaS vendor
- D) Both are null for marketplace charges

<details><summary>Réponse</summary><b>B.</b> ServiceProviderName = qui fournit le service ; InvoiceIssuerName = qui émet la facture (ici la marketplace du cloud). A : perd l'information sur le vendeur. C : inverse les rôles. D : ces colonnes servent justement à ce cas.</details>

**Q12. [Data-Driven Decision Making]** The current month shows a negative Usage row with ChargeClass = Correction. How should engineers interpret it in a month-over-month trend?
- A) As a cost reduction caused by this month's optimizations
- B) As an adjustment to a previously closed billing period, to analyze separately from current usage
- C) As a tax refund
- D) As unused commitment

<details><summary>Réponse</summary><b>B.</b> Correction signale une rectification d'une période déjà close (refund, crédit modifié) : à isoler pour ne pas fausser la tendance ni les anomalies. A : aucune optimisation du mois en cause. C : une taxe aurait ChargeCategory = Tax. D : l'inutilisé est signalé par CommitmentDiscountStatus = Unused.</details>

**Q13. [FOCUS — AI]** Five product teams call the same generative AI model provider, which bills tokens directly and does not support resource tags. Leadership wants monthly showback per team, including how much of the input was served from the prompt cache. Which approach fits best?
- A) Split the AI bill evenly across the five teams
- B) Issue one API key (credential) per team/application, route calls through a gateway that logs the caller, and use FOCUS 1.5 CredentialId / PrincipalId plus the TokenDirection and TokenCacheAction properties in SkuPriceDetails when the provider supplies them
- C) Leave AI spend as unallocated until the provider adds tag support
- D) Allocate the AI bill in proportion to each team's compute spend

<details><summary>Réponse</summary><b>B.</b> Le paper <i>AI FinOps Overview</i> recommande une clé d'API par équipe / application / centre de coût et une passerelle quand les tags ne sont pas supportés ; FOCUS 1.5 ajoute l'identité de l'appelant (<code>PrincipalId</code>, <code>CredentialId</code>) et, dans <code>SkuPriceDetails</code>, la direction des tokens et l'action de cache. A et D : proxys sans lien avec la consommation de tokens. C : laisser le coût non alloué empêche le showback et la responsabilisation.</details>

## Auto-test
1. Quelle colonne FOCUS utiliser pour un showback qui étale l'achat d'une réservation ?
<details><summary>Réponse</summary><code>EffectiveCost</code> (coût amorti). <code>BilledCost</code> montrerait tout l'achat le mois du paiement.</details>

2. Que vaut `EffectiveCost` sur une ligne `ChargeCategory = Purchase` ?
<details><summary>Réponse</summary>0 si l'achat est destiné à couvrir d'autres charges (engagement) : le montant est reconnu sur les lignes d'usage couvertes et sur la part inutilisée. Pour un achat qui ne couvre rien (ex. support), <code>EffectiveCost = BilledCost</code>.</details>

3. Comment calculer la remise due aux engagements seuls ?
<details><summary>Réponse</summary><code>ContractedCost − EffectiveCost</code> (la remise négociée est <code>ListCost − ContractedCost</code>).</details>

4. Vous déployez une politique `modify` qui ajoute `CostCenter`. Les 2 000 ressources existantes ne changent pas. Pourquoi ?
<details><summary>Réponse</summary><code>modify</code> agit sur les créations et mises à jour ; l'existant nécessite une tâche de remédiation avec identité managée.</details>

5. Un cluster Databricks partagé sert 4 équipes. Quelle méthode de répartition est la plus juste ?
<details><summary>Réponse</summary>Proxy metric : au prorata d'une mesure d'usage (DBU ou temps de calcul par équipe, via tags de cluster/job et <code>system.billing.usage</code>), plutôt qu'un partage égal.</details>

## Sources
- FOCUS, spécification et versions : https://focus.finops.org/focus-specification/ · v1.5 : https://focus.finops.org/docs/specification/v1-5/
- Annonce FOCUS 1.5 : https://www.finops.org/insights/introducing-focus-1-5/
- Colonnes FOCUS 1.5 (`effective-cost`, `charge-class`, `commitment-discount-status`, `service-category`, `tags`, `allocated-method-id`) : https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/effective-cost/ (même chemin pour les autres colonnes)
- Colonnes personnalisées `x_` : https://focus.finops.org/docs/specification/v1-4/attributes/custom-column-handling/
- FOCUS Use Cases : https://focus.finops.org/use-cases/ · Sandbox : https://www.finops.org/insights/focus-sandbox/
- Données d'exemple : https://github.com/FinOps-Open-Cost-and-Usage-Spec/FOCUS-Sample-Data · Converters : https://github.com/finopsfoundation/focus_converters
- Framework Allocation : https://www.finops.org/framework/capabilities/allocation/
- Framework Data Ingestion, Reporting & Analytics, Anomaly Management : https://www.finops.org/framework/capabilities/data-ingestion/ · https://www.finops.org/framework/capabilities/reporting-analytics/ · https://www.finops.org/framework/capabilities/anomaly-management/
- Paper *Calculating Container Costs* : https://www.finops.org/wg/calculating-container-costs/
- OpenCost spec : https://opencost.io/docs/specification
- Azure exports : https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-improved-exports · schémas (FOCUS 1.2-preview) : https://learn.microsoft.com/en-us/azure/cost-management-billing/dataset-schema/schema-index
- Azure anomalies : https://learn.microsoft.com/en-us/azure/cost-management-billing/understand/analyze-unexpected-charges
- Azure inter-AZ gratuit : https://techcommunity.microsoft.com/blog/AzureNetworkingBlog/a-guide-to-azure-data-transfer-pricing/4374538 · https://www.infoq.com/news/2024/06/azure-az-transfer-fees/
- AWS Data Exports : https://docs.aws.amazon.com/cur/latest/userguide/dataexports-create.html · https://docs.aws.amazon.com/cur/latest/userguide/dataexports-create-standard.html · split cost allocation : https://docs.aws.amazon.com/cur/latest/userguide/split-cost-allocation-data.html
- GCP export BigQuery : https://docs.cloud.google.com/billing/docs/how-to/export-data-bigquery
- FinOps Foundation, AI FinOps Overview (allocation par clé d'API, passerelle) : https://www.finops.org/wg/finops-for-ai-overview/
- EKS / GKE, frais de control plane : https://aws.amazon.com/eks/pricing/ · https://cloud.google.com/kubernetes-engine/pricing
- Fiche FOCP associée : [03-understand-usage-cost.md](../../03-finops-practitioner/topics/03-understand-usage-cost.md)
- Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé en français.
