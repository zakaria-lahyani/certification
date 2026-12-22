# Les leviers de tarif — FinOps Certified Engineer
> Fiche détaillée du sujet « Leviers » de la mind map de [03 — Optimiser le tarif](../03-optimisation-tarif.md). Domaine officiel : **Optimizations** (thème du cours, côté tarif) ; capability **Rate Optimization** du domaine *Optimize Usage & Cost*.

## L'essentiel en 5 lignes
- **Principe** : on baisse le **taux** payé, pas la quantité ; un engagement est un **coupon** de facturation, pas une ressource.
- Deux familles : **resource-based** (RI, reservations, CUD resource-based) et **spend-based** (Savings Plans, flex CUD). Plus c'est restrictif et long, plus c'est remisé.
- Remises max : Standard RI, EC2 Instance SP **72 %** ; Convertible RI, Compute SP **66 %** ; Azure compute **65 %** ; Database SP **35 %**.
- **Spot** = capacité excédentaire reprise à tout moment : AWS jusqu'à **90 %**, préavis **2 min** ; Azure **30 s** ; Google jusqu'à **91 %**.
- Hors engagement : **remises négociées** (AWS Private Pricing, MACC), **licences** (Hybrid Benefit : 8 cœurs minimum par VM), **pre-purchase** DBCU, Dev/Test, crédits.

## Vue d'ensemble : la boîte à outils du tarif
Définition du Framework : *« Driving rate efficiency through a combination of strategic vendor use, negotiated discounts, commitment discounts »* et d'autres mécanismes de prix. On agit sur le **taux** (Coût = quantité × taux).

Le Framework range les activités de Rate Optimization en quatre blocs :

| Bloc d'activités (Framework) | Contenu | Qui pilote |
|---|---|---|
| *Create a commitment discount strategy* | Aligner avec l'ingénierie sur les besoins de ressources et de flexibilité ; fixer des **remises cibles par catégorie technologique** | FinOps + Engineering |
| *Support negotiated discounts* | Procurement négocie ; FinOps fournit l'historique et la projection de consommation | Procurement |
| *Manage Commitment Discounts* | Choisir les mécanismes, calculer bénéfices et **vacancy** (capacité payée non utilisée), suivre la couverture | FinOps central |
| *Use other mechanisms to optimize rate* | **Spot**, offres marketplace, promotions, autres catégories technologiques ou localisations, architecture économe | Engineering |

| Levier | Nature | Exemple AWS | Exemple Azure | Exemple Google Cloud |
|---|---|---|---|---|
| Engagement par ressource | *Resource-based* | Standard / Convertible RI | Reservations (VM, SQL, Cosmos DB…) | Resource-based CUD |
| Engagement en dépense | *Spend-based* | Compute / EC2 Instance / SageMaker AI / Database SP | Savings plan for compute / for databases | Compute flexible CUD, Flexible Savings Plans, CUD par service |
| Interruptible | Prix dynamique | Spot Instances | Spot VMs | Spot VMs (ex-preemptible) |
| Remise négociée | Contrat global | AWS Private Pricing (ex-EDP) | MACC, prix négociés (ACD) | Accord de dépense négocié (conditions propres au contrat) |
| Licences | Réutiliser l'existant | BYOL | Azure Hybrid Benefit | BYOL, CUD de licences (SLES, RHEL) |
| Offres programme | Tarif spécifique | Crédits, programmes de migration | Dev/Test, pre-purchase (DBCU Databricks…) | Crédits, programmes |

Bases (définitions, personas, maturité) : fiche FOCP [Rate Optimization](../../../03-finops-practitioner/topics/05-optimize-usage-cost/03-rate-optimization.md) ; licences et SaaS : [Licensing & SaaS](../../../03-finops-practitioner/topics/05-optimize-usage-cost/04-licensing-saas.md).

**Idée clé** : un engagement n'est **pas une ressource**. AWS le dit pour les RI : *« Reserved Instances are not physical instances, but rather a billing discount »*. C'est un **coupon** appliqué à de l'usage qui tourne déjà : l'usage non couvert paie le tarif à la demande, le coupon non consommé est payé quand même. Les savings plans Azure sont *« billing offers; they don't affect the runtime state of your resources »*.

## Engagements par ressource : RI, reservations, CUD
### Principe
On s'engage sur une **quantité** d'une ressource précise (famille, région, parfois OS, tenancy, zone) pendant 1 ou 3 ans. C'est la remise la plus forte, mais la moins flexible : si l'usage change de famille, de région ou de service, le coupon reste vide.

### AWS Reserved Instances

| | Standard RI | Convertible RI |
|---|---|---|
| Remise max | **72 %** (moyenne ~40 % en 1 an, ~60 % en 3 ans) | **66 %** (moyenne ~31 % en 1 an, ~54 % en 3 ans) |
| Paiement | All / Partial / No Upfront | All / Partial / No Upfront |
| Changement | *Modify* : zone, taille (Linux), type réseau ; pas de famille, OS, tenancy | **Exchange** vers une Convertible de valeur **≥** (famille, OS, tenancy, paiement) |
| Revente | **RI Marketplace** | Non |

- **Régionale** : s'applique dans toute la région, avec *instance size flexibility* (voir [Application](02-application.md)) ; **ne réserve pas de capacité**.
- **Zonale** : liée à une AZ, réserve de la **capacité** pour le compte propriétaire uniquement ; pas de flexibilité de taille.
- Les frais *Dedicated* de 2 $/h par région ne sont pas remisés par les Savings Plans.

### Azure Reservations
Même mécanique générique (1 ou 3 ans, produit, région, taille). Référence du détail Azure (scopes, paiement, échanges) : [Engagements Azure](../06-azure-databricks-finops/02-engagements-azure.md). Compléments :
- Services sans reservation : ex. Azure SQL serverless, Cosmos DB serverless. Paiement mensuel sans frais, **même coût total** (pas de mensuel pour SUSE, Red Hat, pre-purchase).
- VM : option **Optimize for** = *instance size flexibility* (défaut en scope shared) ou **capacity priority** (scope single seulement), qui priorise la capacité du datacenter pour ces VMs.
- Achat : rôle intégré **Owner** ou **Reservation Purchaser** (un rôle personnalisé équivalent ne suffit pas) ; la politique EA/MCA **Reserved Instances** peut réserver l'achat aux admins.

### Google Cloud resource-based CUD
- Porte sur des **vCPU, de la mémoire, des GPU, du Local SSD, des sole-tenant nodes, des licences d'OS** (et la capacité Exapool), pas sur une taille de machine.
- Remise jusqu'à **55 %** (matériel, la plupart des séries), **70 %** (memory-optimized) ; licences jusqu'à **79 %** (SLES), 63 % (SLES for SAP), 20 % (RHEL).
- 1 ou 3 ans, liée à une **région** et un **projet** (partage selon la configuration du billing account) ; démarre le lendemain à 0 h (heure du Pacifique) ; facturée **mensuellement pour tout le terme**, utilisée ou non ; **non annulable**.

### Calcul : coût d'une reservation
VM à 0,200 $/h en pay-as-you-go ; reservation 3 ans à 0,088 $/h effectif.
- Remise = 1 − 0,088 ÷ 0,200 = **56 %**.
- Coût total = 0,088 × 8 760 × 3 = **2 312,64 $** par VM (upfront ou 64,24 $/mois sur 36 mois, même total).
- Économie si utilisée 100 % du temps : (0,200 − 0,088) × 8 760 = **981 $/an** par VM.

## Engagements en dépense : savings plans et flex CUD
### Principe
On s'engage sur une **dépense horaire** (en $/h **au tarif remisé**), pas sur une ressource. Le plan s'applique à tout usage éligible, quelle que soit la famille, la région ou le service, dans les limites du type de plan. Remise un peu moindre, flexibilité bien plus grande.

### AWS Savings Plans

| Type | Remise max | Couvre | Terme / paiement |
|---|---|---|---|
| **Compute SP** | **66 %** | EC2 toutes familles, tailles, régions, OS, tenancy ; **Fargate**, **Lambda** | 1 ou 3 ans ; All / Partial / No Upfront |
| **EC2 Instance SP** | **72 %** | Une **famille** dans **une région** (toutes tailles, OS, tenancy) | 1 ou 3 ans |
| **SageMaker AI SP** | **64 %** | Instances SageMaker AI, toutes familles, régions, composants | 1 ou 3 ans |
| **Database SP** (déc. 2025) | **35 %** | Aurora, RDS, DynamoDB, ElastiCache, DocumentDB, Neptune, Keyspaces, Timestream, DMS, OpenSearch Service ; dernières générations, aussi le serverless | **1 an, No Upfront** seulement (FAQ AWS, déc. 2026) |

- Les termes d'un SP **ne peuvent pas être modifiés** après l'achat ; on ajoute d'autres plans quand l'usage change.
- Les SP Compute et EC2 Instance couvrent les instances EC2 sous EMR, EKS et ECS ; les frais EKS eux-mêmes ne sont pas couverts.

### Azure savings plans
- **For compute** (jusqu'à **65 %**, infrastructure seulement : ni logiciel, ni réseau, ni stockage) et **for databases** (jusqu'à **35 %**, infrastructure **et** IP logicielle SQL).
- 1 ou 3 ans, contrats EA, MCA, MPA ; **ni annulation ni remboursement** ; on peut y entrer par **trade-in** de reservations (voir [Règles](05-regles.md)).
- Liste des services couverts, paiement et application horaire : [Engagements Azure](../06-azure-databricks-finops/02-engagements-azure.md).

### Google Cloud spend-based

| Offre | Remise | Couvre |
|---|---|---|
| **Compute flexible CUD** | **28 %** (1 an) / **46 %** (3 ans) sur Compute Engine généraliste ; Cloud Run à requêtes et Cloud Run functions : 17 % | Compute Engine, GKE, Cloud Run, tout projet et toute région du billing account ; ni réseau, ni GPU |
| **Flexible Savings Plans** (FSP) | **10 %** (1 an) / **20 %** (3 ans) sur les SKU éligibles | Modèles génératifs (Gemini, modèles open source, modèles tiers participants) ; engagement sur une **fenêtre mensuelle** |
| CUD par service | Selon le produit | Cloud SQL, AlloyDB, BigQuery, Spanner, Bigtable, Dataflow, Memorystore… |

### Calcul : un savings plan s'exprime en dollars remisés
Engagement de **7 $/h** sur un plan où l'usage éligible est remisé de **30 %** : 7 ÷ (1 − 0,30) = **10 $/h d'usage on-demand** couvert. Pour couvrir 60 $/h ODE (*on-demand equivalent*) à 30 %, il faut saisir 60 × 0,7 = **42 $/h**. Confondre les deux = sur-engagement de 43 %.

## Spot : la capacité interruptible
### Ce que c'est
Capacité excédentaire du fournisseur, vendue avec une forte remise, **reprise à tout moment**. Pas d'engagement, pas de SLA.

| | AWS Spot Instances | Azure Spot VMs | Google Spot VMs |
|---|---|---|---|
| Remise | Jusqu'à **90 %** du prix on-demand | Variable selon région et SKU | Jusqu'à **91 %** ; prix modifiable une fois par jour |
| Préavis | **2 minutes** (événement EventBridge, métadonnée `spot/instance-action`) ; vérifier toutes les 5 s | Jusqu'à **30 s** via **Scheduled Events**, *best effort* | Préavis configurable **0 s (défaut) ou 120 s** (120 s recommandé), puis arrêt *best effort* **≤ 30 s** |
| À l'éviction | *stop*, *terminate* ou *hibernate* | ***Deallocate*** (défaut, disques facturés, quota consommé) ou ***Delete*** | ***STOP*** (défaut) ou ***DELETE*** |
| Particularités | Rebalance recommendation | Prix max en USD ou **`-1`** (jamais évincé pour raison de prix, jamais au-dessus du prix standard) ; pas de B-series ; pas de conversion VM standard ↔ Spot | Pas de durée maximale sauf limite fixée ; successeur des preemptible VMs |

### Conditions d'architecture
- Charge **interruptible, idempotente, sans état** ou avec **checkpointing** : ETL rejouable, workers Spark, CI, rendu, entraînement ML avec checkpoints.
- **Diversifier** familles, tailles et zones ; prévoir un **repli on-demand** ; ne jamais mettre en Spot une base de production, un **driver** Spark ou un service à état strict.
- Coût caché : le travail refait après éviction et le temps de reprise.

### Calcul : Spot avec repli
Batch de 1 000 vCPU·h à 0,05 $/h on-demand (coût de référence **50 $**). Spot à −70 % (0,015 $/h) ; 80 % du travail passe en Spot avec 10 % de travail refait, 20 % retombe en on-demand.
- Spot : 800 × 1,10 × 0,015 = 13,20 $ ; on-demand : 200 × 0,05 = 10,00 $ ; total **23,20 $**.
- Économie réelle = 1 − 23,20 ÷ 50 = **53,6 %**, loin des 70 % affichés.

## Remises négociées
- **Définition Framework** : remises obtenues par contrat, **négociées par Procurement**, à partir des données d'usage et de prévision fournies par FinOps et l'ingénierie (détail dans [Partnerships](06-partnerships.md)).
- **AWS Private Pricing** (appelé autrefois **EDP**, *Enterprise Discount Program*, souvent nommé **PPA**, *Private Pricing Agreement*) : remise sur plus de 200 services contre un engagement **à partir de 500 000 $ par an** ; la dépense en services éligibles, **Savings Plans**, **AWS Support** et achats **Marketplace** qualifiés compte dans l'engagement.
- **Azure MACC** (*Microsoft Azure Consumption Commitment*) : engagement contractuel de dépense sur une période ; les achats Marketplace *Azure benefit eligible* faits via le portail Azure comptent à **100 %** du montant hors taxes.
- **Azure ACD** (*Azure consumption discount*) : quand le tarif négocié est plus bas que le tarif du savings plan, Azure applique **le plus bas des deux**.
- **Shortfall** : si l'engagement n'est pas atteint, la différence est généralement due (clauses à lire dans chaque contrat).
- Les remises négociées **se cumulent en général** avec les engagements (le RI ou le SP s'applique sur le prix négocié) ; les recommandations Azure tiennent compte des prix négociés.

## Licences : Hybrid Benefit et BYOL
### Azure Hybrid Benefit (AHB)

| Licence | Condition | Effet |
|---|---|---|
| **Windows Server** | Licences cœur avec **Software Assurance** active ou abonnement éligible | VM facturée au tarif de base (sans la licence Windows) |
| **SQL Server** | Software Assurance ou abonnement éligible | Remise sur SQL Database / MI en vCore, SQL Server sur VM |
| **RHEL / SLES** | RHEL : compte inscrit à **Red Hat Cloud Access** ; SLES : abonnement SUSE (modèle BYOS) | Retire la licence Linux payante (`licenseType` `RHEL_BYOS` / `SLES_BYOS`) |

- **Minimum 8 licences cœur par VM** (Standard ou Datacenter) : une VM de 4 cœurs consomme 8 licences ; une VM de 12 cœurs en consomme 12. **1 licence processeur = 16 licences cœur.**
- Activation par le **flag `licenseType`** : *« doesn't cause the system to restart »*, seule une métadonnée change.
- Valable **seulement pendant** la Software Assurance ou l'abonnement : à l'échéance, renouveler, désactiver l'AHB ou décommissionner.
- **Se cumule** avec reservations et savings plans, qui ne couvrent que l'infrastructure.

```bash
# Nouvelle VM avec AHB
az vm create -g rg-data -n vm-etl01 --image Win2022Datacenter --license-type Windows_Server
# VM existante (sans redémarrage)
az vm update -g rg-data -n vm-etl01 --set licenseType=Windows_Server
# Inventaire des VMs déjà sous AHB
az vm list --query "[?licenseType=='Windows_Server']" -o table
```

### Calcul : licences nécessaires
Parc : 10 VMs de 4 cœurs et 2 VMs de 16 cœurs. Licences = 10 × 8 + 2 × 16 = **112 licences cœur** (soit 7 licences processeur). Le minimum de 8 par VM coûte cher sur les petites VMs : 40 cœurs réels en consomment 80.

### Côté AWS et Google
- AWS : BYOL selon les règles de licence de l'éditeur ; les RI Windows, RHEL, SUSE et dedicated n'ont **pas** de flexibilité de taille.
- Google : CUD de licences (SLES, RHEL) et BYOL sur sole-tenant nodes.

## Offres programme, pre-purchase et IA
- **Dev/Test pricing** : tarifs réduits pour les subscriptions de développement (offre MS-AZR-0148P en EA).
- **Azure Databricks pre-purchase** : achat de **DBCU** (*Databricks commit units*) pour 1 ou 3 ans, consommés **à tout moment du terme** (pas d'expiration horaire) ; couvre **uniquement les DBU** (pas les VMs, le stockage ni le réseau) ; décompte au ratio du prix catalogue (exemple Microsoft : 0,55 DBCU par DBU *All-purpose Premium*, 0,30 par DBU *Jobs Premium*) ; **ni annulation ni échange**.
- **Crédits** (migration, startups, partenaires) : réduisent la facture mais **expirent** ; à tracer à part (FOCUS `ChargeCategory = Credit`).
- **IA générative** (paper *FinOps for AI Overview*) : *pay-per-token* pour l'usage variable (risque : consommation sans plafond) ; **provisioned throughput** = *« Fixed block of throughput, billed whether used or not »*, risque de faible utilisation, modéliser l'utilisation de rentabilité avant d'acheter ; **batch** = remise contre délai (ex. Azure OpenAI Batch : **50 %** moins cher que le global standard, délai cible **24 h**) ; **spot + checkpointing** pour l'entraînement. Voir [IA et GenAI](../02-optimisation-usage/08-ia-genai.md).

### Calcul : dimensionner des DBCU
Prévision annuelle : 100 000 DBU *All-purpose Premium* et 200 000 DBU *Jobs Premium*. DBCU = 100 000 × 0,55 + 200 000 × 0,30 = **115 000 DBCU/an**. Photon augmente le nombre de DBU : l'intégrer à la prévision.

## Cas data engineer : Azure Databricks (approfondissement)
- Cluster **classique** = **VMs Azure** (reservations, savings plan compute, Spot pour les workers) **+ DBU** (seulement le pre-purchase DBCU).
- **Serverless** : le calcul tourne dans le **compte Azure Databricks**, pas dans votre subscription ; il est facturé en DBU, donc aucune reservation ni aucun savings plan VM ne s'y applique.
- Détails : [Leviers Azure Databricks](../06-azure-databricks-finops/07-leviers.md) et [Coûts Databricks (DE Professional)](../../../02-databricks-de-professional/topics/05-cost-performance/07-couts.md).

## Tableaux de comparaison / de décision

| Profil de workload | Levier | Pourquoi |
|---|---|---|
| Socle 24/7 stable, même famille et région depuis des mois | **Resource-based**, 3 ans si roadmap sûre | Remise maximale, faible risque |
| Socle stable mais architecture qui bouge (VM → conteneurs / serverless, autre région) | **Spend-based compute** | Suit l'usage entre familles, régions et services |
| Bases managées stables, moteur qui évolue | Database savings plan ou reservation DB | Selon la stabilité du moteur et du tier |
| Batch interruptible, idempotent | **Spot** + repli on-demand | Remise maximale, tolérance à l'éviction |
| Pics journaliers ou de fin de mois | **On-demand** + autoscaling | Couvrir un pic = payer du vide |
| Nouveau workload sans historique | On-demand, engager après stabilisation | Pas de baseline mesurable |
| Fin de vie < 12 mois | On-demand | Break-even non atteint |
| Licences Windows / SQL avec SA | **Hybrid Benefit** + engagement sur l'infra | Les engagements ne couvrent pas le logiciel |
| Grosse dépense multi-services sur plusieurs années | **Remise négociée** + engagements | Remise sur tout le catalogue |
| Inférence GenAI à débit élevé et stable | **Provisioned throughput** sur le plancher | Payé utilisé ou non |
| Inférence GenAI variable ou expérimentale | **Pay-per-token** | Les modèles changent vite |
| Traitements IA non urgents (classification de masse, embeddings, évaluations) | **Batch** (tarif remisé, résultat différé) | Remise contre délai |
| Training ou fine-tuning GPU planifié | **Réservation de capacité GPU** si la capacité est rare ; **Spot + checkpointing** si interruptible | La disponibilité GPU compte autant que le prix |

| Critère | Resource-based | Spend-based | Spot |
|---|---|---|---|
| Unité d'engagement | Quantité (instances, vCPU, heures) | $/h au tarif remisé | Aucune |
| Remise | La plus forte | Un peu moindre | La plus forte, variable |
| Flexibilité | Faible (famille, région) | Forte (familles, régions, services) | Totale, mais interruptible |
| Capacité garantie | Seulement RI zonale AWS ; *capacity priority* Azure ; reservations attachées Google | Non | Non |
| Risque principal | Vide si l'usage change | Vide si l'usage baisse | Éviction |

## Pièges d'examen
- Croire qu'un engagement est une ressource : c'est un **coupon de facturation** ; il ne lance ni ne protège rien (sauf options de capacité explicites).
- Prendre la remise maximale affichée (72 %) pour l'économie réalisée : c'est un **plafond** pour la configuration la plus restrictive.
- Saisir le montant d'un savings plan en équivalent on-demand : il s'exprime en **$/h remisés**.
- Mettre en Spot un driver Spark, une base de production ou un service à état.
- Croire qu'un savings plan compute couvre la licence Windows ou SQL : il ne couvre que l'**infrastructure** (le savings plan databases couvre aussi l'IP logicielle SQL).
- Oublier le minimum de **8 licences cœur** par VM pour Azure Hybrid Benefit.
- Croire que le pre-purchase Databricks couvre les VMs du cluster : il ne couvre que les **DBU**.
- Penser qu'un Database Savings Plan AWS existe en 3 ans ou en All Upfront : **1 an, No Upfront** (déc. 2026).
- Pour l'examen (neutre), répondre avec le concept (*spend-based commitment*), pas avec le nom du produit.

## Questions flash
1. Quelle est la différence fondamentale entre resource-based et spend-based ?
<details><summary>Réponse</summary>

Resource-based = engagement sur une **quantité** d'une ressource précise (famille, région) ; spend-based = engagement sur une **dépense horaire** applicable à tout usage éligible, plus flexible mais un peu moins remisé.
</details>

2. Remises maximales des Standard RI, Convertible RI, Compute SP et EC2 Instance SP AWS ?
<details><summary>Réponse</summary>

**72 %**, **66 %**, **66 %**, **72 %**.
</details>

3. Un savings plan de 14 $/h à 30 % de remise couvre combien d'usage on-demand ?
<details><summary>Réponse</summary>

14 ÷ 0,7 = **20 $/h** ODE.
</details>

4. Préavis d'éviction Spot chez AWS et Azure ?
<details><summary>Réponse</summary>

AWS : **2 minutes** ; Azure : jusqu'à **30 secondes** via Scheduled Events (*best effort*).
</details>

5. Que signifie un prix max Spot Azure de `-1` ?
<details><summary>Réponse</summary>

La VM n'est **jamais évincée pour raison de prix** et ne paie jamais plus que le prix standard ; elle reste évinçable pour raison de capacité.
</details>

6. Combien de licences cœur Windows Server pour une VM de 4 cœurs sous Hybrid Benefit ?
<details><summary>Réponse</summary>

**8** (minimum par VM).
</details>

7. Activer Hybrid Benefit sur une VM en production l'arrête-t-il ?
<details><summary>Réponse</summary>

Non : changement de métadonnée (`licenseType`), **sans redémarrage**.
</details>

8. Que couvre le pre-purchase Azure Databricks ?
<details><summary>Réponse</summary>

Seulement les **DBU** (pas les VMs, le stockage ni le réseau), consommés à tout moment du terme ; ni annulable ni échangeable.
</details>

9. Remises des compute flexible CUD Google ?
<details><summary>Réponse</summary>

**28 %** en 1 an, **46 %** en 3 ans (Compute Engine généraliste).
</details>

10. Quels achats comptent dans l'engagement AWS Private Pricing ?
<details><summary>Réponse</summary>

Services AWS éligibles, **Savings Plans**, **AWS Support** et achats **Marketplace** qualifiés.
</details>

## Points non confirmés
- Droit de double usage Hybrid Benefit pendant une migration (souvent cité **180 jours**) : conditions par édition dans les *Microsoft Product Terms*, non lues ici.

## Sources
- https://www.finops.org/framework/capabilities/rate-optimization/ — définition, blocs d'activités, personas
- https://www.finops.org/wg/commitment-based-discounts-overview/ — resource vs spend-based, exemples par fournisseur
- https://www.finops.org/wg/finops-for-ai-overview/ — on-demand, provisioned capacity, batch, spot pour l'IA
- https://docs.aws.amazon.com/savingsplans/latest/userguide/plan-types.html — 4 types de Savings Plans, remises
- https://aws.amazon.com/about-aws/whats-new/2025/12/database-savings-plans-savings — Database SP : 1 an, no upfront, 35 %
- https://aws.amazon.com/ec2/pricing/reserved-instances/ — Standard 72 %, Convertible 66 %, moyennes, Marketplace
- https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/apply_ri.html — RI = remise de facturation, zonale vs régionale
- https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/spot-instance-termination-notices.html — préavis de 2 minutes
- https://d1.awsstatic.com/onedam/marketing-channels/website/aws/en_US/pricing/approved/pdfs/aws-private-pricing-overview-2026.pdf — AWS Private Pricing, 500 K$/an
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/savings-plan-overview — types, services, paiement, non annulable
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepare-buy-reservation — rôles, paiement mensuel, services exclus
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/manage-reserved-vm-instance — capacity priority
- https://learn.microsoft.com/en-us/azure/virtual-machines/spot-vms — éviction, 30 s, prix max -1
- https://learn.microsoft.com/en-us/azure/virtual-machines/windows/hybrid-use-benefit-licensing — 8 cœurs, 16 par processeur, sans redémarrage
- https://learn.microsoft.com/en-us/azure/virtual-machines/linux/azure-hybrid-benefit-linux — RHEL (Red Hat Cloud Access), SLES BYOS
- https://aws.amazon.com/ec2/spot/ — Spot jusqu'à 90 %
- https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/batch — Batch 50 % moins cher, 24 h
- https://learn.microsoft.com/en-us/azure/databricks/getting-started/high-level-architecture — compute serverless dans le compte Databricks
- https://learn.microsoft.com/en-us/marketplace/azure-consumption-commitment-benefit — MACC et Marketplace à 100 %
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepay-databricks-reserved-capacity — DBCU, ratios 0,55 / 0,30
- https://docs.cloud.google.com/compute/docs/instances/committed-use-discounts-overview — CUD resource-based 55 / 70 %, flex 28 / 46 %
- https://docs.cloud.google.com/docs/cuds — types de CUD, Flexible Savings Plans
- https://docs.cloud.google.com/docs/cuds-flexible-savings-plans — FSP 10 % / 20 %, fenêtre mensuelle
- https://docs.cloud.google.com/run/cud — flex CUD Cloud Run 28 / 46 / 17 %
- https://docs.cloud.google.com/compute/docs/instances/spot — 91 %, préavis 0 / 120 s, arrêt ≤ 30 s
