# Fiche de synthèse — FinOps Certified Engineer (à relire à J-2)

> Le condensé des 6 [fiches topics](README.md#fiches-par-topic), à relire avec ta fiche d'erreurs ([suivi.md](suivi.md)).
> L'examen est **en anglais** et **neutre vis-à-vis des fournisseurs** : on répond avec les concepts (*commitment-based discount*, *policy as code*), pas avec les noms de produits (Advisor, savings plan, cluster policy).
> Les bases du Framework (principes, personas, phases, maturité, 22 capabilities) sont dans la [fiche de synthèse FOCP](../03-finops-practitioner/fiche-synthese.md) : à relire une fois en diagonale.

## 1. Les 5 réflexes qui font gagner des points

1. **Valeur avant coût** : la bonne réponse respecte les exigences (SLA, performance, conformité, délai) **au moindre coût**. La moins chère n'est pas forcément la bonne.
2. **Usage avant tarif, mais sans attendre** : rightsizer puis engager la base qui restera ; « tout attendre » est aussi une mauvaise réponse.
3. **Progressif et réversible** : audit → warn → deny ; dry-run, notification, délai de grâce, hors-prod d'abord. L'automatisation la plus agressive n'est jamais la bonne réponse.
4. **L'ingénierie décide de son usage, le central achète** : l'engineer fournit données et prévisions, Procurement signe, Finance suit le budget.
5. **Comparer des coûts unitaires et des tendances**, pas des totaux.

## 2. Thèmes officiels → l'essentiel

| Thème officiel | À retenir | Fiche |
|---|---|---|
| **Cloud Journey for Organizations** | Les besoins évoluent avec l'adoption : un compte et la console au début, puis exports, allocation et engagements, puis données normalisées multi-fournisseurs et automatisation (synthèse, contenu du cours non lu) | [01](topics/01-comprendre-couts-allocation.md) |
| **Data** | Exports détaillés horaires au grain ressource, chargés dans un store central ; remplacer la partition du mois, pas l'ajouter ; contrôles qualité (total = facture) | [01](topics/01-comprendre-couts-allocation.md) |
| **FOCUS** | Spécification ouverte (pas un outil) qui normalise les données de coût cloud, SaaS et autres ; v1.5 ratifiée le 3 déc. 2026 | [01](topics/01-comprendre-couts-allocation.md) |
| **The Iron Triangle** | Coût, vitesse, qualité : on en choisit deux. Un arbitrage **conscient, documenté et réexaminé** est légitime | [02](topics/02-optimisation-usage.md) |
| **Optimizations** | Usage (rightsizing, extinction, orphelins, stockage, architecture) puis tarif (engagements, spot, licences) | [02](topics/02-optimisation-usage.md), [03](topics/03-optimisation-tarif.md) |
| **Sustainability** | Réduire l'usage d'abord, puis décaler dans le temps ou l'espace ; les émissions du fournisseur sont ton scope 3 | [02](topics/02-optimisation-usage.md) |
| **Partnerships** | Fournisseurs cloud, éditeurs d'outils, MSP, Procurement, Finance : propriété claire, données partagées | [03](topics/03-optimisation-tarif.md) |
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
- **ESR, deux formules** : Framework = 1 − (dépense réelle ÷ équivalent on-demand) ; cas d'usage FOCUS = (ContractedCost − EffectiveCost) ÷ ContractedCost.
- Réalité des fournisseurs (déc. 2026) : AWS livre FOCUS 1.0 et 1.2, Azure un dataset 1.2-preview, GCP une preview.

**Allocation**
- « **Hiérarchie = squelette, tags = détail, proxy = partagé** » ; tagué ne veut pas dire alloué (un cluster partagé reste à répartir).
- Tags imposés au provisioning (IaC, CI, policy) : « **Deny le parent, Modify l'enfant, Remédier l'existant** ».
- Un tag ajouté aujourd'hui ne recolore pas l'historique (sauf backfill ou héritage proposés par le fournisseur).
- **Kubernetes** : allouer sur **max(request, usage)**, traiter l'**idle** explicitement (au prorata ou en coût de plateforme).
- **Egress** : « Entrer gratuit, sortir payant, traverser coûte » ; inter-zones facturé sur AWS et GCP, gratuit sur Azure depuis 2024 ; NAT Gateway = Go traité payant ; premier levier : rapprocher le calcul de la donnée.
- **Anomalie ≠ budget** : « Budget = enveloppe, anomalie = surprise ». Une anomalie peut être légitime : on ajuste l'attendu et on documente.

## 4. Optimisation de l'usage

| Levier | Règle |
|---|---|
| Rightsizing | Sur **p95 CPU / p99 mémoire**, sur un cycle métier complet, jamais la moyenne ; la mémoire demande un agent |
| Extinction | Dev en heures ouvrées = 60 h sur 168, soit ~64 % de compute économisé ; *Stopped* ≠ *deallocated* |
| Orphelins | « Détecter, prévenir, attendre, supprimer » : trouver le propriétaire, notifier, délai de grâce, puis automatiser |
| Stockage | Tiers froids = stockage moins cher mais lecture plus chère, durées minimales 30 / 90 / 180 j, archive hors ligne |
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
- **SCI = ((E × I) + M) par R** (ISO/IEC 21031:2024) : un taux par unité fonctionnelle ; les crédits carbone ne le font pas baisser.
- Scopes 1 et 2 du fournisseur = **scope 3** du client.

## 5. Optimisation du tarif

| Indicateur | Formule | Piège |
|---|---|---|
| **Coverage** | usage éligible couvert ÷ usage éligible total (en équivalent on-demand) | Pas le total de la dépense au dénominateur |
| **Utilization** | engagement consommé ÷ engagement acheté | L'usage au-delà de l'engagement ne la fait pas dépasser 100 % |
| **ESR** | 1 − dépense réelle ÷ équivalent on-demand | Inclut les engagements inutilisés ; ESR < remise affichée |
| **Utilisation de rentabilité** | 1 − remise (30 % de remise → 70 %) | La remise affichée est un maximum |
| **Break-even** | durée × (1 − d) ÷ U | Repères 80 % / < 9 mois / > 10 % |

- « **Coupon, pas ressource** » : un engagement couvre de l'usage ; le coupon vide est payé.
- Engager sur le **plancher stable** de la courbe horaire, pas sur la moyenne. Une tranche marginale ne vaut que si l'usage la dépasse plus de (1 − d) du temps.
- **Resource-based avant spend-based** (« R avant S ») ; acheter **en escalier** (expirations régulières, jamais de falaise).
- Un spend-based est exprimé en $ remisés : 7 $/h à 30 % couvrent 10 $/h on-demand.
- Répartition des remises : proportionnelle = même ESR pour tous (équitable) ; « le bénéfice suit l'usage » = plus lisible mais inégal.
- Spot : jamais pour une base stateful critique ni pour un driver Spark.
- Les engagements compute ne couvrent pas les **licences** (BYOL / Hybrid Benefit).
- **Remise négociée** (commit d'entreprise) : engagement de dépense globale, risque de **shortfall** ; négociée par Procurement à partir des prévisions de l'ingénierie.
- Le fournisseur est un **partenaire**, pas un arbitre neutre : ses recommandations sont à valider avec tes données et ta roadmap.

## 6. Data-Driven Decision Making

- « **Total monte, unitaire baisse = on gagne** » ; total ↑ et unitaire ↑ = dérive.
- Un bon dénominateur suit le coût, est influençable par l'équipe, mesuré automatiquement, compris et difficile à truquer (« CIMCT »). Diviser par les runs **réussis** et les To **traités**, pas par ce qui a été lancé.
- Unit economics sur **EffectiveCost** amorti, jamais sur BilledCost (pics d'achat).
- « Coût par vCPU » = métrique d'efficacité de ressource, pas métrique unitaire business.
- « **Estimer = explorer, prévoir = s'engager** » (Planning & Estimating ≠ Forecasting). Prévision : historique → rolling + tendance → driver-based (volume prévu × coût unitaire).
- Écarts : (prévu − réel) ÷ prévu ; (budget − réel) ÷ budget. **On divise par la référence**, jamais par le réel.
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

- Maturité : « **Script → nuit → pipeline → en direct** ». Run = appliqué dans le pipeline et au runtime, pas un meilleur dashboard.
- Automatiser complètement ce qui est **réversible, fréquent et petit** ; garder un humain pour l'**irréversible, rare et gros** (achat d'engagement).
- Remédiation sûre : **dry-run, notifier, attendre, agir, tracer** ; chemin d'exception daté et revu.
- « **Budget alerte, action group agit** » : un budget seul n'arrête rien.
- Gouverner au plus haut scope pertinent (organisation, OU, management group, folder) ; CI = tôt, runtime = filet (les deux sont nécessaires).
- « **Warn pour mesurer, fail pour le clair, gate pour le gros** » ; un guardrail est une route pavée, un gate une barrière.
- Outils : OpenCost (K8s), Cloud Custodian (règles YAML), Infracost (coût en PR). Construire ou acheter : critères documentés, standards ouverts (FOCUS), clauses de sortie.
- Trop d'alertes non routées = **alert fatigue** : router vers le propriétaire, regrouper, prioriser.

## 8. Les calculs types (refaits dans l'examen blanc)

| Calcul | Exemple | Résultat |
|---|---|---|
| Rightsizing p95 | 16 vCPU à 30 % = 4,8 vCPU ; cible ≤ 70 % | 8 vCPU (60 %) |
| Coverage | 70 k couverts sur 100 k éligibles (120 k au total) | 70 % |
| Coût unitaire | 45 k / 1 500 To → 54 k / 2 000 To | 30 → 27 $/To (−10 %) |
| Utilization | 32 850 $ consommés sur 50 $/h × 730 h | 90 %, 3 650 $ perdus |
| ESR | 150 k payés pour 200 k on-demand | 25 % |
| K8s avec idle redistribué | 25 vCPU sur 80 vCPU demandés, cluster 12 k$ | 3 750 $ |
| Break-even utilisation | engagement à 60 % du tarif, payé toutes les heures | 60 % des heures |
| Bascule serverless / provisionné | 1 500 $ fixe vs 0,20 $ / 1 000 req | 7,5 M req/mois |

## 9. Jour J

- 50 QCM, ~60 min, barre 75 % (38/50) : **~1 min par question**. Non surveillé, mais pas le temps de chercher.
- Questions « Choose two » : les deux bonnes réponses sont nécessaires.
- Doute entre deux réponses : prendre celle qui est **collaborative, progressive, fondée sur les données et neutre vis-à-vis des fournisseurs**.
