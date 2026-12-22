# Comprendre les coûts et les allouer
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-01)

## Le principe
- **En une phrase :** piloter le coût cloud demande une donnée fiable et normalisée, attribuée à un propriétaire, puis surveillée ; sans propriétaire, aucune action.
- **L'image à retenir :** une addition de restaurant partagée entre collègues. On récupère le ticket détaillé (export), on le recopie dans un format commun (FOCUS), chacun paie ses plats (tags), l'eau et le pain se partagent selon une règle (coûts partagés), et on repère l'addition anormale (anomalie).
- **La question à se poser à l'examen :** « Quelle colonne de coût répond à cette question, à qui ce coût revient-il, et reste-t-il visible s'il n'a pas de propriétaire ? »

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Rapprocher la facture, trésorerie | **`BilledCost`**, sommé par `InvoiceId` (le montant payable) |
| Showback, coût unitaire, prévision, anomalies | **`EffectiveCost`** (amorti : les engagements sont étalés) |
| Plusieurs clouds et SaaS à comparer | **Exports FOCUS** dans un dépôt central (même schéma partout) |
| Premier compte cloud, petite équipe | Outils natifs, budgets, structure de comptes et tags **dès le départ** |
| Coût du mois multiplié après quelques jours de pipeline | Export quotidien **ajouté** au lieu de **remplacé** |
| Transfert de données en hausse, données dans une autre région | **Rapprocher compute et donnée** (le Go transféré est payé) |
| NAT coûteux, trafic surtout vers le stockage | **Gateway ou service endpoint** (pas de frais au Go) |
| Tags obligatoires : bloquer, corriger ou mesurer | `deny` bloque ; `modify` corrige, avec **remédiation** pour l'existant ; `audit` mesure |
| Support, taxes, achats sans tag | **Règle de coût partagé**, souvent proportionnelle (jamais exclure) |
| Plateforme, réseau ou cluster partagés | **Proxy metric** (Go, DBU, CPU) ou split du fournisseur |
| API de modèles IA impossibles à taguer | **Une clé d'API par équipe** et une passerelle (instrumenter) |
| Cluster Kubernetes : une équipe burst, une autre sur-réserve | **max(request, usage)** et idle montré à part |
| Pic de dépense alors que le budget n'est pas atteint | **Détection d'anomalie par segment** (le budget ne voit que l'enveloppe) |
| Anomalie liée à un lancement prévu | **Ajuster l'attendu** et documenter (pas supprimer la ressource) |

## Fiches détaillées par sujet
- [Cloud journey](01-comprendre-couts-allocation/01-cloud-journey.md) — dépense variable et distribuée, principes, phases et persona Engineering, besoins data par stade d'adoption, KPIs Data Ingestion, lift & shift
- [Cost drivers](01-comprendre-couts-allocation/02-cost-drivers.md) — compute et licences, stockage, egress et inter-AZ chiffrés par fournisseur, services managés, SQL pour trouver les drivers
- [Données de facturation](01-comprendre-couts-allocation/03-donnees-facturation.md) — exports natifs AWS / Azure / GCP, billed vs amorti, pipeline idempotent, contrôles qualité
- [FOCUS](01-comprendre-couts-allocation/04-focus.md) — 4 colonnes de coût, familles de colonnes, ChargeCategory / ChargeClass, colonnes d'engagement, Tags et `x_`, nouveautés 1.5
- [Allocation](01-comprendre-couts-allocation/05-allocation.md) — hiérarchie, tags obligatoires, Azure Policy et activation des tags, non taggable, coûts partagés, KPIs
- [Kubernetes](01-comprendre-couts-allocation/06-kubernetes.md) — requests / usage / max, idle et overhead, labels, OpenCost, AWS split cost allocation, exercice chiffré
- [Anomalies](01-comprendre-couts-allocation/07-anomalies.md) — budget vs anomalie, détection Azure et AWS, détection SQL par segment, routage, corriger ou ajuster

## Ce qu'il faut maîtriser

**Topics officiels du cours couverts** : *Cloud Journey for Organizations*, *Data* et *FOCUS*, plus l'allocation vue par l'ingénieur.
**Capabilities du Framework** : Data Ingestion, Allocation, Reporting & Analytics, Anomaly Management (domaine *Understand Usage & Cost*).
**Bases déjà acquises au FOCP** (définitions, Crawl/Walk/Run, KPIs, showback/chargeback, 4 colonnes de coût) : voir la [fiche FOCP Understand Usage & Cost](../../03-finops-practitioner/topics/03-understand-usage-cost.md). Ici on va **plus loin** : export, schéma, SQL, pipeline, Kubernetes.

### 1. Cloud Journey for Organizations : le cloud fait de l'ingénieur un acheteur
- Dans le cloud, la dépense n'est plus un achat central et planifié (capex) : **chaque ingénieur l'engage en provisionnant**, elle devient **variable et distribuée** (opex). D'où le FinOps.
- Les six principes s'appliquent ; pour l'ingénieur, le plus testé est *Everyone takes ownership for their technology usage* : le coût est une métrique de premier rang dès la conception. Tarifs et engagements restent **centralisés**.
- Cycle **Inform → Optimize → Operate**, en boucle : examiner la donnée, identifier les opportunités, mettre en œuvre (ex. arrêt planifié + règle pour les nouveaux environnements = Operate).
- Les besoins data grandissent avec l'adoption : **console et budgets** → **exports, tags obligatoires, coût amorti** → **pipeline FOCUS multi-sources** → **coût dans les outils des développeurs**. Règle Framework : dimensionner la donnée à la **valeur actuelle**.
- Un *lift & shift* transporte le surdimensionnement on-premises : **usage d'abord** (rightsizing, extinction), **tarif ensuite**.

Détail (stades, repères Crawl/Walk/Run, persona Engineering, KPIs Data Ingestion) : [Cloud journey](01-comprendre-couts-allocation/01-cloud-journey.md).

### 2. Les cost drivers (leviers de coût)
- Cinq leviers : **compute** (temps × taille), **stockage** (Go-mois × tier × redondance + transactions + récupération), **transfert de données**, **services managés** (tier, unités provisionnées), **licences et support / marketplace**.
- Pièges : VM *Stopped* depuis l'OS = **toujours facturée** (il faut *deallocate*) ; tier froid lu souvent = plus cher que Hot ; snapshots et versions qui s'accumulent ; licence payée deux fois (→ Hybrid Benefit / BYOL).
- Réseau : **entrée gratuite** ; **sortie Internet** et **inter-région** payantes partout ; **inter-zone** payant sur AWS et GCP, gratuit sur Azure ; NAT Gateway et Private Endpoint facturent **l'heure + le Go traité**.
- Réduire l'egress, dans l'ordre : **rapprocher compute et donnée** → réduire le volume → choisir le chemin (endpoint, peering) → cacher (CDN) → garder le trafic dans la zone → ne répliquer entre régions que si le RPO l'exige.

Détail (tableaux par fournisseur, prix, exemples chiffrés) : [Cost drivers](01-comprendre-couts-allocation/02-cost-drivers.md).

### 3. Comment fonctionne la facturation cloud
- **Granularité** : une ligne = (compte, ressource, meter / SKU, période) ; la donnée récente est **estimée** et se stabilise (Azure : charges tardives jusqu'à **72 h** après clôture ; AWS : mois précédent révisable pendant deux semaines).
- **Billed vs amortized** : *billed* (`BilledCost`) = facture et trésorerie ; *amortized* (`EffectiveCost`) = showback, unit economics, prévision.
- **Overwrite vs append** : un export quotidien réécrit le **mois à date** ; le pipeline **remplace la partition du mois**, sinon doublons.
- **Exports natifs** : AWS **Data Exports** (CUR 2.0, FOCUS 1.0 et 1.2), Azure **Cost Management exports** (actual, amortized, FOCUS 1.2-preview), GCP **export BigQuery** (standard, detailed, FOCUS en preview). AWS rafraîchit **au moins une fois par jour** ; GCP ne récupère presque pas d'historique → **activer tôt**.

Choisir l'export selon le besoin :

| Besoin | Export conseillé |
|---|---|
| Rapprocher la facture | Actual / CUR 2.0, ou `BilledCost` en FOCUS |
| Showback avec engagements | Amortized ou FOCUS `EffectiveCost` |
| Vue multi-cloud homogène | FOCUS de chaque fournisseur |
| Coût par ressource ou par pod | CUR 2.0 *resource IDs* + *split cost allocation* ; GCP *detailed* ; Azure FOCUS |

Détail (formats, limites, rattrapage, manifest, livraison) : [Données de facturation](01-comprendre-couts-allocation/03-donnees-facturation.md).

### 4. FOCUS en profondeur
- **Spécification** ouverte (pas un outil) ; v**1.5** ratifiée le **3 décembre 2026**, 5 datasets dont **Cost and Usage** ; nouveautés : appelant (`PrincipalId`, `CredentialId`), `AllocatedServiceName`, modèles IA dans `SkuPriceDetails`, dataset SKU Price (preview).
- Fournisseurs aujourd'hui : AWS 1.0 et 1.2, Azure 1.2-preview, GCP en preview. **Un jeu 1.0 contient `ProviderName`**, renommé `ServiceProviderName` en 1.3.
- Familles de colonnes à reconnaître : compte, fournisseur (vendeur / hébergeur / facturier), période (charge vs facture), nature de la charge, coûts, prix, quantités, engagements, ressource, service (19 catégories), SKU, tags et `Allocated*`, facture, `x_` : tableau complet dans [FOCUS](01-comprendre-couts-allocation/04-focus.md).

#### Règles FOCUS à savoir appliquer
- `EffectiveCost = BilledCost` pour **Tax**, **Credit**, l'usage **non couvert** et un **Purchase qui ne couvre rien** (support).
- `EffectiveCost = 0` sur un **Purchase destiné à couvrir** (achat d'engagement) ; l'usage couvert porte `BilledCost = 0` et `EffectiveCost` = sa part de l'achat.
- Sur la période de l'engagement : **Σ EffectiveCost (achat + couvert) = Σ BilledCost** ; pas forcément sur un seul mois.
- `CommitmentDiscountStatus = Unused` = gaspillage d'engagement ; `ChargeClass = Correction` = correction d'une période **close**.
- **Tags** : JSON de tags *finalisés* (héritage résolu, la ressource gagne) ; colonnes propres au fournisseur préfixées **`x_`** (obligatoire depuis la 1.0).
- Économies : `ListCost − ContractedCost` = négociation ; `ContractedCost − EffectiveCost` = engagements ; `ListCost − EffectiveCost` = total. Le ratio (List − Effective) / List est le **taux d'économie total**, pas l'ESR : l'ESR officiel se calcule sur `ContractedCost` (use case FOCUS) ou contre l'équivalent on-demand (Framework), voir [Métriques de tarif](03-optimisation-tarif/03-metriques.md).

Outils autour de la spec : exports natifs d'abord, sinon **FOCUS converters** ; **validator** pour la conformité ; **Use Cases library** et **Sandbox** pour les requêtes. Normaliser : une devise de reporting, comparer par `ServiceCategory`, unités identiques, hiérarchie et clés de tags mappées.

### 5. Pipeline de données de coût (vue data engineer)
**Ingest → Normalize (FOCUS) → Enrich (tags, CMDB) → Store (partitionné par mois, remplacé) → Serve (vues amorties, périmètre et fraîcheur affichés)**. Contrôles : Σ `BilledCost` = facture, lignes par jour stables, % non tagué, J-1 présent, *ETL Processing Time* < intervalle de mise à jour. Détail et SQL : [Données de facturation](01-comprendre-couts-allocation/03-donnees-facturation.md).

### 6. Stratégie de tags (vue ingénieur)
- **Hiérarchie d'abord** (compte, subscription, projet par produit × environnement) : elle alloue même le non taggable.
- **Jeu minimal obligatoire** : `CostCenter`, `Owner`, `Env`, `App` ; valeurs contrôlées ; mêmes clés que les **labels Kubernetes**.
- **Imposer au provisioning** : tags par défaut en IaC, policy as code en CI, Azure Policy, AWS Tag Policies + SCP.
- **Activer côté facturation** : AWS, activer les *cost allocation tags* (backfill du statut sur **12 mois**, sans tag ajouté au passé) ; Azure, *tag inheritance* de Cost Management.
- **KPI** : coût effectif conforme ÷ coût effectif total ; repère *tagging compliance* **> 90 %**. Tagué ≠ alloué : un cluster tagué `platform` reste partagé.

**Non taggable** : hiérarchie (compte dédié), amortissement (achat d'engagement), règle de coût partagé (support, taxes), proxy ou `Allocated*` (réseau, cluster), compte acheteur (marketplace), **instrumentation** (API IA), et l'inconnu reste **visible** comme non alloué. Tableau complet, Azure Policy (`deny` / `modify` / `audit`, remédiation) et exemple JSON : [Allocation](01-comprendre-couts-allocation/05-allocation.md).

### 7. Méthodes d'allocation par type de ressource
Directe (tag, compte) pour le dédié ; hiérarchie pour un environnement entier ; amortissement sur l'usage couvert pour les engagements (**Unused** au central ou au prorata) ; proxy (DBU, Go, logs) pour plateformes et réseau partagés ; proportionnel pour support, taxes et crédits globaux. Méthodes de partage : proportional, even split, fixed, proxy, informed ignore. KPI : **Allocation Accuracy Index** = coûts directement attribués ÷ coût total × 100 ; validation : partagé réparti ÷ partagé = 100 %.

### 8. Kubernetes et conteneurs
- La facture voit des **nœuds**, pas des pods : joindre facture amortie + métriques K8s + labels.
- Bases : **requests** (le réservé), **usage** (laisse l'idle non alloué), **max(request, usage)** (OpenCost, AWS split cost allocation : fait payer réservé **et** burst).
- **Idle** = coût des nœuds − coût alloué ; qui le paie est une **décision explicite** (central, prorata, montré à part). **Overhead** partagé : control plane, `kube-system`, DaemonSets, ingress, observabilité.
- Commencer simple : proportionnel par namespace au début, requests ou max ensuite. Détail et exercice : [Kubernetes](01-comprendre-couts-allocation/06-kubernetes.md).

### 9. Anomalies côté ingénieur
- Cycle Framework : **détecter → notifier le propriétaire → analyser / catégoriser → résoudre** (corriger l'environnement **ou** ajuster l'attendu) **→ documenter**.
- **Budget** = seuil fixe sur une enveloppe, n'arrête rien ; **anomalie** = écart à l'attendu, visible même sous le budget.
- Détecter **par segment** (service × compte × tag) en `EffectiveCost`, hors `Correction` et achats ; router via les tags : pas de tag, pas de propriétaire, pas d'action.
- Les lancements prévus sont annoncés en amont. Services natifs Azure et AWS, SQL de détection : [Anomalies](01-comprendre-couts-allocation/07-anomalies.md).

## Mind map
```mermaid
mindmap
  root((Coûts et allocation))
    Cloud journey
      Dépense variable et distribuée
      Principes et phases
      Premiers workloads
      Croissance multi comptes
      Échelle multi cloud
    Cost drivers
      Compute et licences
      Stockage et transactions
      Egress et inter zones
      Services managés
    Données de facturation
      Exports natifs
      Billed ou amorti
      Remplacer le mois
      Pipeline ingest normalize enrich
    FOCUS
      Quatre colonnes de coût
      ChargeCategory et ChargeClass
      Engagements Used Unused
      Tags et colonnes x
      Version 1.5
    Allocation
      Hiérarchie de comptes
      Tags obligatoires
      Imposer au provisioning
      Non taggable
      Coûts partagés
    Kubernetes
      Requests usage ou max
      Idle et overhead
      Namespace et labels
      OpenCost
    Anomalies
      Budget ou anomalie
      Par segment
      Router via tags
      Corriger ou ajuster
```

## Cheat codes
- **« Billed raconte la facture, Effective raconte l'usage »** : `BilledCost` dit ce qu'on paie ce mois-là ; `EffectiveCost` ce que l'usage a vraiment coûté, engagements étalés.
- **« L ≥ C ≥ E : la remise descend l'escalier »** : List (public) → Contracted (négocié) → Effective (après engagements) ; chaque marche est une remise, la part Unused raccourcit la dernière.
- **« Un Petit Taxi Coûte Assez »** : `ChargeCategory` dans l'ordre de la spec, Usage, Purchase, Tax, Credit, Adjustment.
- **« L'achat qui couvre s'efface »** : seul l'achat d'engagement a `EffectiveCost = 0` ; un forfait de support garde `EffectiveCost = BilledCost`.
- **« Entrer gratuit, sortir payant, traverser coûte »** : ingress gratuit ; egress Internet, inter-région et inter-zone (AWS, GCP) payants.
- **« Hiérarchie = squelette, tags = détail, proxy = partagé »** : l'ordre de robustesse de l'allocation.
- **« Deny le parent, Modify l'enfant, Remédier l'existant »** : exiger le tag sur le resource group, le faire hériter aux ressources, lancer une remédiation pour le passé.
- **« Budget = enveloppe, anomalie = surprise »** : le budget surveille un cumul, la détection un écart à l'attendu, même sous le budget.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 72 h | Charges tardives Azure après la clôture du mois | 3 jours, d'où un second run les 5 premiers jours |
| ≥ 1 / jour | Rafraîchissement AWS Data Exports (première livraison sous 24 h) | « Jusqu'à 3 / jour » = CUR legacy |
| 2 semaines | Révision possible du mois précédent par AWS | Le pipeline remplace aussi ce mois |
| 13 mois / 7 ans | Rattrapage d'export Azure : portail / API | — |
| 3 décembre 2026 | Ratification de FOCUS 1.5 | 5 datasets, Cost and Usage = 69 colonnes |
| 19 | Valeurs de `ServiceCategory` | Comparer par catégorie, pas par nom de service |
| 6 | Propriétés IA de `SkuPriceDetails` (4 pour le modèle, 2 pour les tokens) | `TokenDirection`, `TokenCacheAction` |
| > 90 % | Repère de *tagging compliance* (Reporting & Analytics) | En coût effectif |
| 12 mois | Backfill du statut des cost allocation tags AWS | Statut seulement, pas de tag ajouté au passé |
| 100 % | Partagé réparti ÷ partagé (validation de l'allocation) | — |
| 0,01 $/Go | Inter-AZ AWS **dans chaque sens** (GCP 0,01 $/GiB ; Azure 0) | Aller simple = 0,02 $/Go |
| 100 Go / mois | Sortie Internet gratuite AWS et Azure | — |
| 0,10 $/h | Control plane EKS et GKE par cluster (EKS support étendu 0,60 $/h) | Overhead partagé du cluster |
| 30 / 90 / 180 j | Durée minimale Azure Blob Cool / Cold / Archive | Suppression anticipée facturée |
| 60 j, 36 h, 5 | Détection Azure : historique, délai après la journée UTC, règles par subscription | Alertes au scope subscription seulement |
| 2 lignes | Lignes CUR ajoutées par pod et par heure (3 avec accélérateur) | CPU + mémoire |
| < 2 % / > 7 % | Anomaly Detection Rate vert / rouge | Jaune entre les deux |

## Pièges d'examen
- Comparer des équipes ou calculer un coût unitaire → **`EffectiveCost`** ; rapprocher la facture → **`BilledCost`**.
- « Toute ligne `Purchase` a un EffectiveCost nul » → **faux** : seulement les achats qui couvrent d'autres charges (engagements).
- « Σ EffectiveCost = Σ BilledCost sur chaque mois » → **pas forcément** : vrai sur l'ensemble achat + usage couvert de la période d'engagement, pas pour un achat upfront vu sur un seul mois.
- « ESR = (ListCost − EffectiveCost) / ListCost » → **non** : c'est le **taux d'économie total** ; l'ESR officiel prend `ContractedCost` comme base (FOCUS) ou l'équivalent on-demand (Framework).
- Coût du mois doublé après quelques jours → export quotidien **ajouté** au lieu de **remplacé**.
- « Le cloud rend la dépense plus prévisible » → **faux** : variable et distribuée ; « le coût, c'est la finance » → contraire à *Everyone takes ownership*.
- « Le trafic entre zones est gratuit partout » → **faux** : facturé sur AWS et GCP ; gratuit sur Azure.
- « Passer par un NAT Gateway pour atteindre le stockage du même cloud est neutre » → **faux** : Go traité facturé ; utiliser un gateway/service endpoint.
- « Allouer K8s à l'usage réel répartit 100 % du coût » → **faux** : l'idle reste à traiter.
- « Un tag ajouté aujourd'hui recolore tout l'historique » → **non** en général (sauf backfill/héritage proposé par le fournisseur).
- « Tagué = alloué » → **non** : un cluster tagué `platform` reste un coût **partagé** à répartir entre équipes.
- `audit` mesure, `deny` bloque, `modify` corrige : « sans bloquer les déploiements » → `modify` ou `audit`.
- Une VM « Stopped » sans *deallocated* reste facturée ; les disques restent facturés même désalloués.
- Une anomalie peut être légitime : « ajuster l'attendu et documenter », pas « supprimer la ressource ». Un Azure budget **n'arrête rien**.
- FOCUS = **spécification**, pas un outil ; le *converter* et le *validator* sont des outils autour.
- `ServiceProviderName` = vendeur, `HostProviderName` = hébergeur, `InvoiceIssuerName` = facturier (marketplace : vendeur ≠ facturier). Un jeu **1.0** dit encore `ProviderName`.
- Une colonne propre au fournisseur sans préfixe **`x_`** n'est pas conforme.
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
       ROUND(100.0 * (SUM(ListCost) - SUM(EffectiveCost)) / SUM(ListCost), 1) AS total_savings_rate_pct,
       ROUND(100.0 * (SUM(ContractedCost) - SUM(EffectiveCost)) / SUM(ContractedCost), 1) AS esr_focus_pct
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
| Q8 | list 9 800 · contracted 9 330 · effective 8 980 · négociation 470 · engagement 350 · **taux d'économie total 8,4 %** · **ESR FOCUS 3,8 %** | Économie d'engagement = (1 350 − 900) − 100 unused. Le taux total compte toutes les remises ; l'ESR officiel ne garde que l'engagement ([Métriques](03-optimisation-tarif/03-metriques.md)) |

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

**Q14. [Cloud Journey for Organizations]** After moving from its own data centers to a public cloud, a company finds technology spend harder to predict. Which change best explains this?
- A) Cloud providers bill only once a year
- B) Spending decisions moved from centrally approved hardware purchases to engineers provisioning resources on demand
- C) Cloud resources cannot be tagged
- D) Cloud prices are fixed by contract, so usage no longer matters

<details><summary>Réponse</summary><b>B.</b> La dépense devient variable et distribuée : chaque ingénieur l'engage en provisionnant, d'où le besoin de FinOps. A : facturation au moins mensuelle, données quotidiennes. C : le cloud se tague très bien. D : c'est l'inverse, la facture suit l'usage.</details>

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

## Points non confirmés
- Le contenu du cours FCE (learn.finops.org) n'est pas accessible sans compte : les stades de la *Cloud journey* et les tableaux de décision sont une **synthèse** construite à partir du Framework, de la spec FOCUS et des docs fournisseurs.
- La version de FOCUS couverte par le cours FCE n'est pas publiée ; l'examen vise la **logique** des colonnes, stable depuis la 1.0.

## Sources
- Framework, définition, principes, phases, persona Engineering : https://www.finops.org/introduction/what-is-finops/ · https://www.finops.org/framework/principles/ · https://www.finops.org/framework/phases/ · https://www.finops.org/framework/persona/engineering/
- Use case FOCUS *Determine Effective Savings Rate by Service* (ESR sur ContractedCost) : https://focus.finops.org/docs/use-cases/v1-4/determine-effective-savings-rate-by-service/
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
- AWS Data Exports : https://docs.aws.amazon.com/cur/latest/userguide/dataexports-create.html · https://docs.aws.amazon.com/cur/latest/userguide/dataexports-create-standard.html · livraison et rafraîchissement : https://docs.aws.amazon.com/cur/latest/userguide/dataexports-export-delivery.html · split cost allocation : https://docs.aws.amazon.com/cur/latest/userguide/split-cost-allocation-data.html
- GCP export BigQuery : https://docs.cloud.google.com/billing/docs/how-to/export-data-bigquery
- FinOps Foundation, AI FinOps Overview (allocation par clé d'API, passerelle) : https://www.finops.org/wg/finops-for-ai-overview/
- EKS / GKE, frais de control plane : https://aws.amazon.com/eks/pricing/ · https://cloud.google.com/kubernetes-engine/pricing
- Fiche FOCP associée : [03-understand-usage-cost.md](../../03-finops-practitioner/topics/03-understand-usage-cost.md)
- Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé en français.
