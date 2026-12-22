# Glossaire — FinOps Certified Engineer

Les termes techniques du FCE. Les termes de base du Framework (principes, personas, phases, maturité, capabilities, showback/chargeback) sont dans le [glossaire FOCP](../03-finops-practitioner/glossaire.md) et ne sont pas répétés ici. Le numéro renvoie à la [fiche topic](README.md#fiches-par-topic) ; « NN/MM » renvoie à la fiche détaillée de référence. Dates de retrait et renommages : [fiche de synthèse](fiche-synthese.md#retraits-et-renommages).

## Thèmes officiels du cours

| Terme | Définition courte | Fiche |
|---|---|---|
| **Cloud Journey for Organizations** | L'évolution des besoins FinOps avec l'adoption du cloud : la dépense devient variable et décidée par les ingénieurs (capex → opex) ; de la console d'un seul compte aux données normalisées multi-fournisseurs et automatisées | [01/01](topics/01-comprendre-couts-allocation/01-cloud-journey.md) |
| **The Iron Triangle** | Arbitrage entre coût, vitesse (délai) et qualité (performance, fiabilité) : améliorer l'un se paie sur les autres ; un arbitrage conscient, documenté et revu est légitime | [02/01](topics/02-optimisation-usage/01-iron-triangle.md) |
| **Partnerships** | Collaboration avec les fournisseurs cloud, les éditeurs d'outils, les MSP et, en interne, Procurement et Finance | [03/06](topics/03-optimisation-tarif/06-partnerships.md) |
| **Data-Driven Decision Making** | Décider à partir de données de coût et d'usage : unit economics, estimation, prévision, expériences | 04 |

## Données et FOCUS

| Terme | Définition courte | Fiche |
|---|---|---|
| **FOCUS** | *FinOps Open Cost and Usage Specification* : spécification ouverte qui normalise les données de coût et d'usage des fournisseurs cloud, SaaS et autres. v1.5 ratifiée le 3 déc. 2026 | 01 |
| **BilledCost** | Montant facturé pour la ligne ; sert à rapprocher la facture | 01 |
| **EffectiveCost** | Coût amorti, achats d'engagement répartis sur l'usage couvert ; vaut 0 sur une ligne Purchase qui couvre d'autres charges | 01 |
| **ListCost** | Coût au prix catalogue public | 01 |
| **ContractedCost** | Coût au prix négocié, avant remises d'engagement | 01, 03 |
| **ChargeCategory** | Nature de la ligne : Usage, Purchase, Tax, Credit, Adjustment | 01 |
| **ChargeClass** | `Correction` quand la ligne corrige une période de facturation déjà close | 01 |
| **CommitmentDiscountStatus** | Used ou Unused : part consommée ou perdue d'un engagement | 01, 03 |
| **PricingCategory** | Standard, Dynamic (ex. spot), Committed, Other | 01 |
| **ServiceProviderName / HostProviderName / InvoiceIssuerName** | Qui vend le service / qui l'héberge / qui émet la facture (`ProviderName` en FOCUS 1.0) | 01 |
| **Colonne `x_`** | Colonne propre à un fournisseur ou à l'organisation, hors spécification | 01 |
| **FOCUS converter / validator** | Outils open source pour convertir un export natif en FOCUS et vérifier la conformité d'un jeu de données | 01 |
| **Cost and usage export** | Export détaillé (horaire ou quotidien, au grain ressource) des coûts vers un stockage ; un export quotidien du mois en cours se remplace, il ne s'ajoute pas | 01, 06 |
| **Manifest** | Fichier qui décrit les partitions d'un export ; on lit l'export à partir de lui | 01, 06 |
| **AWS Data Exports** | Service d'export AWS (CUR 2.0, FOCUS 1.0 et 1.2) : première livraison sous 24 h, puis rafraîchi **au moins une fois par jour** (le « jusqu'à 3 fois par jour » vient du CUR legacy) | 01 |
| **Egress / data transfer** | Trafic sortant facturé : vers Internet, entre régions, entre zones (selon le fournisseur), via NAT | 01, 02 |

## Allocation

| Terme | Définition courte | Fiche |
|---|---|---|
| **Tag coverage** | Part de la dépense (taggable) portant les tags obligatoires ; KPI d'allocation | 01 |
| **Tag inheritance** | Propagation d'un tag du parent (subscription, resource group) vers les ressources ou les lignes de coût | 01, 05, 06 |
| **Backfill** | Application rétroactive d'un tag ou d'un export à des données passées, quand le fournisseur le propose | 01 |
| **Shared cost** | Coût d'une ressource utilisée par plusieurs équipes (cluster, réseau, support) à répartir : égal, proportionnel ou fixe | 01 |
| **Proxy metric** | Mesure d'usage servant de clé de répartition d'un coût partagé (requêtes, Go, vCPU demandés) | 01 |
| **Requests / limits** | Ressources réservées / maximales d'un conteneur Kubernetes ; les requests déterminent la taille des nœuds | 01, 02 |
| **Idle cost** | Capacité payée mais non demandée (cluster, pool) ; allouée au prorata ou portée comme coût de plateforme | 01 |
| **max(request, usage)** | Règle d'allocation Kubernetes qui facture à l'équipe le plus grand des deux | 01 |
| **OpenCost** | Projet open source (CNCF Incubating depuis oct. 2024) d'allocation des coûts Kubernetes | 01, 05 |

## Optimisation de l'usage

| Terme | Définition courte | Fiche |
|---|---|---|
| **Rightsizing** | Ajuster la taille d'une ressource à son usage réel (p95 CPU, p99 mémoire) | [02/02](topics/02-optimisation-usage/02-rightsizing.md) |
| **Azure Advisor** | Recommandations Azure (rightsizing, arrêt) : cibles 40 % CPU p95 / 60 % mémoire p99 en user-facing, lookback 7 j par défaut ; chiffre aux tarifs publics, sans engagements | [02/02](topics/02-optimisation-usage/02-rightsizing.md) |
| **Scheduling** | Éteindre les ressources hors des heures d'usage (dev la nuit et le week-end) | 02 |
| **Scale-to-zero** | Capacité d'un service à ne rien coûter en compute quand il ne reçoit rien | 02 |
| **Orphaned resource** | Ressource sans usage ni propriétaire actif (disque détaché, IP, snapshot) | 02 |
| **Storage tiering / lifecycle** | Déplacer les données vers des tiers moins chers selon leur âge ; durées minimales et frais de lecture | 02 |
| **Workload placement** | Choisir où et sur quoi faire tourner une charge (région, type de service, serverless ou provisionné) | 02, 04 |
| **Savings** | Usage courant : baisse d'une dépense existante, visible sur la facture (*run rate reduction*) ; sens strict du glossaire FinOps : dépense inférieure au budget | 02, 04 |
| **Cost avoidance** | Dépense évitée qui n'a jamais eu lieu (architecture moins chère choisie en revue) | 02, 04 |
| **Licensing & SaaS** | Capability : éviter le sur-déploiement (risque d'audit) et le sous-déploiement (*shelfware*) des licences et du SaaS | 02 |
| **Active-to-Provisioned User Ratio** | Utilisateurs actifs ÷ provisionnés × 100 ; bas = sièges SaaS à récupérer | 02 |
| **License Utilization Rate** | Licences assignées ÷ achetées × 100 | 02 |
| **Go-seconde (GB-second)** | Unité de facturation serverless : mémoire allouée × durée d'exécution | 02 |
| **Control plane fee** | Frais fixes par cluster Kubernetes managé, en plus des nœuds | 01, 02 |
| **Log ingestion / log class** | Facturation des logs au Go ingéré ; classes moins chères à fonctions réduites pour les logs peu requêtés | 02 |

## Sustainability

| Terme | Définition courte | Fiche |
|---|---|---|
| **Carbon intensity** | Émissions par kWh du réseau électrique, variables selon le lieu et l'heure | 02 |
| **Temporal / geographic shifting** | Décaler une charge flexible vers une heure ou une région à plus faible intensité carbone | 02 |
| **Scope 1 / 2 / 3** | Émissions directes / liées à l'énergie achetée / indirectes de la chaîne de valeur (GHG Protocol) ; les émissions du cloud sont du scope 3 pour le client | 02 |
| **SCI** | *Software Carbon Intensity* = ((E × I) + M) par R ; norme ISO/IEC 21031:2024 | 02 |
| **Embodied emissions** | Émissions de fabrication du matériel (terme M du SCI) | 02 |

## FinOps pour l'IA

| Terme | Définition courte | Fiche |
|---|---|---|
| **Input / output tokens** | Unités facturées des API de modèles, en entrée et en sortie, à des prix différents ; incluent system prompt, historique et contexte récupéré | 02 |
| **Provisioned throughput (PTU)** | Débit de modèle réservé, payé à l'heure **utilisé ou non** ; rentable seulement à forte utilisation stable | 02, 03, 06 |
| **Prompt caching / cache hit rate** | Réutilisation d'un préfixe de prompt stable à tarif réduit / lectures cache ÷ total des entrées | 02, 04 |
| **Model fit** | Part des requêtes envoyées à un modèle plus puissant que nécessaire | 02, 04 |
| **Cost per successful outcome** | Coût de tous les runs ÷ runs qui atteignent le niveau de qualité ; métrique de tête de l'IA | 02, 04 |
| **Total Cost of AI (TCA)** | Coût complet d'un produit IA : consommation, infra partagée, travail plateforme, capacités partagées, gaspillage idle et engagé | 02, 04 |
| **PrincipalId / CredentialId** | Colonnes FOCUS 1.5 : identité qui a déclenché la dépense / identifiant utilisé (ex. clé d'API) | 01 |
| **TokenDirection / TokenCacheAction** | Propriétés FOCUS 1.5 de `SkuPriceDetails` : entrée ou sortie / lecture cache, écriture cache, non caché | 01 |

## Optimisation du tarif

| Terme | Définition courte | Fiche |
|---|---|---|
| **Commitment-based discount** | Remise contre un engagement d'usage (resource-based) ou de dépense horaire (spend-based) sur 1 ou 3 ans | 03 |
| **Resource-based / spend-based** | Engagement sur un type de ressource précis / sur un montant horaire, plus flexible et moins remisé | 03 |
| **Coverage** | Usage éligible couvert par des engagements ÷ usage éligible total | 03 |
| **Utilization** | Engagement consommé ÷ engagement acheté | 03 |
| **ESR** | *Effective Savings Rate* officiel = (ContractedCost − EffectiveCost) ÷ ContractedCost : économies des **engagements** seuls, inutilisés compris ; forme Framework : 1 − dépense réelle ÷ équivalent on-demand (même chiffre sans remise négociée) | [03/03](topics/03-optimisation-tarif/03-metriques.md) |
| **Taux d'économie total** | (ListCost − EffectiveCost) ÷ ListCost : **toutes** les remises (négociées + engagements) ; ce n'est pas l'ESR | [03/03](topics/03-optimisation-tarif/03-metriques.md) |
| **Break-even** | Moment ou taux d'utilisation à partir duquel l'engagement devient rentable | 03 |
| **Laddering** | Achats d'engagements échelonnés pour étaler les expirations | 03 |
| **Spot / preemptible** | Capacité excédentaire très remisée, interruptible à tout moment | 03 |
| **Negotiated discount / enterprise commit** | Remise contractuelle contre un engagement de dépense globale ; risque de *shortfall* | 03 |
| **AWS Private Pricing** | Remise négociée AWS (ex-EDP, souvent appelée PPA) contre un engagement à partir de **500 000 $/an** | [03/06](topics/03-optimisation-tarif/06-partnerships.md) |
| **Shortfall** | Montant à payer quand l'engagement de dépense contractuel n'est pas atteint | 03 |
| **BYOL** | *Bring Your Own License* : réutiliser des licences existantes dans le cloud (Hybrid Benefit chez Azure) | 03, 06 |

## Data-Driven Decision Making

| Terme | Définition courte | Fiche |
|---|---|---|
| **Unit economics / unit cost** | Coût rapporté à une unité de valeur (par To traité, par client, par transaction) | 04 |
| **Fully loaded cost** | Coût unitaire incluant les coûts partagés et les engagements amortis | 04 |
| **Planning & Estimating** | Chiffrer une option avant de la construire (explorer) | 04 |
| **Forecasting** | Prévoir la dépense future à partir de l'historique et des moteurs d'usage (s'engager) | 04 |
| **Driver-based forecast** | Prévision = volume prévu du moteur métier × coût unitaire | 04 |
| **Forecast accuracy / variance** | (prévu − réel) ÷ prévu | 04 |
| **Budget / forecasted alert** | Enveloppe de dépense qui **alerte** (sur le réel ou le prévu) mais n'arrête rien ; l'action passe par un action group ou des Budgets actions | [04/05](topics/04-valeur-prevision/05-budgets-dashboards.md) |
| **Shift-left FinOps** | Intégrer le coût dès la conception et la PR plutôt qu'après la facture | 04, 05 |

## Automation et gouvernance

| Terme | Définition courte | Fiche |
|---|---|---|
| **Policy as code** | Règles de conformité versionnées et appliquées automatiquement (Azure Policy, AWS SCP, GCP org policies, OPA) | 05 |
| **Guardrail / gate** | Contrôle **automatique** intégré au chemin (route pavée) qui guide, corrige ou bloque sans jugement humain / point de passage qui exige une **décision humaine explicite** (approbation, seuil) | 05 |
| **audit / deny / modify / deployIfNotExists / denyAction** | Effets Azure Policy : mesurer / bloquer / corriger / déployer ce qui manque / protéger contre une action | 05 |
| **Ordre d'évaluation Azure Policy** | `disabled` → `append` / `modify` → `deny` → `audit` → `manual` → `auditIfNotExists` → `denyAction`, puis après le resource provider : `auditIfNotExists` et `deployIfNotExists` ; « modify passe avant deny » | [05/03](topics/05-automatisation-gouvernance/03-policy-as-code.md) |
| **Remediation task** | Tâche qui applique une politique `modify` ou `deployIfNotExists` aux ressources existantes | 05 |
| **Tag policy / SCP** | AWS : standardiser les valeurs de tags / interdire des actions (dont la création sans tag) | 05 |
| **Dry-run** | Exécution en mode rapport, sans action, pour mesurer l'impact d'une règle | 05 |
| **Infracost** | Outil qui estime le coût d'un changement Terraform et l'affiche dans la PR ; `breakdown`, `diff` et `comment` ne figurent plus dans la référence CLI actuelle (`scan`, `price`…) | 04, 05 |
| **Cloud Custodian** | Moteur open source (CNCF Incubating) de règles YAML pour détecter et corriger les ressources non conformes | 05 |
| **Alert fatigue** | Trop d'alertes non routées, ignorées par les équipes | 05 |
| **Action group** | Azure : cible d'une alerte (e-mail, webhook, function, runbook) qui permet d'agir | [04/05](topics/04-valeur-prevision/05-budgets-dashboards.md), 05, 06 |

## Azure et Databricks (fiche 06, hors examen)

| Terme | Définition courte | Fiche |
|---|---|---|
| **Reservation / savings plan (Azure)** | Engagement sur une ressource (appliqué en premier) / engagement horaire en dollars ; ne s'appliquent pas au serverless Databricks | [06/02](topics/06-azure-databricks-finops/02-engagements-azure.md) |
| **DBU / DBCU** | Unité de consommation Databricks / pré-achat de DBU (tous workloads, serverless compris ; non remboursable, ne couvre pas les VM) | [06/02](topics/06-azure-databricks-finops/02-engagements-azure.md) |
| **Photon** | Moteur Databricks : plus de DBU par heure, mais peut coûter moins au total si le job finit vite ; on juge sur le coût par run | 06 |
| **system.billing.usage / list_prices / cost** | Tables système Databricks d'usage, de prix catalogue et de coût (au prix catalogue) ; prix pris dans `pricing.default` | 06 |
| **Compute policy / serverless usage policy** | Garde-fous du compute classique / attribution (tags) du serverless, ex-*budget policy* | 06 |
| **Actual / amortized cost** | Équivalents Azure de BilledCost / EffectiveCost | 06 |
| **Cost allocation rules** | Répartition des coûts partagés dans Cost Management (EA / MCA), sans effet sur la facture | 06 |
