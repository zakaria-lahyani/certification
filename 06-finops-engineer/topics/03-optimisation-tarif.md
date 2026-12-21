# Optimiser le tarif
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md)

Topics officiels du cours couverts : **Optimizations** (côté tarif) et **Partnerships**. Capability du Framework : **Rate Optimization** (domaine *Optimize Usage & Cost*). En général **centralisée** (équipe FinOps + Procurement), alimentée par l'ingénierie (besoins, stabilité, flexibilité, roadmap). Les bases (définitions, 80 / 9 / 10, ESR) sont dans la fiche [FOCP Optimize Usage & Cost](../../03-finops-practitioner/topics/05-optimize-usage-cost.md) : ici on va plus loin, côté technique et calcul.

## Fiches détaillées par sujet
- [Leviers](03-optimisation-tarif/01-leviers.md) — resource-based, spend-based, Spot, remises négociées, Hybrid Benefit, pre-purchase et IA, avec remises chiffrées par fournisseur
- [Application](03-optimisation-tarif/02-application.md) — ordre d'application (resource avant spend, plus forte remise d'abord), scopes et partage, flexibilité de taille, calcul d'une heure
- [Métriques](03-optimisation-tarif/03-metriques.md) — coverage, utilization, waste, ESR (formes officielle, exacte, FOCUS), break-even, ROI, amortissement, requêtes FOCUS
- [Portefeuille](03-optimisation-tarif/04-portefeuille.md) — couvrir le plancher, règle marginale, laddering, achat centralisé, lecture d'Advisor, chargeback équitable
- [Règles](03-optimisation-tarif/05-regles.md) — échange Azure restreint au 01/02/2027, remboursement 50 000 USD, trade-in, retour AWS SP, CUD non annulables, sortie d'un sur-engagement
- [Partnerships](03-optimisation-tarif/06-partnerships.md) — account team, TAM, Procurement, Finance, outils, MSP / CSP, FinOps Foundation, Intersecting Disciplines

## Ce qu'il faut maîtriser

### 1. Les leviers de tarif

| Levier | Nature | Exemple Azure |
|---|---|---|
| **Remises négociées** | Contrat global | EA / MCA avec **MACC** (Microsoft Azure Consumption Commitment) ou Azure Prepayment, prix privés |
| **Engagement par ressource** | Resource-based commitment | **Reservations** (1 ou 3 ans) |
| **Engagement en dépense** | Spend-based commitment | **Savings plans** compute ou databases (montant/heure, 1 ou 3 ans) |
| **Ressources interruptibles** | Prix dynamique | **Spot VMs** |
| **Licences** | Réutiliser ce qu'on possède | **Azure Hybrid Benefit**, BYOL |
| **Offres programme** | Tarifs spécifiques | Dev/Test pricing, **pre-purchase** (ex. Azure Databricks : DBCU 1 ou 3 ans, ni échangeable ni remboursable) |

Idée clé du Framework : un engagement **n'est pas une ressource**, c'est un **coupon** qui couvre de l'usage existant. L'usage non couvert est payé au tarif à la demande ; le coupon non consommé est payé quand même.

Cas data engineer (Azure Databricks) : un cluster **classique** = des VMs Azure (couvertes par reservations / savings plan compute) **+** des DBUs (couverts seulement par le pre-purchase Databricks). En **serverless**, le calcul est inclus dans le DBU : aucune reservation VM ne s'applique (à vérifier selon le contrat Databricks).

### 2. Équivalences entre fournisseurs

| Concept | AWS | Azure | Google Cloud |
|---|---|---|---|
| Resource-based, remise max | **Standard RI** jusqu'à 72 % ; **Convertible RI** jusqu'à 66 % (échangeable) | **Reservations** (VM, SQL, Cosmos DB, stockage…) | **Resource-based CUD** (vCPU, mémoire, GPU, Local SSD…) : jusqu'à 55 %, 70 % pour memory-optimized |
| Spend-based compute | **Compute Savings Plans** (EC2 toutes familles/régions, Fargate, Lambda) jusqu'à 66 % ; **EC2 Instance SP** (une famille dans une région) jusqu'à 72 % | **Savings plan for compute** (VM, App Service, Functions premium, ACI, Container Apps, Dedicated Host…) jusqu'à 65 % | **Compute flexible CUD** (Compute Engine, GKE, Cloud Run) : 28 % (1 an) / 46 % (3 ans) |
| Spend-based ML / IA | **SageMaker AI SP** jusqu'à 64 % | — | **Flexible Savings Plans** (Gemini / Vertex AI) : 10 % / 20 %, fenêtre **mensuelle** |
| Spend-based bases de données | **Database Savings Plans** (déc. 2025) jusqu'à 35 % : Aurora, RDS, DynamoDB, ElastiCache… ; 1 an, no upfront au lancement (à vérifier si élargi) | **Savings plan for databases** jusqu'à 35 % (SQL DB/MI, PostgreSQL, MySQL, Cosmos DB…) ; couvre infra **et** IP logicielle | Spend-based CUD par produit (Cloud SQL, etc.) |
| Durée | 1 ou 3 ans | 1 ou 3 ans | 1 ou 3 ans |
| Paiement | All / Partial / No upfront (remise ↑ avec l'upfront) | Upfront ou mensuel, **même coût total** | Mensuel |
| Spot | Spot Instances, préavis **2 min** | Spot VMs, éviction *Deallocate* / *Delete*, préavis ≥ 30 s (Scheduled Events) | Spot VMs / preemptible, préavis 0 s (défaut) ou 120 s, puis arrêt *best effort* ≤ 30 s |
| Remise négociée | **EDP** (renommé *Private Pricing Agreement*, à vérifier) | **MACC** | Commit contractuel (à vérifier selon contrat) |
| Partage | Consolidated billing (Organizations), préférences de partage | Scope shared / management group / subscription / RG | Partage au niveau du Cloud Billing account |

Règle universelle du Framework : **plus c'est restrictif, plus c'est remisé** (3 ans > 1 an ; une famille/région > multi-familles/multi-régions).

### 3. Comment un engagement s'applique

| | AWS | Azure | Google Cloud |
|---|---|---|---|
| Granularité | **Horaire** ; l'heure non consommée est perdue | **Horaire**, *use-it-or-lose-it* ; fenêtre de recalcul de 48 h | Horaire (flex CUD) ; **mensuelle** pour Flexible Savings Plans |
| Ordre resource vs spend | **RI d'abord**, puis **EC2 Instance SP**, puis **Compute SP** | **Reservations d'abord**, puis savings plans | **Resource-based CUD d'abord**, puis flex CUD, puis on-demand (remises non cumulables) |
| Ordre dans un SP | Usage au **plus fort % d'économie** d'abord | Usage au **plus fort % de remise** d'abord ; plan **3 ans** avant 1 an ; **scope le plus restreint** d'abord | — |
| Flexibilité de taille | RI **régionale** Linux, tenancy par défaut : **normalization factors** (small = 1, large = 4, xlarge = 8…), appliquée de la plus petite à la plus grande taille | **Instance size flexibility** dans un groupe de séries (ratios) | Les CUD resource-based portent sur vCPU/mémoire, pas sur une taille |
| Scope | RI/SP s'appliquent d'abord au **compte acheteur**, puis à l'organisation (sauf partage désactivé ; *group* / *level sharing* pour SP). RI **zonale** = réserve de **capacité** dans une AZ | Ordre : **RG → subscription → management group → shared**. Rescoper est gratuit et ne change pas le terme | Projet d'achat, ou partagé sur tout le billing account (par défaut pour les comptes créés depuis le 16/06/2026) |

À retenir :
- **Shared scope = meilleure utilisation** (plus d'usage candidat) mais rend l'allocation du bénéfice moins lisible (cf. § 8).
- Un engagement spend-based est exprimé en **$/h au tarif remisé** : un savings plan de **7 $/h** à 30 % de remise couvre **10 $/h** d'usage on-demand. Piège de calcul fréquent.
- Seule la RI **zonale** AWS réserve de la capacité (Azure : l'option *capacity priority* d'une reservation VM à scope unique priorise la capacité) ; les autres engagements sont **purement financiers** (pour la capacité : On-Demand Capacity Reservations, Azure capacity reservations).

### 4. Annuler, échanger, rembourser (état décembre 2026)

| Produit | Échange | Remboursement / annulation |
|---|---|---|
| AWS Standard RI | Non (modification de certains attributs possible) | Revente sur le **RI Marketplace** |
| AWS Convertible RI | Oui, vers une Convertible de valeur ≥ | Pas de revente marketplace |
| AWS Savings Plans | Non | **Retour** possible si engagement ≤ **100 $/h**, acheté depuis ≤ **7 jours** et dans le même mois calendaire |
| Azure Reservations | **Changement au 1er février 2027** : achetées après cette date, plus d'échange si le service est couvert par les savings plans (VM, App Service, SQL Database…). Achetées avant : **un dernier échange**. Exclusions : produits en fin de vie, services non couverts par les savings plans (ex. Azure VMware Solution). La flexibilité de taille ne change pas | Annulation plafonnée à **50 000 USD sur 12 mois glissants** par billing profile / enrollment ; pas de frais aujourd'hui (**12 %** possibles à l'avenir) ; les remboursements issus d'un échange ne comptent pas dans le plafond |
| Azure → savings plan | **Trade-in** d'une reservation vers un savings plan (politique inchangée) | — |
| Azure savings plans | Non | **Ni annulation ni remboursement** ; renouvellement automatique désactivé par défaut |
| Azure pre-purchase, Red Hat, SUSE | Non | Non |
| Google CUD (resource et flex) | Non | **Non annulables** |

Conséquence pour un engineer : après février 2027, une reservation VM Azure devient un engagement quasi rigide (sortie = remboursement plafonné ou trade-in). Si la roadmap est incertaine → savings plan ou terme plus court.

### 5. Quel engagement pour quel profil

| Profil de workload | Levier recommandé | Pourquoi |
|---|---|---|
| Socle 24/7 stable, même famille/région depuis des mois, pas de migration prévue | **Resource-based** (RI, reservation, CUD), 3 ans si roadmap sûre | Remise maximale, risque faible |
| Socle stable mais architecture qui bouge (VM → conteneurs/serverless, changement de région ou de génération) | **Spend-based compute** (Compute SP, savings plan, flex CUD) | Suit l'usage entre familles, régions et services |
| Bases de données managées stables, moteurs qui évoluent | Database savings plan / reservation DB | Selon la stabilité du moteur et du tier |
| Batch interruptible, idempotent, sans état (ETL rejouable, workers Spark, CI) | **Spot** (+ on-demand de secours) | Jusqu'à ~90 % de remise ; tolérance à l'éviction requise |
| Pics journaliers / de fin de mois | **On-demand** + autoscaling | Couvrir un pic = payer du vide le reste du temps |
| Nouveau workload sans historique | On-demand, puis engager après stabilisation | Pas de baseline mesurable |
| Fin de vie ou décommissionnement < 12 mois | On-demand (ou reliquat d'engagements existants) | Le break-even ne serait pas atteint |
| Licences Windows/SQL déjà détenues avec SA | **Hybrid Benefit / BYOL** + engagement sur l'infra | Les engagements compute ne couvrent pas le logiciel |
| Grosse dépense multi-services prévisible sur plusieurs années | **Remise négociée** (EDP / MACC) en plus des engagements | Remise sur tout le catalogue contre un engagement global |
| Inférence GenAI à **débit élevé et stable** (latence garantie requise) | **Provisioned throughput** (débit réservé, type PTU), éventuellement avec réservation | Bloc fixe payé **utilisé ou non** : rentable seulement à forte utilisation |
| Inférence GenAI variable, nouvelle ou expérimentale | **Pay-as-you-go** au token | Les modèles et les volumes changent vite : ne pas s'enfermer |
| Traitements IA non urgents (classification de masse, embeddings, évaluations) | **Batch** (tarif remisé, résultat différé) | Remise contre délai (montant de la remise : à vérifier par fournisseur) |
| Training / fine-tuning GPU planifié | **Réservation de capacité GPU** si la capacité est rare et le calendrier connu ; **spot + checkpointing** si interruptible | Disponibilité GPU = contrainte autant que le prix |

Sur-couche « mille-feuille » : resource-based sur le socle le plus stable → spend-based sur la couche variable mais durable → on-demand sur les pics → spot sur le batch interruptible.

### 6. Métriques et calculs

| Indicateur | Formule | Question posée |
|---|---|---|
| **Coverage** | usage éligible couvert (en équivalent on-demand) ÷ usage éligible total | Quelle part de mon usage paie le tarif réduit ? |
| **Utilization** | engagement consommé ÷ engagement acheté × 100 | Est-ce que je consomme ce que j'ai payé ? |
| **Waste (vacancy)** | coût de l'engagement inutilisé ÷ coût total de l'engagement × 100 (= 1 − utilization) | Combien je jette ? |
| **ESR** | **1 − (dépense réelle avec remises ÷ dépense équivalente on-demand)** | Rendement global (capte sous-couverture **et** sous-utilisation) |
| **Utilisation de rentabilité** | **1 − d** (d = remise) | À partir de quelle utilisation l'engagement fait gagner de l'argent ? |
| **Break-even point** | **durée × (1 − d) ÷ utilisation** | En combien de mois l'engagement est-il « remboursé » ? |
| **Amortissement** | coût upfront ÷ nombre de jours (ou mois) du terme | Coût à allouer par période |

Repères Framework : utilisation ~**80 %** (resource-based stable), break-even **< 9 mois**, ROI **> 10 %**. Un 3 ans dépasse presque toujours 9 mois (36 × 0,44 ÷ 0,95 ≈ 17 mois pour 56 % de remise) : le repère sert à arbitrer le risque, pas à interdire le 3 ans.

**Calcul 1 — coverage, utilization, ESR.** Usage éligible = 50 000 $/mois on-demand. Engagement 1 an, remise 30 %, qui couvre 40 000 $ ODE par mois, mais seuls 36 000 $ sont consommés.
- Coût de l'engagement = 40 000 × 0,7 = **28 000 $**. Utilization = 36 000 ÷ 40 000 = **90 %**. Waste = 4 000 × 0,7 = 2 800 $ (10 %).
- Coverage = 36 000 ÷ 50 000 = **72 %**. On-demand restant = 50 000 − 36 000 = 14 000 $.
- Dépense = 28 000 + 14 000 = 42 000 $ → **ESR = 1 − 42 000 ÷ 50 000 = 16 %** (bien en dessous des 30 % affichés).
- Break-even = 12 × 0,7 ÷ 0,9 = **9,3 mois** (> 9 : limite).

**Calcul 2 — gaspillage après une baisse d'usage.** 10 reservations VM 3 ans, 0,40 $/h on-demand, remise 40 % (0,24 $/h). Un rightsizing ramène la flotte à 7 VMs.
- Utilization = 7 ÷ 10 = **70 %** > 60 % (= 1 − 0,40) : encore rentable.
- Waste = 3 × 0,24 × 730 = **525,60 $/mois** (30 %).
- ESR = 1 − (10 × 0,24) ÷ (7 × 0,40) = 1 − 2,40 ÷ 2,80 = **14,3 %** (contre 40 % avant).
- Options Azure : rescoper en **shared** pour trouver d'autres VMs compatibles ; **échange** (si achetée avant le 01/02/2027 : dernier échange) ; **trade-in** vers un savings plan ; **remboursement** dans la limite des 50 000 USD.

**Calcul 3 — règle marginale (« cover the floor »).** Une tranche d'engagement au niveau *x* est rentable si l'usage dépasse *x* pendant plus de **(1 − d)** des heures. Avec 30 % de remise, une tranche utilisée moins de 70 % du temps fait perdre de l'argent. Plus la remise est forte, plus le point optimal s'éloigne du plancher (FinOps Foundation, *Commitment Discounts Overview*).

**Calcul 4 — amortissement.** Reservation 3 ans all upfront à 26 280 $ : *billed* = 26 280 $ le mois d'achat ; *amortized* = 730 $/mois (24 $/jour) répartis sur les ressources couvertes.

### 7. Stratégie de portefeuille

1. **Optimiser l'usage d'abord** (rightsizing, extinction, nettoyage), mais **ne pas attendre la fin** : engager dès maintenant la base qui survivra aux optimisations connues.
2. Mesurer la **baseline** sur l'usage horaire : le **plancher**, pas la moyenne (la moyenne inclut les pics).
3. Fixer une **cible de couverture** par couche (ex. 90–100 % du plancher stable, 0 % des pics), suivie comme KPI avec l'ESR.
4. **Échelonner (laddering / staggering)** : acheter par petites tranches réparties dans l'année (quand une nouvelle couche d'usage devient stable) pour que des engagements expirent **régulièrement** → réévaluation continue, pas de « falaise d'expiration ».
5. **Achat centralisé** : l'équipe FinOps gère un **portefeuille** (pas un achat par équipe) ; les achats unitaires des équipes sont restreints (IAM, policy EA/MCA *Reserved Instances* désactivée pour les non-admins).
6. Surveiller **chaque jour** l'utilisation, alerter sur les baisses et **avant** les expirations ; décider du renouvellement en amont.

Exemple de laddering sur 12 mois (plancher qui passe de 60 à 120 $/h ODE par vagues de migration trimestrielles, remise 30 %) :

| Mois d'achat | Tranche (ODE $/h) | Expire fin de | Part du portefeuille final |
|---|---|---|---|
| M1 | 60 | M12 | 50 % |
| M4 | +20 | M15 | 17 % |
| M7 | +20 | M18 | 17 % |
| M10 | +20 | M21 | 17 % |

Résultat chiffré dans l'Exercice pratique : ESR annuel **26,7 %** contre 12,8 % pour un achat unique de 120 dès M1 (vide pendant la migration) et 0 % si on attend la fin. Pour lisser la tranche de 50 % qui expire d'un coup, la renouveler en deux moitiés (ex. une part 1 an, une part 3 ans).

Séquence Microsoft : **rightsizer → échanger les reservations sous-utilisées → les convertir (trade-in) en savings plan si l'usage varie → acheter des reservations pour le stable → compléter par un savings plan** dimensionné sur la baseline nettoyée. Attendre **3 jours** entre l'achat d'un savings plan et celui d'une reservation (le temps que les recommandations se mettent à jour). « Les remises réduisent le tarif, pas le gaspillage. »

### 8. Chargeback des remises : qui touche l'économie ?

Le fournisseur applique la remise là où elle rapporte le plus (shared scope, % le plus élevé d'abord), pas forcément à l'équipe qui a « justifié » l'achat. Il faut donc une règle d'allocation explicite, communiquée pour éviter le *bill shock*.

| Méthode | Principe | + | − |
|---|---|---|---|
| **Bénéfice suit l'usage** | Chaque équipe paie le coût **amorti** des lignes couvertes chez elle (ce que FOCUS donne via `EffectiveCost`) | Simple, natif | Équipes chanceuses vs malchanceuses selon l'algorithme d'application |
| **Répartition proportionnelle** | Coût total (engagements + on-demand éligible) réparti au prorata de l'usage éligible ODE | **Même ESR pour tous** : équitable | Moins lisible pour les ingénieurs |
| **Tarif on-demand + pot central** | Équipes facturées à l'on-demand ; les économies financent le FinOps ou sont redistribuées | Finance l'équipe centrale | Masque le vrai coût unitaire |
| **Inutilisé** | Porté par le central (achat central) **ou** par l'équipe qui a demandé l'engagement | Central : incite au partage ; équipe : responsabilise ses prévisions | À décider avant l'achat |

Exemple : savings plan à 7 000 $/mois couvrant 10 000 $ ODE. Équipe A : 8 000 $ ODE, entièrement couverts. Équipe B : 4 000 $ ODE, dont 2 000 couverts.
- Bénéfice suit l'usage : A paie 5 600 $ (ESR 30 %), B paie 1 400 + 2 000 = 3 400 $ (ESR 15 %).
- Proportionnel : total 9 000 $ pour 12 000 $ ODE → A 6 000 $, B 3 000 $, **ESR 25 % chacun**.

### 9. Remises négociées, marketplace, crédits

- **Remise négociée / commit d'entreprise** (EDP-PPA, MACC, commit Google) : engagement de dépense globale sur plusieurs années contre une remise sur le catalogue ou des avantages. **Shortfall** : si l'engagement n'est pas atteint, on paie la différence (vérifier les clauses). Négociée par **Procurement**, à partir des données d'usage et de prévision fournies par FinOps et Engineering ; souvent sous NDA.
- Les remises négociées **se cumulent** en général avec les engagements ; Azure applique le tarif le plus bas entre savings plan et remise de consommation (ACD). Les recommandations Azure tiennent compte des prix négociés.
- **Marketplace** : les offres *Azure benefit eligible* achetées via le portail Azure sur une subscription du contrat comptent **à 100 %** dans le MACC (pas les achats par carte, ni via Azure Prepayment, ni les licences hybrides/on-prem). AWS : les achats Marketplace éligibles comptent dans l'EDP/PPA jusqu'à un **plafond négocié** (souvent cité ~25 %, à vérifier ; règles durcies pour les SaaS non hébergés sur AWS).
- **Crédits** (migration, startups, programmes partenaires) : réduisent le coût facturé mais **expirent** ; les tracer séparément (FOCUS : `ChargeCategory = Credit`) pour ne pas gonfler artificiellement l'ESR ou fausser le coût unitaire.

### 10. Licences : Azure Hybrid Benefit et BYOL

| Licence | Condition | Effet |
|---|---|---|
| **Windows Server** | Licences cœur avec **Software Assurance** ou abonnement éligible ; **8 cœurs minimum par VM** | Tarif compute de base, sans la licence Windows |
| **SQL Server** | Software Assurance (ou abonnement éligible) | Remise sur SQL Database / MI en vCore, SQL sur VM |
| **RHEL / SLES** | Abonnement éligible (à vérifier selon l'offre) | Retire le coût de la licence Linux payante |

- Activation par un **flag de licence** (`licenseType = Windows_Server`), **sans redémarrage** ; valable tant que la SA / l'abonnement est actif.
- **Se cumule** avec reservations et savings plans compute (qui couvrent l'infrastructure, pas le logiciel).
- Fenêtre de migration : jusqu'à **180 jours** d'usage simultané on-prem + Azure (conditions exactes par édition à vérifier dans les Product Terms).

### 11. Partnerships : avec qui l'engineer travaille

| Partenaire | Apporte | Ce que l'engineer lui fournit / en attend |
|---|---|---|
| **Account team du fournisseur** (account manager, solution architects) | Roadmap produits (souvent sous NDA), aide aux revues d'architecture (Well-Architected), programmes de migration et crédits, prix privés | Plans d'architecture, vagues de migration, besoins de capacité ; challenger les recommandations (le fournisseur vend aussi) |
| **TAM / support** (plans Enterprise, Unified, Premium) | Escalade, revues de coût et d'opérations, accès aux équipes produit | Incidents, demandes de quotas, retours produit |
| **Éditeurs d'outils FinOps** (dont *FinOps Certified Platforms*) | Visibilité multi-cloud, recommandations, automatisation des achats d'engagements | Données (exports FOCUS), tags, intégration CI/CD ; vérifier les frais (souvent % des économies) |
| **MSP / revendeurs / CSP** (dont *FinOps Certified Service Providers*) | Gestion déléguée, facturation, achats d'engagements pour le client | Accès aux données de facturation ; attention : en CSP, échanges et remboursements passent par le partenaire |
| **Procurement** | Négocie contrats, commits d'entreprise, renouvellements | **Prévisions d'usage**, croissance attendue, flexibilité requise, risques (migrations, fin de vie) |
| **Finance** | Budget, prépaiement vs mensuel, capex/opex, approbations, allocation des remises | Prévisions par produit, scénarios d'engagement, hypothèses de croissance |
| **ITAM / SAM** | Positions de licences (SA, BYOL, Hybrid Benefit) | Inventaire des VMs et cœurs, besoins de licences |
| **FinOps Foundation** | Framework, FOCUS, groupes de travail, communauté, certifications de personnes et d'organisations | Retours d'expérience, contributions |

**Partenaires internes : capability *Intersecting Disciplines*** (coordonner FinOps avec les autres disciplines IT sans leur dicter leur fonctionnement) : **ITFM**, **ITAM / SAM**, **ITSM**, **IT Security**, **Enterprise Architecture**, **Platform Engineering**, **DevOps / SRE**, **Portfolio Management**. Responsabilités de l'Engineering citées : tenir compte des licences détenues, des plateformes disponibles et des modèles d'architecture (pas seulement du coût) ; **taguer** pour que l'impact sur les autres disciplines soit mesurable ; comprendre le **TCO** (implémentation, développement, exploitation) avec FinOps et les *allied personas* ; répartir les coûts par application, produit, *business capability*.

Données de négociation que l'engineer prépare : historique d'usage par service et par région, **baseline** et saisonnalité, prévisions à 1–3 ans liées à la roadmap (nouveaux produits, migrations, décommissionnements), services qui vont croître ou disparaître, contraintes (souveraineté, régions, capacité GPU).

### 12. Les engagements dans FOCUS

| Colonne / valeur | Sens |
|---|---|
| `ChargeCategory = Purchase` | Ligne d'achat de l'engagement (upfront ou récurrent), `EffectiveCost = 0` car le coût est amorti sur l'usage |
| `PricingCategory = Committed` | Ligne d'usage tarifée via un engagement |
| `CommitmentDiscountCategory` | **Spend** (savings plan, flex CUD) ou **Usage** (RI, reservation, CUD resource-based) |
| `CommitmentDiscountStatus` | **Used** / **Unused** : les lignes Unused portent le coût du vide |
| `CommitmentDiscountQuantity` + `CommitmentDiscountUnit` | Quantité consommée ou restante (en heures, ou en devise pour Spend) |
| `CommitmentDiscountId`, `CommitmentDiscountType` | Quel engagement, quel type fournisseur |
| ESR version FOCUS | (`ContractedCost` − `EffectiveCost`) ÷ `ContractedCost` (base = prix négocié) ; avec `ListCost` comme base, on mesure **toutes** les remises |

## Mind map
```mermaid
mindmap
  root((Optimiser tarif))
    Leviers
      Reservations RI CUD
      Savings plans
      Spot
      Remises négociées
      Hybrid Benefit
    Application
      Resource avant spend
      Plus forte remise d abord
      Scope partagé
      Size flexibility
    Métriques
      Coverage
      Utilization
      ESR
      Break even
      Waste
    Portefeuille
      Couvrir le plancher
      Échelonner les achats
      Achat centralisé
      Chargeback équitable
    Règles
      Échange Azure limité 2027
      Remboursement 50k USD
      Savings plan non annulable
      CUD non annulable
    Partnerships
      Account team et TAM
      Procurement et Finance
      Outils et MSP
      FinOps Foundation
```

## Cheat codes
- **« Coupon, pas ressource »** : un engagement couvre de l'usage, il ne crée rien ; le coupon vide est payé.
- **« Taille avant tarif, mais n'attends pas »** : optimiser l'usage, engager la base qui survivra.
- **« Plancher, pas moyenne »** : on engage sur le minimum stable de la courbe horaire.
- **« 1 − d »** : utilisation de rentabilité (30 % de remise → 70 %) ; et une tranche marginale ne vaut que si l'usage la dépasse plus de (1 − d) du temps.
- **« Break-even = durée × (1 − d) ÷ U »** ; repères **80 / 9 / 10**.
- **« ESR voit tout »** : sous-utilisation et sous-couverture le font baisser ; l'ESR < remise affichée.
- **« SP en $ remisés »** : 7 $/h de savings plan à 30 % couvrent 10 $/h on-demand.
- **« R avant S »** : resource-based avant spend-based, chez les 3 fournisseurs.
- **« Azure : 3 ans avant 1 an, petit scope avant grand »** (savings plans) ; reservations : RG → subscription → MG → shared.
- **« 50k / 12 mois / 12 % »** : plafond de remboursement Azure, fenêtre glissante, frais futurs possibles.
- **« Février 2027 »** : reservations Azure achetées après = plus d'échange si couvert par un savings plan ; trade-in toujours possible.
- **« Escalier »** : achats échelonnés, expirations régulières, jamais de falaise.
- **« Proportionnel = même ESR pour tous »** : la répartition équitable des remises.
- **« L'engineer apporte la prévision, Procurement signe »**.

## Pièges d'examen
- « Acheter des engagements » n'est jamais la première réponse si l'usage n'est pas optimisé… mais « tout attendre » non plus.
- Viser 100 % de couverture ou 100 % d'utilisation : le bon objectif est l'**ESR maximal** ; une couverture trop prudente laisse de l'argent sur la table.
- Confondre **coverage** (côté usage) et **utilization** (côté engagement).
- Calculer la couverture d'un savings plan avec le montant engagé au lieu de son équivalent on-demand.
- Croire que la remise affichée (ex. 72 %) est l'économie réalisée : c'est un **maximum**, et l'ESR intègre le vide et le non couvert.
- Prendre la **moyenne** d'usage comme baseline : elle inclut les pics → sur-engagement.
- Spot pour une base de données de production, un driver Spark ou un service avec état strict : non.
- Le savings plan Azure ne peut pas être annulé ; la reservation est remboursable dans la limite de 50 000 USD, et son **échange** est restreint pour les achats après le 01/02/2027.
- Les engagements compute ne couvrent pas les **licences** : c'est le rôle de Hybrid Benefit / BYOL.
- Un engagement **zonal / capacity reservation** réserve de la capacité ; une reservation ou un savings plan classique **ne garantit pas** la capacité.
- Engineering n'achète pas seul : l'achat est **central** ; l'ingénierie fournit prévisions et signale les changements (migration, fin de vie).
- Un fournisseur cloud est un **partenaire**, pas un arbitre neutre : ses recommandations sont à valider avec vos données et votre roadmap.
- Débit IA réservé (provisioned throughput) dimensionné sur le **pic** = coupon vide la plupart du temps ; dimensionner sur le plancher stable, le reste en pay-as-you-go (paper *AI FinOps Overview*).
- Les recommandations Azure Advisor sont **par subscription** et calculées en **3 ans** par défaut : vérifier la recommandation au scope shared et le terme adapté.

## Exercice pratique
**Durée : 50 min.** Données fictives. Usage compute éligible en $/h **équivalent on-demand (ODE)**, mois de 720 h. Remise 1 an spend-based : **30 %** sur tout l'usage couvert.

**Profil horaire du mois (courbe de charge)**

| Heures | Usage ODE | Origine |
|---|---|---|
| 480 h (nuits, week-ends) | 60 $/h | Socle 24/7 : APIs, streaming, cluster de base |
| 220 h (jours ouvrés 8 h–18 h) | 90 $/h | + jobs et notebooks interactifs |
| 20 h (clôture de fin de mois) | 130 $/h | + batch de clôture |

**Partie A — Niveau optimal (20 min)**
1. Coût on-demand mensuel ?
2. Pour un engagement de **60**, **90** et **130 $/h ODE** : coût de l'engagement, coverage, utilization, waste ($ et %), dépense totale, ESR, break-even.
3. Avec la règle marginale, quel est le niveau optimal ? Quel montant horaire faut-il saisir à l'achat du savings plan ?
4. Avec un 3 ans à 50 % de remise, le niveau optimal change-t-il ? À partir de quelle remise faudrait-il couvrir jusqu'à 90 ?

**Partie B — Risque de migration (5 min)** : 15 $/h du socle (un service legacy) pourraient migrer vers du serverless au mois 7, probabilité 50 %. Après migration, le profil baisse de 15 $/h à toute heure (45 / 75 / 115). Faut-il engager 60 ou seulement 45 ? À partir de quelle probabilité de migration faudrait-il s'arrêter à 45 ?

**Partie C — Plan d'échelonnement sur 12 mois (10 min)** : nouvelle roadmap. Le plancher passe de **60** (T1) à **80** (T2), **100** (T3), **120** (T4) par vagues de migration ; même forme de profil (plancher sur 480 h, +30 sur 220 h, +70 sur 20 h). Comparer sur 12 mois : (a) attendre la fin des migrations, tout en on-demand ; (b) acheter 120 dès M1 ; (c) acheter 60 à M1 et ne plus rien faire ; (d) ladder : 60 à M1, +20 à M4, M7, M10 (tranches 1 an). Puis : que se passe-t-il si la vague 4 est annulée ? Quel calendrier d'expiration en année 2, et comment le lisser ?

**Partie D — Lire une recommandation Azure Advisor (15 min)**

| Champ | Valeur |
|---|---|
| Recommandation | *Buy virtual machine reserved instances to save money over pay-as-you-go costs* |
| SKU / région | Standard_D4s_v5, West Europe |
| Terme | 3 years |
| Recommended quantity | 6 |
| Scope | Single subscription : `sub-data-prod` |
| Look-back period | 30 days |
| Estimated annual savings | ≈ 5 360 USD |
| Prix (fictifs) | Pay-as-you-go 0,200 $/h ; reservation 3 ans 0,088 $/h effectif |

Distribution horaire sur 30 jours du nombre de D4s_v5 actifs : 4 VMs pendant 15 % des heures, 6 VMs 45 %, 8 VMs 30 %, 10 VMs 10 %.
1. Remise et utilisation de rentabilité ?
2. Vérifier la quantité 6 avec la règle marginale. Utilization et économie annuelle pour 4, 6, 8, 10 reservations ?
3. Break-even à la quantité 6 ? Comparer au repère des 9 mois.
4. Citer 4 vérifications avant d'acheter (ce que la carte Advisor ne dit pas).
5. Décision finale ?

<details><summary>Solution détaillée</summary>

**Partie A**
1. ODE = 480 × 60 + 220 × 90 + 20 × 130 = 28 800 + 19 800 + 2 600 = **51 200 $/mois**.
2. Tableau :

| Engagement (ODE $/h) | 60 | 90 | 130 |
|---|---|---|---|
| Capacité ODE (× 720 h) | 43 200 | 64 800 | 93 600 |
| Coût engagement (× 0,7) | 30 240 | 45 360 | 65 520 |
| Usage couvert | 43 200 | 50 400 | 51 200 |
| Coverage | **84,4 %** | **98,4 %** | **100 %** |
| Utilization | **100 %** | **77,8 %** | **54,7 %** |
| Waste | 0 | 10 080 $ (22,2 %) | 29 680 $ (45,3 %) |
| On-demand restant | 8 000 | 800 | 0 |
| Dépense totale | 38 240 | 46 160 | 65 520 |
| **ESR** | **25,3 %** | **9,8 %** | **−28,0 %** |
| Break-even = 12 × 0,7 ÷ U | **8,4 mois** ✓ | 10,8 mois ✗ | 15,4 mois (jamais dans le terme) |

   Détail 90 : couvert = 480 × 60 + 220 × 90 + 20 × 90 = 50 400. Plus de coverage ≠ plus d'économie : l'ESR s'effondre dès que l'engagement dépasse le plancher.
3. Règle marginale : la tranche 60→90 n'est utilisée que 240 h sur 720 = **33 %** du temps, < 70 % (1 − 0,30) → perte. Optimum = **le plancher, 60 $/h ODE**. Saisie du savings plan en $/h remisés : 60 × 0,7 = **42 $/h**.
4. 3 ans à 50 % : seuil = 50 % des heures ; 33 % < 50 % → optimum toujours **60**. Il faudrait une remise > 1 − 0,333 = **66,7 %** pour couvrir jusqu'à 90.

**Partie B**
- Tranche 45→60 sans migration : gain = 15 × 720 − 0,7 × 15 × 720 = 10 800 − 7 560 = **+3 240 $/mois**.
- Après migration, cette tranche n'est utilisée que pendant les 240 h où l'usage ≥ 60 : valeur = 15 × 240 = 3 600 $ ; coût 7 560 $ → **−3 960 $/mois**.
- Espérance sur 12 mois (p = 50 %) : 6 × 3 240 + 0,5 × (6 × 3 240) + 0,5 × (6 × −3 960) = 19 440 + 9 720 − 11 880 = **+17 280 $** → engager **60**.
- Seuil : 38 880 − 43 200 × p = 0 → **p = 90 %**. Il faut une migration quasi certaine pour s'arrêter à 45 (le surplus est en partie absorbé par les heures de pointe).

**Partie C**

| Plan | Payé sur 12 mois | ESR | Coverage | Utilization | Waste |
|---|---|---|---|---|---|
| (a) Attendre, tout on-demand | 873 600 $ | 0 % | 0 % | — | 0 |
| (b) 120 dès M1 | 761 760 $ | 12,8 % | 95,9 % | 80,8 % | 139 440 $ |
| (c) 60 seulement | 718 080 $ | 17,8 % | 59,3 % | 100 % | 0 |
| (d) **Ladder** 60 / +20 / +20 / +20 | **640 320 $** | **26,7 %** | 89,0 % | 100 % | 0 |

- Vague 4 annulée (plancher 100 au T4) : (b) paie 747 360 $ (ESR 10,0 %, waste 159 600 $) ; (d) n'achète pas la tranche de M10 → 610 080 $ (ESR 26,5 %, zéro waste). Le ladder **absorbe l'imprévu** car chaque achat est décidé sur un usage **observé**.
- Expirations en année 2 : fin M12 (60 = 50 % du portefeuille), fin M15 (20), fin M18 (20), fin M21 (20). Pour lisser la grosse tranche : la renouveler en deux moitiés (30 en 1 an, 30 en 3 ans si le socle est sûr) ou découper dès l'achat initial. Chaque tranche est rentable seule : break-even 8,4 mois à 100 % d'utilisation.

**Partie D**
1. Remise = 1 − 0,088 ÷ 0,200 = **56 %** ; utilisation de rentabilité = **44 %**.
2. Part des heures avec au moins *k* VMs : ≥ 4 : 100 % ; ≥ 5–6 : 85 % ; ≥ 7–8 : 40 % ; ≥ 9–10 : 10 %. Les reservations 1 à 6 sont utilisées > 44 % du temps → rentables ; la 7e et la 8e (40 %) ne le sont pas → **6 confirmé**.

| Quantité | VMs couvertes en moyenne | Utilization | Économie annuelle |
|---|---|---|---|
| 4 | 4,0 | 100 % | 3 925 $ |
| **6** | 5,7 | **95 %** | **5 361 $** |
| 8 | 6,5 | 81,3 % | 5 221 $ |
| 10 | 6,7 | 67 % | 4 030 $ |

   Calcul pour 6 : (5,7 × 0,200 − 6 × 0,088) × 8 760 = (1,140 − 0,528) × 8 760 = **5 361 $**. Advisor recommande la quantité qui **maximise l'économie**, pas celle qui donne 100 % d'utilisation (4).
3. Break-even = 36 × 0,44 ÷ 0,95 ≈ **16,7 mois** > 9 mois : normal pour un 3 ans ; ne l'accepter que si la flotte D4s_v5 est sûre sur 3 ans.
4. Vérifications :
   - **Scope** : Advisor ne recommande qu'au niveau d'une subscription ; regarder la recommandation au scope shared / billing profile (Reservations > Add) pour ne pas doublonner entre subscriptions.
   - **Terme** : Advisor calcule en 3 ans par défaut ; comparer avec un 1 an et avec un savings plan compute.
   - **Roadmap** : migration prévue vers Databricks serverless ou AKS ? Rightsizing en attente ? Nouvelle génération de VM ?
   - **Achats récents** : un savings plan acheté il y a moins de 3 jours fausse la recommandation (attendre 3 jours, ne pas acheter les deux en même temps).
   - **Politique d'échange** : achetée après le 01/02/2027, cette reservation VM ne sera plus échangeable (sortie = remboursement plafonné à 50 000 USD ou trade-in en savings plan).
   - **Look-back** : comparer 7, 30 et 60 jours ; une tendance à la baisse sur 7 jours invalide une recommandation sur 60.
5. Décision : roadmap stable → acheter **6** reservations (scope shared si d'autres subscriptions ont des D4s_v5) ; roadmap incertaine → couvrir ce socle avec un **savings plan compute** (remise moindre mais flexible) ou un 1 an. Faire valider par le FinOps central (achat en portefeuille).

</details>

## Questions d'entraînement

**Q1.** *(Optimizations — calcul)* An organization buys a spend-based commitment of $14/hour. Covered usage gets a 30 % discount. In a given hour, eligible usage is worth $25 at on-demand rates. What are the commitment coverage and utilization for that hour?
A. Coverage 56 %, utilization 100 %
B. Coverage 80 %, utilization 100 %
C. Coverage 80 %, utilization 70 %
D. Coverage 100 %, utilization 80 %
<details><summary>Réponse</summary>

**B.** 14 $ au tarif remisé couvrent 14 ÷ 0,7 = 20 $ d'usage on-demand. Coverage = 20 ÷ 25 = 80 % ; l'engagement est entièrement consommé → utilization 100 %.
A : compare le montant remisé (14) à l'usage on-demand (25), unités incohérentes. C : 70 % est le taux payé, pas l'utilisation. D : l'engagement ne couvre pas tout l'usage ; il reste 5 $ à l'on-demand.
</details>

**Q2.** *(Optimizations — calcul)* Eligible usage is worth $200,000/month on demand. A commitment costing $120,000/month covers up to $160,000 of on-demand usage (25 % discount), but utilization is only 90 %. Remaining usage is paid on demand. What is the Effective Savings Rate?
A. 25 %
B. 16.2 %
C. 12 %
D. 28 %
<details><summary>Réponse</summary>

**C.** Usage couvert = 160 000 × 0,9 = 144 000 ; on-demand restant = 56 000 ; dépense = 120 000 + 56 000 = 176 000 ; ESR = 1 − 176 000 ÷ 200 000 = 12 %.
A : remise affichée, ignore le vide et le non couvert. B : modèle mental U × C × D (0,9 × 0,72 × 0,25), qui ignore le coût du vide et surestime. D : part de l'usage payée à l'on-demand (56 000 ÷ 200 000), pas une économie.
</details>

**Q3.** *(Optimizations — calcul)* A 1-year commitment offers a 35 % discount. Forecast utilization is 80 %. What is the approximate break-even point, and does it meet the FinOps Framework's guidance?
A. 7.8 months; yes
B. 9.75 months; no, guidance is under 9 months
C. 5.2 months; yes
D. 12 months; commitments break even only at term end
<details><summary>Réponse</summary>

**B.** Break-even = 12 × (1 − 0,35) ÷ 0,80 = 9,75 mois > 9 mois : hors repère ; réduire la quantité ou choisir plus flexible.
A : calcul à 100 % d'utilisation. C : 12 × 0,35 ÷ 0,80, on a pris la remise au lieu du taux payé. D : faux, l'engagement est remboursé dès que la valeur on-demand consommée égale son coût.
</details>

**Q4.** *(Optimizations — calcul)* Hourly usage is at or above 100 units 100 % of the time and at or above 130 units only 40 % of the time. A commitment offers a 50 % discount. Should the commitment be raised from 100 to 130 units?
A. Yes, higher coverage always increases savings
B. Yes, because 40 % utilization of the extra slice beats the 50 % discount
C. No, the extra slice is used only 40 % of the time, below the 50 % break-even utilization (1 − discount)
D. No, commitments should never exceed 80 % coverage
<details><summary>Réponse</summary>

**C.** Une tranche marginale est rentable si elle est utilisée plus de (1 − d) = 50 % du temps ; 40 % < 50 % → elle coûte plus qu'elle ne rapporte.
A : au-delà du plancher, le vide mange les économies (ESR en baisse). B : raisonnement inversé ; il faut comparer l'utilisation à 1 − d. D : aucun plafond de coverage de ce type ; le repère ~80 % concerne l'utilisation.
</details>

**Q5.** *(Optimizations)* A platform team runs a steady compute baseline, but plans to move most workloads from virtual machines to managed containers and serverless over the next 12 months, possibly changing region. Which rate lever best fits the baseline?
A. 3-year resource-based commitment for the current instance type
B. Spend-based compute commitment that applies across instance families, regions and eligible compute services
C. Spot capacity for the whole baseline
D. No commitment until the migration is complete
<details><summary>Réponse</summary>

**B.** Le spend-based suit l'usage d'un service éligible à l'autre et entre régions, au prix d'une remise un peu moindre.
A : la ressource réservée disparaîtra → sous-utilisation. C : le socle de production n'est pas interruptible. D : attendre 12 mois coûte plus cher qu'une approche équilibrée.
</details>

**Q6.** *(Optimizations)* A company has resource-based and spend-based commitments that could both cover the same running instance. Generally, which is applied first, and why?
A. The spend-based commitment, because it is more flexible
B. The resource-based commitment, because it is more restrictive and usually more discounted, so applying it first reduces waste
C. Whichever was purchased first
D. Both apply together and their discounts add up
<details><summary>Réponse</summary>

**B.** Chez les grands fournisseurs, les engagements resource-based (RI, reservations, CUD) s'appliquent avant les spend-based : ils ne peuvent servir qu'à cet usage précis, alors que le spend-based peut couvrir autre chose.
A : l'inverse gaspillerait le resource-based. C : l'ordre ne dépend pas de la date d'achat. D : les remises d'engagement ne se cumulent pas sur une même heure d'usage.
</details>

**Q7.** *(Optimizations)* Why does a FinOps team spread commitment purchases across the year in small tranches (laddering) instead of one large annual purchase?
A. Providers give extra discounts for frequent purchases
B. So that some commitments expire regularly, allowing the portfolio to adapt to usage changes and avoiding a single expiration cliff
C. To keep utilization below 80 %
D. Because commitments cannot exceed one month of usage
<details><summary>Réponse</summary>

**B.** Le Framework recommande d'étaler les achats pour qu'il y ait toujours des engagements à réévaluer ; chaque achat se fait sur un usage observé.
A : aucune remise liée à la fréquence. C : l'objectif est une utilisation élevée, pas basse. D : faux, les termes sont de 1 ou 3 ans.
</details>

**Q8.** *(Data-Driven Decision Making)* A shared commitment saves money mostly in Team A's accounts because the provider applies it where the discount is highest. Team B, which justified the purchase, complains it sees no benefit. Which allocation gives every team the same effective savings rate?
A. Allocate amortized cost exactly where the provider applied the discount
B. Spread total commitment and eligible on-demand cost in proportion to each team's eligible on-demand-equivalent usage
C. Charge all teams list price and keep the savings centrally without reporting
D. Give the whole discount to the team that requested the purchase
<details><summary>Réponse</summary>

**B.** La répartition proportionnelle donne à chaque équipe le même ESR ; la règle doit être claire et communiquée.
A : reproduit le déséquilibre. C : masque le vrai coût et la valeur, contraire à la transparence. D : arbitraire et pénalise les autres consommateurs couverts.
</details>

**Q9.** *(Partnerships)* Procurement is negotiating a multi-year enterprise spend commitment with a cloud provider. What is the most valuable input from engineering?
A. A list of preferred instance types to request extra discounts on
B. Usage history, baseline, and forecasts tied to the architecture roadmap (migrations, new products, decommissions)
C. The provider's recommended commitment amount, accepted as is
D. Nothing; contract negotiations are owned only by Procurement and Finance
<details><summary>Réponse</summary>

**B.** Le montant engagé doit refléter un usage prévisible ; l'ingénierie connaît la roadmap qui fera croître ou baisser la consommation.
A : utile en marge, mais secondaire face à la prévision. C : le fournisseur a intérêt à un engagement élevé ; il faut valider avec ses propres données. D : Procurement négocie, mais sans données d'ingénierie le risque de shortfall augmente.
</details>

**Q10.** *(Partnerships)* An organization has an enterprise consumption commitment with its cloud provider and needs a third-party observability tool. What should the engineer check before buying it?
A. Whether the tool is available through the provider's marketplace and eligible to count toward the commitment
B. Whether the tool can be paid with cloud credits that expire
C. Whether the provider's account team uses the tool internally
D. Nothing; marketplace purchases never count toward commitments
<details><summary>Réponse</summary>

**A.** Les achats marketplace éligibles (achetés selon les règles du contrat) comptent dans l'engagement, ce qui réduit le risque de shortfall. Vérifier l'éligibilité et un éventuel plafond.
B : les crédits sont une autre question, et leur expiration ne crée pas d'éligibilité. C : sans rapport avec le coût ou le contrat. D : faux, plusieurs fournisseurs font compter les achats marketplace éligibles.
</details>

**Q11.** *(FOCUS)* In a FOCUS dataset, how do you isolate the cost of commitment capacity that was paid for but not consumed?
A. Filter `ChargeCategory = Purchase` and sum `EffectiveCost`
B. Filter `CommitmentDiscountStatus = Unused` and sum `EffectiveCost`
C. Filter `PricingCategory = Standard` and sum `BilledCost`
D. Filter `CommitmentDiscountCategory = Spend` and sum `ListCost`
<details><summary>Réponse</summary>

**B.** Les lignes `Unused` portent le coût amorti du vide.
A : les lignes Purchase ont `EffectiveCost = 0` (coût amorti ailleurs). C : `Standard` = usage au tarif normal, non couvert. D : `Spend` sépare les engagements en dépense des engagements en quantité, pas l'utilisé de l'inutilisé.
</details>

**Q12.** *(The Iron Triangle)* An architect wants a 3-year resource-based commitment for maximum discount, but product plans a re-architecture within 18 months. How should the trade-off be handled?
A. Always pick the deepest discount; cost is the only goal
B. Make the trade-off explicit: weigh discount against flexibility and delivery plans, e.g. cover only the long-lived baseline with resource-based commitments and use spend-based or shorter terms for the rest
C. Freeze the re-architecture to protect the commitment
D. Buy nothing and stay fully on demand
<details><summary>Réponse</summary>

**B.** Coût, rapidité et qualité/flexibilité s'arbitrent : on choisit le levier selon la durée de vie probable de l'usage.
A : maximiser la remise sans regarder la roadmap mène au gaspillage. C : l'engagement ne doit pas bloquer une décision d'architecture porteuse de valeur. D : renonce à des économies sûres sur la base stable.
</details>

**Q13.** *(Optimizations — FinOps for AI)* A generative AI feature has a steady baseline of traffic all day, with short unpredictable spikes several times per week. The team is evaluating a provisioned throughput (reserved capacity) offer from its model provider. What is the most cost-effective approach?
A. Provision throughput for the highest observed spike so that no request ever uses pay-as-you-go
B. Provision throughput for the stable baseline only and let spikes overflow to pay-as-you-go token pricing
C. Stay fully on pay-as-you-go because reserved capacity is never cheaper per token
D. Move the spikes to a batch interface with delayed results
<details><summary>Réponse</summary>

**B.** Le débit réservé est payé **utilisé ou non** : il est rentable sur le plancher stable ; les pics restent en pay-as-you-go (même logique que « couvrir le plancher » des engagements).
A : capacité vide la plupart du temps, plus chère par token à faible utilisation. C : faux, à forte utilisation le débit réservé peut être moins cher et garantit la latence. D : le trafic interactif ne tolère pas un résultat différé.
</details>

## Auto-test
1. Coverage 95 %, utilisation 65 %. Diagnostic et actions ?
<details><summary>Réponse</summary>Sur-engagement : on a acheté plus que l'usage réel. Rescoper en shared, échanger si encore possible (Azure : achats avant le 01/02/2027), trade-in vers un savings plan, ne pas renouveler la part excédentaire.</details>

2. Remise de 35 % sur une réservation. À partir de quelle utilisation est-elle rentable ?
<details><summary>Réponse</summary>Au-delà de 65 % (1 − 0,35).</details>

3. Une plateforme migre des VM vers Container Apps dans l'année. Reservation ou savings plan ?
<details><summary>Réponse</summary>Savings plan compute : il suit l'usage entre services éligibles (VM, Container Apps, App Service…).</details>

4. Payé 81 000 € pour un usage valant 100 000 € à la demande. ESR ?
<details><summary>Réponse</summary>19 % (1 − 81 000 / 100 000).</details>

5. Activer Hybrid Benefit sur une VM Windows en production provoque-t-il une interruption ?
<details><summary>Réponse</summary>Non : c'est un flag de licence (`licenseType`), sans redémarrage. Et il se cumule avec une reservation ou un savings plan, qui ne couvrent pas la licence.</details>

## Sources
- FinOps Framework, Rate Optimization : https://www.finops.org/framework/capabilities/rate-optimization/
- FinOps Foundation, Commitment Discounts Overview (break-even, couverture optimale, central vs décentralisé, allocation des économies) : https://www.finops.org/wg/commitment-based-discounts-overview/
- FinOps Foundation, ESR : https://www.finops.org/wg/how-to-calculate-effective-savings-rate-esr/
- FinOps Certified Platform / Service Provider : https://www.finops.org/certification-for-organizations/finops-certified-platform/ · https://www.finops.org/certification-for-organizations/finops-tool-services-certification-faq/
- AWS Savings Plans (types, remises) : https://docs.aws.amazon.com/savingsplans/latest/userguide/what-is-savings-plans.html · https://docs.aws.amazon.com/savingsplans/latest/userguide/plan-types.html
- AWS, application des Savings Plans (ordre, partage) : https://docs.aws.amazon.com/savingsplans/latest/userguide/sp-applying.html
- AWS, retour d'un Savings Plan : https://docs.aws.amazon.com/savingsplans/latest/userguide/return-sp.html
- AWS Database Savings Plans : https://aws.amazon.com/about-aws/whats-new/2025/12/database-savings-plans-savings
- AWS RI Standard vs Convertible : https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/reserved-instances-types.html · remises : https://aws.amazon.com/ec2/pricing/reserved-instances/
- AWS, application des RI (régionale, zonale, normalization factor) : https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/apply_ri.html
- Azure, échanges et remboursements (changement du 01/02/2027) : https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/exchange-and-refund-azure-reservations
- Azure savings plans : https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/savings-plan-compute-overview · application : https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/discount-application
- Azure, scopes et achat des reservations : https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepare-buy-reservation
- Azure, recommandations de reservation (Advisor) : https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/reserved-instance-purchase-recommendations
- Azure Marketplace et MACC : https://learn.microsoft.com/en-us/marketplace/azure-consumption-commitment-benefit
- Google Cloud CUDs : https://docs.cloud.google.com/docs/cuds · resource-based : https://docs.cloud.google.com/compute/docs/instances/committed-use-discounts-overview · flex CUD : https://docs.cloud.google.com/run/cud
- FinOps Framework, Intersecting Disciplines : https://www.finops.org/framework/capabilities/intersecting-disciplines/
- FinOps Foundation, AI FinOps Overview (on-demand, provisioned throughput, réservations, batch) : https://www.finops.org/wg/finops-for-ai-overview/
- FOCUS, colonnes d'engagement : https://focus.finops.org/docs/specification/v1-4/columns/cost-and-usage/commitment-discount-status/ · https://focus.finops.org/docs/specification/v1-2/columns/commitment-discount-category/ · exemples : https://focus.finops.org/docs/specification/v1-4/sections/appendix/commitment-discounts/

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0) et des documentations fournisseurs.
