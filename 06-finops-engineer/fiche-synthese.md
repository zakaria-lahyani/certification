# Fiche de synthèse — FinOps Certified Engineer (à relire à J-2)

> Le condensé des 6 [fiches topics](README.md#fiches-par-topic), à relire avec ta fiche d'erreurs ([suivi.md](suivi.md)).
> L'examen est **en anglais** et **neutre vis-à-vis des fournisseurs** : on répond avec les concepts (*commitment-based discount*, *policy as code*), pas avec les noms de produits (Advisor, savings plan, cluster policy).
> Les bases du Framework (principes, personas, phases, maturité, 22 capabilities) sont dans la [fiche de synthèse FOCP](../03-finops-practitioner/fiche-synthese.md) : à relire une fois en diagonale.

## Les principes en une page

| Topic | Le principe | L'image à retenir |
|---|---|---|
| [01 — Comprendre les coûts et les allouer](topics/01-comprendre-couts-allocation.md) | Piloter le coût cloud demande une donnée fiable et normalisée, attribuée à un propriétaire, puis surveillée ; sans propriétaire, aucune action. | Une addition de restaurant partagée : ticket détaillé (export), format commun (FOCUS), chacun ses plats (tags), l'eau et le pain selon une règle (coûts partagés), l'addition anormale repérée (anomalie). |
| [02 — Optimiser l'usage](topics/02-optimisation-usage.md) | Payer seulement ce qui sert : supprimer l'inutile, éteindre, réduire, puis choisir une architecture qui suit la demande, sans casser les exigences. | Une maison en hiver : éteindre les pièces vides, régler le chauffage à la taille des pièces, puis seulement négocier le prix de l'électricité. |
| [03 — Optimiser le tarif](topics/03-optimisation-tarif.md) | Payer moins cher chaque unité en s'engageant seulement sur la part d'usage qui durera, au bon niveau, sans s'enfermer. | Une carte de cantine payée d'avance : rentable si l'on y mange assez souvent, perdue les jours où l'on mange ailleurs. |
| [04 — Valeur, estimation et prévision](topics/04-valeur-prevision.md) | Rapporter chaque euro à ce qu'il produit, le chiffrer avant de construire, et donner à l'ingénieur un signal sur lequel il peut agir. | Une voiture : le plein payé (coût total), la consommation aux 100 km (coût unitaire), le GPS (prévision), le plein autorisé (budget). |
| [05 — Automatisation et gouvernance](topics/05-automatisation-gouvernance.md) | Coder les règles FinOps pour que le coût soit contrôlé avant d'être engagé, et que ce qui passe quand même soit détecté et corrigé automatiquement. | Une autoroute : glissières partout (guardrails), péage aux grosses sorties (gates), dépanneuse pour ce qui sort quand même (remédiation). |
| [06 — Azure et Databricks](topics/06-azure-databricks-finops.md) (hors examen) | Databricks classic a deux factures, DBU et VM Azure : mesurer tout, optimiser l'usage, engager la base stable, et répondre à l'examen en concepts neutres. | Un taxi : le compteur (DBU) tourne pendant la course, la voiture (VM) se paie à part tant qu'elle n'est pas rendue ; en serverless, la course inclut la voiture. |

## 1. Les 5 réflexes qui font gagner des points

1. **Valeur avant coût** : la bonne réponse respecte les exigences (SLA, performance, conformité, délai) **au moindre coût**. La moins chère n'est pas forcément la bonne.
2. **Usage avant tarif, mais sans attendre** : rightsizer puis engager la base qui restera ; « tout attendre » est aussi une mauvaise réponse.
3. **Progressif et réversible** : audit → warn → deny ; dry-run, notification, délai de grâce, hors-prod d'abord. L'automatisation la plus agressive n'est jamais la bonne réponse.
4. **L'ingénierie décide de son usage, le central achète** : l'engineer fournit données et prévisions, Procurement signe, Finance suit le budget.
5. **Comparer des coûts unitaires et des tendances**, pas des totaux.

## 2. Thèmes officiels → l'essentiel

| Thème officiel | À retenir | Fiche |
|---|---|---|
| **Cloud Journey for Organizations** | La dépense passe d'achats centraux planifiés (capex) à une dépense variable décidée par les ingénieurs (opex) ; les besoins grandissent avec l'adoption : console et budgets → exports et tags obligatoires → pipeline FOCUS multi-sources → coût dans les outils des développeurs | [01/01](topics/01-comprendre-couts-allocation/01-cloud-journey.md) |
| **Data** | Exports détaillés horaires au grain ressource, chargés dans un store central ; remplacer la partition du mois, pas l'ajouter ; contrôles qualité (total = facture) | [01](topics/01-comprendre-couts-allocation.md) |
| **FOCUS** | Spécification ouverte (pas un outil) qui normalise les données de coût cloud, SaaS et autres ; v1.5 ratifiée le 3 déc. 2026 | [01](topics/01-comprendre-couts-allocation.md) |
| **The Iron Triangle** | Coût, vitesse, qualité : on en choisit deux. Un arbitrage **conscient, documenté et réexaminé** est légitime | [02/01](topics/02-optimisation-usage/01-iron-triangle.md) |
| **Optimizations** | Usage (rightsizing, extinction, orphelins, stockage, architecture) puis tarif (engagements, spot, licences) | [02](topics/02-optimisation-usage.md), [03](topics/03-optimisation-tarif.md) |
| **Sustainability** | Réduire l'usage d'abord, puis décaler dans le temps ou l'espace ; les émissions du fournisseur sont ton scope 3 | [02](topics/02-optimisation-usage.md) |
| **Partnerships** | Fournisseurs cloud, éditeurs d'outils, MSP, Procurement, Finance : propriété claire, données partagées | [03/06](topics/03-optimisation-tarif/06-partnerships.md) |
| **Data-Driven Decision Making** | Unit economics, estimation avant déploiement (shift-left), prévision, savings vs avoidance | [04](topics/04-valeur-prevision.md) |
| **Automation** | Policy as code, garde-fous en CI/CD et au runtime, remédiation sûre, outils | [05](topics/05-automatisation-gouvernance.md) |

## 3. Data et FOCUS

**Les 4 coûts : « B-E-L-C »** et, en agrégé, **ListCost ≥ ContractedCost ≥ EffectiveCost**.

| Colonne | Sens | Usage |
|---|---|---|
| `BilledCost` | Ce qui est facturé | Rapprocher la facture |
| `EffectiveCost` | Coût amorti (engagements répartis sur l'usage couvert) | **Showback, unit economics, comparaisons** |
| `ListCost` | Prix catalogue | Mesurer toutes les remises |
| `ContractedCost` | Prix négocié, avant remises d'engagement | Isoler l'économie d'engagement |

| Colonne | Valeurs à connaître |
|---|---|
| `ChargeCategory` | Usage, Purchase, Tax, Credit, Adjustment (« Un Petit Taxi Coûte Assez ») |
| `ChargeClass` | `Correction` = corrige une période déjà close |
| `CommitmentDiscountStatus` | Used / **Unused** (= engagement payé mais non consommé) |
| `PricingCategory` | Standard, Dynamic (spot), Committed, Other |
| Fournisseurs | `ServiceProviderName` (vendeur), `HostProviderName` (hébergeur), `InvoiceIssuerName` (facturier) ; `ProviderName` en FOCUS 1.0 |
| Colonnes propres | préfixe **`x_`** (ex. `x_CostCenter`) |

- **EffectiveCost = 0** seulement sur un achat **qui couvre** d'autres charges (un engagement). Un forfait de support garde `EffectiveCost = BilledCost`.
- Σ EffectiveCost = Σ BilledCost seulement sur l'ensemble achat + usage couvert de la période d'engagement, pas sur un mois isolé.
- **Trois écarts** : `ListCost − ContractedCost` = négociation ; `ContractedCost − EffectiveCost` = engagements ; `ListCost − EffectiveCost` = total.
- **ESR officiel = (ContractedCost − EffectiveCost) ÷ ContractedCost** : il ne compte que les **engagements** (fiche de référence : [Métriques de tarif](topics/03-optimisation-tarif/03-metriques.md)). La forme Framework, 1 − (dépense réelle ÷ équivalent on-demand), donne le même chiffre quand il n'y a pas de remise négociée.
- **(ListCost − EffectiveCost) ÷ ListCost** n'est **pas** l'ESR : c'est le **taux d'économie total** (remises négociées + engagements).
- Réalité des fournisseurs (déc. 2026) : AWS livre FOCUS 1.0 et 1.2 (Data Exports, rafraîchis **au moins une fois par jour**), Azure un dataset 1.2-preview, GCP une preview.

**Allocation**
- « **Hiérarchie = squelette, tags = détail, proxy = partagé** » ; tagué ne veut pas dire alloué (un cluster partagé reste à répartir).
- Tags imposés au provisioning (IaC, CI, policy) : « **Deny le parent, Modify l'enfant, Remédier l'existant** ».
- Un tag ajouté aujourd'hui ne recolore pas l'historique (sauf backfill ou héritage proposés par le fournisseur).
- **Kubernetes** : allouer sur **max(request, usage)**, traiter l'**idle** explicitement (au prorata ou en coût de plateforme).
- **Egress** : « Entrer gratuit, sortir payant, traverser coûte » ; inter-zones facturé sur AWS et GCP, gratuit sur Azure ; NAT Gateway = Go traité payant ; premier levier : rapprocher le calcul de la donnée.
- **Anomalie ≠ budget** : « Budget = enveloppe, anomalie = surprise ». Une anomalie peut être légitime : on ajuste l'attendu et on documente.

## 4. Optimisation de l'usage

| Levier | Règle |
|---|---|
| Rightsizing | Sur **p95 CPU / p99 mémoire**, sur un cycle métier complet, jamais la moyenne ; la mémoire demande un agent ([02/02](topics/02-optimisation-usage/02-rightsizing.md), dont Azure Advisor) |
| Extinction | Dev en heures ouvrées : *Stopped* ≠ *deallocated* |
| Orphelins | « Détecter, prévenir, attendre, supprimer » : trouver le propriétaire, notifier, délai de grâce, puis automatiser |
| Stockage | Tiers froids = stockage moins cher mais lecture plus chère, durées minimales, archive hors ligne |
| Architecture | Irrégulier → serverless ; stable → provisionné + engagé ; interruptible → spot ; co-localiser calcul et donnée |
| Kubernetes | Les **requests** font la facture du cluster : requests gonflées = nœuds vides payés |

- **Savings** = baisse d'une dépense existante, visible sur la facture (*run rate reduction* ; au sens strict du glossaire FinOps : dépense sous le budget) ; **cost avoidance** = dépense qui n'a jamais eu lieu. On les reporte séparément.
- Le rightsizing est mené par **l'ingénierie** ; FinOps fournit données, priorités et suivi.
- Serverless n'est pas toujours moins cher : calculer le point de bascule (coût fixe ÷ coût unitaire) et tenir compte de la croissance.
- Serverless = requêtes + Go-seconde ; Kubernetes managé = nœuds + **frais de control plane** par cluster ; observabilité = Go ingérés, rétention, cardinalité.
- **Licensing & SaaS** : Active-to-Provisioned = actifs ÷ provisionnés ; true-up oui, true-down non → optimiser **avant** le renouvellement ; marketplace + droits BYOL déjà détenus = paiement en double.

**FinOps pour l'IA**
- Tokens d'entrée et de sortie (prix différents) ; system prompt, historique et RAG sont facturés. Training = heures GPU, inference = tokens / appels.
- Leviers : **le plus petit modèle qui tient la qualité** (routage), prompt caching, batch pour le non urgent, moins de tokens envoyés, GPU idle éteint.
- **Provisioned throughput** = payé utilisé ou non : sur le plancher stable seulement, pics au token.
- KPI de tête : **coût par résultat réussi** (tous les runs ÷ runs réussis), reporté en distribution ; allocation : une clé d'API par équipe, passerelle, FOCUS 1.5 `CredentialId` / `PrincipalId`.

**Sustainability**
- « Le kWh le plus propre est celui qu'on ne consomme pas » : supprimer l'inactif avant de déplacer la charge.
- Décalage **temporel** (charge flexible) ou **géographique** (si souveraineté, latence et egress le permettent).
- **SCI** (ISO/IEC 21031:2024) : un taux par unité fonctionnelle ; les crédits carbone ne le font pas baisser.
- Scopes 1 et 2 du fournisseur = **scope 3** du client.

## 5. Optimisation du tarif

| Indicateur | Formule | Piège |
|---|---|---|
| **Coverage** | usage éligible couvert ÷ usage éligible total (en équivalent on-demand) | Pas le total de la dépense au dénominateur |
| **Utilization** | engagement consommé ÷ engagement acheté | L'usage au-delà de l'engagement ne la fait pas dépasser 100 % |
| **ESR** (officiel) | (ContractedCost − EffectiveCost) ÷ ContractedCost ; forme Framework : 1 − dépense réelle ÷ équivalent on-demand | Engagements seuls, inutilisés compris ; ESR < remise affichée ; ≠ taux d'économie total (base ListCost) |
| **Utilisation de rentabilité** | 1 − remise | La remise affichée est un maximum |
| **Break-even** | durée × (1 − d) ÷ U | Comparer aux repères de la [carte des chiffres](#carte-des-chiffres) |

- « **Coupon, pas ressource** » : un engagement couvre de l'usage ; le coupon vide est payé.
- Engager sur le **plancher stable** de la courbe horaire, pas sur la moyenne. Une tranche marginale ne vaut que si l'usage la dépasse plus de (1 − d) du temps.
- **Resource-based avant spend-based** (« R avant S ») ; acheter **en escalier** (expirations régulières, jamais de falaise).
- Un spend-based est exprimé en $ remisés : 7 $/h à 30 % couvrent 10 $/h on-demand.
- Répartition des remises : proportionnelle = même ESR pour tous (équitable) ; « le bénéfice suit l'usage » = plus lisible mais inégal.
- Spot : jamais pour une base stateful critique ni pour un driver Spark.
- Les engagements compute ne couvrent pas les **licences** (BYOL / Hybrid Benefit).
- **Remise négociée** (commit d'entreprise : AWS Private Pricing, MACC, commit Google) : engagement de dépense globale, risque de **shortfall** ; négociée par Procurement à partir des prévisions de l'ingénierie.
- Le fournisseur est un **partenaire**, pas un arbitre neutre : ses recommandations sont à valider avec tes données et ta roadmap.

## 6. Data-Driven Decision Making

- « **Total monte, unitaire baisse = on gagne** » ; total ↑ et unitaire ↑ = dérive.
- Un bon dénominateur suit le coût, est influençable par l'équipe, mesuré automatiquement, compris et difficile à truquer (« CIMCT »). Diviser par les runs **réussis** et les To **traités**, pas par ce qui a été lancé.
- Unit economics sur **EffectiveCost** amorti, jamais sur BilledCost (pics d'achat).
- « Coût par vCPU » = métrique d'efficacité de ressource, pas métrique unitaire business.
- « **Estimer = explorer, prévoir = s'engager** » (Planning & Estimating ≠ Forecasting). Prévision : historique → rolling + tendance → driver-based (volume prévu × coût unitaire).
- Écarts : (prévu − réel) ÷ prévu ; (budget − réel) ÷ budget. **On divise par la référence**, jamais par le réel.
- Budget : alerte sur le **prévu** (*forecasted*) pour être prévenu avant le dépassement, avec une marge pour le délai des données (fiche de référence : [Budgets et dashboards](topics/04-valeur-prevision/05-budgets-dashboards.md)).
- **Shift-left** : le diff de coût vit dans la PR. L'IaC voit les ressources, pas l'usage : egress et consommation demandent des hypothèses.
- Avoidance créditée sans baseline documentée **avant** l'action = Crawl.

## 7. Automation et gouvernance

| Effet de politique | Rôle |
|---|---|
| **audit** | mesure, ne bloque rien |
| **deny** | bloque la création non conforme ; ne corrige pas l'existant |
| **modify** | corrige (ex. héritage de tag) ; l'existant seulement avec une tâche de remédiation |
| **deployIfNotExists** | déploie un composant manquant |
| **denyAction** | protège contre une action (ex. suppression) |

- **Ordre d'évaluation Azure Policy** (création ou mise à jour) : `disabled` → `append` / `modify` → `deny` → `audit` → `manual` → `auditIfNotExists` → `denyAction` ; puis, après le succès du resource provider, `auditIfNotExists` et `deployIfNotExists`. **« modify passe avant deny »** : un `modify` qui hérite le tag du RG évite que le `deny` sur ce tag bloque la création ([policy as code](topics/05-automatisation-gouvernance/03-policy-as-code.md)).
- Maturité : « **Script → nuit → pipeline → en direct** ». Run = appliqué dans le pipeline et au runtime, pas un meilleur dashboard.
- Automatiser complètement ce qui est **réversible, fréquent et petit** ; garder un humain pour l'**irréversible, rare et gros** (achat d'engagement).
- Remédiation sûre : **dry-run, notifier, attendre, agir, tracer** ; chemin d'exception daté et revu.
- « **Budget alerte, action group agit** » : un budget seul n'arrête rien (Azure : action group ; AWS : Budgets actions).
- Gouverner au plus haut scope pertinent (organisation, OU, management group, folder) ; CI = tôt, runtime = filet (les deux sont nécessaires).
- « **Warn pour mesurer, fail pour le clair, gate pour le gros** » ; un guardrail est une route pavée, un gate une barrière.
- Outils : OpenCost (coûts K8s, CNCF Incubating), Cloud Custodian (règles YAML, CNCF Incubating), Infracost (coût en PR ; CLI actuelle `scan`, `price`… : `breakdown`, `diff` et `comment` ne figurent plus dans la référence). Construire ou acheter : critères documentés, standards ouverts (FOCUS), clauses de sortie.
- Trop d'alertes non routées = **alert fatigue** : router vers le propriétaire, regrouper, prioriser.

## 8. Transposition Azure et Databricks (hors examen)

- Engagements Azure (fiche de référence : [Engagements Azure](topics/06-azure-databricks-finops/02-engagements-azure.md)) : reservation (appliquée en premier) / savings plan / pré-achat DBCU (DBU seulement, tous workloads, serverless compris, non annulable) / Hybrid Benefit.
- **Databricks serverless** : aucune réservation ni aucun savings plan Azure ne s'y applique (les VM sont incluses dans le DBU) ; seul le pré-achat DBCU couvre ses DBU.
- **Photon** : plus de DBU par heure, mais il peut coûter moins au total si le job finit assez vite. On juge sur le **coût par run** (taux × durée), jamais sur le taux seul.
- Requêtes `system.billing.usage` × `list_prices` : **`pricing.default`** (prix catalogue, sans remises) ; toujours `SUM(usage_quantity)`.
- Le budget Azure alerte, l'action group agit ; un budget Databricks ne bloque que Unity Gateway et Genie.

## 9. Les calculs types (refaits dans l'examen blanc)

| Calcul | Exemple | Résultat |
|---|---|---|
| Rightsizing p95 | 16 vCPU à 30 % = 4,8 vCPU ; cible ≤ 70 % | 8 vCPU (60 %) |
| Coverage | 70 k couverts sur 100 k éligibles (120 k au total) | 70 % |
| Coût unitaire | 45 k / 1 500 To → 54 k / 2 000 To | 30 → 27 $/To (−10 %) |
| Utilization | 32 850 $ consommés sur 50 $/h × 730 h | 90 %, 3 650 $ perdus |
| ESR | 150 k payés pour 200 k on-demand (pas de remise négociée) | 25 % |
| Taux d'économie total vs ESR | list 9 800 · contracted 9 330 · effective 8 980 | 8,4 % (base List) vs 3,8 % (ESR, base Contracted) |
| K8s avec idle redistribué | 25 vCPU sur 80 vCPU demandés, cluster 12 k$ | 3 750 $ |
| Break-even utilisation | engagement à 60 % du tarif, payé toutes les heures | 60 % des heures |
| Bascule serverless / provisionné | 1 500 $ fixe vs 0,20 $ / 1 000 req | 7,5 M req/mois |

## Carte des chiffres

Les « Chiffres à connaître » des 6 topics, sans doublon, triés par thème. Les dates de retrait et les renommages sont dans la table suivante.

| Chiffre | Ce que c'est | Topic |
|---|---|---|
| **Données, exports, FOCUS** | | |
| ≥ 1 / jour | AWS Data Exports : rafraîchissement garanti, première livraison sous 24 h (« jusqu'à 3 / jour » = CUR legacy) | 01 |
| 2 semaines | Révision possible du mois précédent par AWS (le pipeline remplace aussi ce mois) | 01 |
| 72 h · 5 premiers jours | Azure : charges tardives après la clôture (et délai possible en pay-as-you-go) · second run qui réécrit le mois précédent | 01, 04, 06 |
| 8 à 24 h | Azure : disponibilité habituelle des coûts ; effet de la tag inheritance | 04, 05, 06 |
| 13 mois / 7 ans | Rattrapage d'export Azure : portail / API | 01, 06 |
| < 1 Go | Taille d'une partition d'export Azure, non compressée | 06 |
| 3 décembre 2026 | Ratification de FOCUS 1.5 : 5 datasets, Cost and Usage = 69 colonnes | 01 |
| 1.2-preview | Version FOCUS la plus récente des exports Azure EA et MCA | 01, 06 |
| 19 | Valeurs de `ServiceCategory` (comparer par catégorie, pas par nom de service) | 01 |
| 6 | Propriétés IA de `SkuPriceDetails` (4 pour le modèle, 2 pour les tokens) | 01 |
| **Allocation et réseau** | | |
| > 90 % | Repère de *tagging compliance*, en coût effectif | 01 |
| 12 mois | Backfill du statut des cost allocation tags AWS (statut seulement) | 01 |
| 100 % | Partagé réparti ÷ partagé (validation de l'allocation) | 01 |
| 50 tags | Maximum par ressource Azure | 06 |
| 0,01 $/Go | Inter-AZ AWS **dans chaque sens** (aller simple = 0,02 $/Go) ; GCP 0,01 $/GiB ; Azure 0 | 01 |
| 100 Go / mois | Sortie Internet gratuite AWS et Azure | 01 |
| 0,10 $/h · 0,60 $/h | Control plane par cluster : EKS, GKE, AKS Standard · EKS / GKE en support étendu | 01, 02 |
| 2 lignes (3) | Lignes CUR ajoutées par pod et par heure : CPU + mémoire (+ accélérateur) | 01 |
| **Anomalies** | | |
| 60 j · 36 h · 5 | Détection Azure : historique d'entraînement, délai après la journée UTC, règles d'alerte par subscription | 01, 06 |
| < 2 % / > 7 % | Anomaly Detection Rate vert / rouge (jaune entre les deux) | 01 |
| **Optimisation de l'usage** | | |
| 60 h sur 168 h → ≈ 64 % | Hors prod 12 h × 5 j au lieu de 24 × 7 | 02, 05 |
| ≈ 217 h sur 730 h → ≈ 70 % | Hors prod 10 h × 5 j sur un mois moyen | 02 |
| p95 CPU, p99 mémoire | Percentiles de dimensionnement | 02 |
| 2 à 4 semaines | Fenêtre de métriques usuelle d'une analyse de rightsizing (couvrir un cycle métier) | 05 |
| 40 % / 60 % · 80 % / 80 % | Cibles Advisor sur la nouvelle taille (CPU p95 / mémoire p99) : user-facing · non user-facing | 02 |
| < 3 % CPU, < 2 % réseau | Critères d'arrêt (shutdown) d'Advisor ; mémoire ignorée | 02 |
| 7 j (7 à 90 j), 48 h | Lookback Advisor par défaut (configurable), recalcul | 02 |
| 14 / 32 / 93 j | Lookback Compute Optimizer : défaut / gratuit / payant | 02 |
| 8 j | Métriques des recommandations de type de machine Google Cloud | 02 |
| 30 / 90 / 180 j | Durée minimale Azure Blob Cool / Cold / Archive (suppression anticipée facturée) | 01, 02 |
| Jusqu'à 15 h | Réhydratation Archive en priorité standard | 02 |
| 7 j | Rétention par défaut des fichiers supprimés Delta avant `VACUUM` | 02 |
| 0,005 $/h | IPv4 publique AWS, utilisée ou non (≈ 3,65 $/mois) | 02 |
| 15 j | Seuil d'inactivité Google Cloud pour disques et IP non attachés | 02 |
| 90 jours | Exemple de seuil d'inactivité pour récupérer un siège SaaS | 05 |
| 2 min · 30 s · 0 ou 120 s | Préavis spot AWS · Azure · Google Cloud | 02, 03 |
| 90 % / 91 % | Remise spot maximale AWS / Google | 02, 03 |
| Jusqu'à 20 % / 60 % | Graviton : coût / énergie en moins (chiffres fournisseur) | 02 |
| 0,20 $ par million ; 0,0000166667 $/Go-s | Requêtes et durée AWS Lambda (x86) | 02 |
| < 50 % pendant 10 min | Requests d'un nœud sous lesquelles le Cluster Autoscaler le retire | 02 |
| 10 % | Budget de disruption Karpenter par défaut | 02 |
| −50 % | Batch Bedrock vs on-demand | 02 |
| 1 / 0,7 / 0,4 | Facteurs de risque faible / moyen / élevé (score de priorisation) | 02 |
| Payback ≤ 6 mois | Value threshold d'exemple | 02 |
| **Sustainability** | | |
| ((E × I) + M) par R | SCI, ISO/IEC 21031:2024 : un taux, pas un total | 02 |
| Le 19, 12 mois | Azure Carbon optimization : données du mois M disponibles le 19 de M+1 ; rétention | 02, 06 |
| **Optimisation du tarif** | | |
| 72 % · 66 % | Remise max AWS : Standard RI et EC2 Instance SP · Convertible RI et Compute SP | 03 |
| 65 % · 35 % | Remise max Azure : savings plan compute · savings plan databases (35 % aussi pour AWS Database Savings Plan) | 03, 06 |
| 64 % | SageMaker AI Savings Plan (AWS) | 03 |
| 55 % / 70 % | CUD resource-based Google (memory-optimized : 70 %) | 03 |
| 28 % / 46 % | Flex CUD Google, 1 an / 3 ans | 03 |
| 10 % / 20 % | Flexible Savings Plans Google (IA), 1 an / 3 ans | 03 |
| 1 − d | Utilisation de rentabilité (30 % de remise → 70 %) | 03 |
| ~80 % · < 9 mois · > 10 % | Repères Framework : utilisation, break-even, ROI | 03 |
| 48 h | Recalcul de l'application d'un savings plan Azure (ne pas alerter sur des données plus récentes) | 03 |
| 3 jours | Attente entre l'achat d'un savings plan et d'une reservation Azure | 03 |
| 50 000 USD / 12 mois glissants | Plafond de remboursement des reservations Azure, par billing profile ou enrollment | 03, 06 |
| 12 % | Frais de résiliation Azure possibles à l'avenir | 03 |
| 100 $/h · 7 jours · même mois | Conditions de retour d'un AWS Savings Plan | 03 |
| 8 cœurs | Minimum de licences cœur par VM pour Azure Hybrid Benefit | 03, 06 |
| 500 000 $/an | Engagement minimal d'AWS Private Pricing (ex-EDP) | 03 |
| 100 % | Part d'un achat Marketplace éligible comptée dans le MACC (Google aussi, hors exclusions) | 03 |
| 0,55 / 0,30 | DBCU consommés par 1 DBU All-purpose / Jobs Premium | 06 |
| **Budgets, prévision, unit economics** | | |
| (Prévision − Réel) ÷ Prévision | Forecast Accuracy Rate ; négatif = réel au-dessus | 04 |
| (Budget − Réel) ÷ Budget | Variance budget vs réel ; négatif = défavorable | 04 |
| 20 / 15 / 12 % | Variance max budget vs réel en Crawl / Walk / Run | 04 |
| Volume × coût unitaire (+ fixe) | Prévision driver-based | 04 |
| 5 · 0,01 % à 1 000 % | Budget Azure : notifications (et e-mails) max · plage de seuil | 04, 06 |
| 24 h · ~1 h | Budget Azure : cycle d'évaluation · envoi de l'e-mail | 04, 05, 06 |
| 3 fois par jour | Mises à jour d'AWS Budgets (8 à 12 h d'écart) | 04 |
| 4 seuils, 1 000 budgets | Budgets Databricks : seuils mensuels, max par compte | 04, 06 |
| 90 jours · 1 an | Prévision Azure : historique recommandé · horizon max | 04 |
| 80 % | Intervalle de prédiction d'AWS Cost Explorer | 04 |
| 3 mois (1 mois en MG) | Plage max en granularité quotidienne dans Cost Analysis | 04 |
| 1 à 3 jours | Trial run (exemple du Framework) | 04 |
| 5 gratuits puis 2 $ | Bill estimates AWS par mois ; workload estimates gratuits | 04 |
| ~5 $/mois | Valeur par défaut Infracost par coût d'usage | 04 |
| 87,66 | COIN de l'exemple officiel : ~12 % d'opportunités (100 = rien à optimiser) | 04 |
| Proche de 1 ou moins | Data Value Density : la plateforme coûte autant ou plus qu'elle ne rapporte | 04 |
| CPI > 1 | Mieux que le plan | 04 |
| ~1 mois / 2 jours | Cost Visibility Delay en Crawl / exemple Run (AWS) | 04 |
| **Automatisation et gouvernance** | | |
| 24 h · ~5 min · ~15 min | Azure Policy : cycle de réévaluation complet · application d'une assignation · résultat de conformité d'une ressource créée | 05 |
| 1 | Contrainte par organization policy GCP | 05 |
| 6 | Tags max vérifiés par la règle AWS Config `required-tags` | 05 |
| 6.22.0 | Version minimale du provider Terraform AWS pour les *required tag keys* | 05 |
| 60 jours | Historique des AWS Budgets actions dans la console | 05 |
| Oct. 2024 · sept. 2022 | OpenCost · Cloud Custodian passent CNCF **Incubating** | 05 |
| FPR | Faux positifs ÷ violations signalées (ex. 30 / 200 = 15 %) | 05 |
| ROI | (bénéfices − coût) ÷ coût (ex. (330 − 160) / 160 ≈ 106 %) | 05 |
| **Databricks (hors examen)** | | |
| ~12 h | Délai habituel des lignes `ORIGINAL` de `system.billing.usage` | 06 |
| 395 j | Rétention de `attributed_cost` et de la plupart des tables système non billing | 06 |
| 01/01/2026 | Début des données de `system.billing.cost` (Beta) | 06 |
| 4 et 80 DBU/h | SQL Serverless 2X-Small et X-Large (défaut) | 06 |
| 10 / 5 / 1 min | Auto stop SQL serverless : défaut, minimum UI, minimum API | 06 |
| 45 / 10 min | Auto stop SQL pro et classic : défaut, minimum | 06 |
| 10 requêtes | Concurrence prévue par cluster de warehouse | 06 |
| 10 à 43 200 min | Plage d'auto-termination d'un cluster (`0` = jamais ; 43 200 min = 30 jours) | 06 |
| 2× / 3× | Multiplicateurs Data Quality Monitoring / Data Classification | 06 |
| 4 à 6 min | Démarrage d'un serverless job en mode `STANDARD` | 06 |
| DBR 9.1 LTS | Photon activé par défaut sur le classic à partir de cette version | 06 |
| 120 $/mois | FinOps hub avec Data Explorer, + 10 $ par million de dollars suivi (300 $ avec Fabric F2) | 06 |

## Retraits et renommages

Table unique : les autres fichiers transverses y renvoient.

| Élément | Changement | Date | Topic |
|---|---|---|---|
| FOCUS `ProviderName` | Remplacé par `ServiceProviderName` (+ `HostProviderName`) | FOCUS 1.3 | 01 |
| AWS CUR legacy | Remplacé par **Data Exports** (CUR 2.0, FOCUS 1.0 et 1.2) ; le « jusqu'à 3 / jour » était propre au CUR legacy | — | 01 |
| AWS EDP | Renommé **AWS Private Pricing** (souvent appelé PPA) | — | 03 |
| Google preemptible VMs | Remplacées par les **Spot VMs** | — | 03 |
| Échange des reservations Azure | Achats postérieurs **non échangeables** si le service est couvert par les savings plans | 1er février 2027 | 03, 06 |
| AWS Customer Carbon Footprint Tool | Déprécié au profit de l'AWS Sustainability console | 30 juin 2026 | 02 |
| Azure Emissions Impact Dashboard | Retiré (Carbon optimization le remplace ; exporter l'historique avant) | 31 mars 2027 | 02, 06 |
| Databricks *budget policy* / `budget_policy_id` | Devenus **serverless usage policy** / `usage_policy_id` | — | 06 |
| Infracost `breakdown`, `diff`, `comment` | Absents de la référence CLI actuelle (`scan`, `price`…) : CLI historique | — | 04, 05 |
| Azure Functions Linux Consumption | Retiré, migrer vers Flex Consumption | 30 septembre 2028 | 02 |
| IP publique Azure SKU Basic | Retiré | 30 septembre 2025 | 02 |
| Standard HDD comme disque OS (Azure) | Retiré | 8 septembre 2028 | 02 |
| VPA mode `Auto` | Déprécié (alias de `Recreate`) | VPA 1.4.0 | 02 |

## Jour J

- 50 QCM, ~60 min, barre 75 % (38/50) : **~1 min par question**. Non surveillé, mais pas le temps de chercher.
- Questions « Choose two » : les deux bonnes réponses sont nécessaires.
- Doute entre deux réponses : prendre celle qui est **collaborative, progressive, fondée sur les données et neutre vis-à-vis des fournisseurs**.
