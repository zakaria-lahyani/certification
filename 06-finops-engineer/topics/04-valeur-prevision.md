# Valeur, estimation et prévision
> FinOps Certified Engineer · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Unit economics](04-valeur-prevision/01-unit-economics.md) — coût sur unité, formules du Framework, bon dénominateur, jointure coût × télémétrie, `EffectiveCost` amorti, tendance par scope
- [KPIs d'ingénierie](04-valeur-prevision/02-kpis-ingenierie.md) — % conforme tags, Computational Waste, Pipeline Jobs Waste, idle, couverture et ESR, COIN, Cost Visibility Delay, KPIs IA, calculs pas à pas
- [Shift left](04-valeur-prevision/03-shift-left.md) — Planning & Estimating, techniques et calculateurs, cost model WAF, diff de coût IaC en PR (Infracost), trial run, estimé vs réel
- [Prévision](04-valeur-prevision/04-prevision.md) — historique, rolling et trend, driver-based, changements prévus, saisonnalité, Forecast Accuracy et Drift, décomposition volume / coût unitaire
- [Budgets et dashboards](04-valeur-prevision/05-budgets-dashboards.md) — alertes réel et prévu (Azure, AWS), budget en Bicep, propriétaire et délai, marge de retard, dashboard quotidien par ressource, showback actionnable
- [Décider](04-valeur-prevision/06-decider.md) — seuils de valeur, analyse marginale, expériences coût/perf, run rate reduction vs savings vs avoidance, benchmark normalisé, decision record

## Ce qu'il faut maîtriser

**Topic officiel du cours FCE : *Data-Driven Decision Making*.** Capabilities du Framework mobilisées (domaine *Quantify Business Value*) : **Unit Economics**, **Planning & Estimating**, **Forecasting**, **Budgeting**, **KPIs & Benchmarking**.
Le fil rouge : relier chaque euro dépensé à de la **valeur**, chiffrer **avant** de construire, et donner à l'ingénieur un signal **qu'il peut actionner**.
Les définitions de base (chaîne Estimer → Prévoir → Budgéter, holdback, escalade, seuils 20/15/12) sont dans la fiche FOCP [Quantify Business Value](../../03-finops-practitioner/topics/04-quantify-business-value.md) : ici, la vue **technique** de l'ingénieur.

### 1. Unit economics côté ingénierie

**Unit metric = coût (numérateur) ÷ unité d'usage ou de valeur (dénominateur), sur la même période et le même périmètre.**

| Famille (Framework) | Exemples officiels | Exemples data platform | Pour qui |
|---|---|---|---|
| **Resource efficiency** | Coût par Go stocké ou transféré, par vCPU, par siège utilisé, par token | Coût par DBU, par To scanné, par heure de cluster | Ingénierie (maîtrise directe) |
| **Business unit metric** | Coût par tenant, par transaction, *cost to serve*, coût par dossier résolu | Coût par client servi, par rapport livré, par modèle entraîné | Produit, Leadership (signe de maturité) |

**Numérateur** : coût **effectif** (amorti, remises incluses : `EffectiveCost` en FOCUS), sinon les achats d'engagement créent des pics et les remises faussent la comparaison. En maturité Walk/Run : **fully loaded** (coûts partagés réseau, plateforme, support, licences) selon des règles d'allocation fixées par la Finance.

#### Choisir le dénominateur

Critères d'un bon dénominateur : (1) **corrélé** au coût (quand il double, le coût devrait bouger), (2) **influençable** par l'équipe qui reçoit la métrique, (3) **mesuré automatiquement** à la même granularité que le coût, (4) **compris** par le métier, (5) **difficile à truquer** (pas d'unité qu'on gonfle sans valeur).

| Contexte | Bon dénominateur | Mauvais dénominateur | Pourquoi |
|---|---|---|---|
| Pipeline d'ingestion | To traités (ou lignes valides) | Nombre de runs | Un run peut traiter 1 Go ou 1 To : le coût par run monte mécaniquement si on regroupe les runs |
| Orchestration de jobs | Runs **réussis** | Runs lancés | Compter les échecs flatte le coût unitaire et cache le gaspillage |
| API / microservice | Requêtes servies, transactions | Nombre de pods | Le pod est une ressource (numérateur), pas une unité de valeur |
| SaaS B2B | Client ou tenant actif | Clients inscrits | Les inactifs diluent le coût |
| Entrepôt BI | Requêtes ou utilisateurs actifs | Nombre de tables | Pas corrélé à la consommation |
| Plateforme entière | Business driver (commandes, transactions) | Nombre d'employés | Hors du contrôle de l'ingénierie, pas corrélé à l'usage |
| IA générative | Coût par inférence, puis par résultat (cas résolu) | Coût par GPU | Le Framework recommande de partir du token vers le résultat |

**IA : coût complet et coût par résultat.** Le paper *Total Cost of AI (TCA)* calcule ce que coûte un produit enrichi par l'IA : consommation directe (tokens, engagements, sièges) + infrastructure partagée + travail des équipes plateforme + capacités partagées + **gaspillage idle et engagé**, puis rapporte ce coût à la valeur (coût par résultat, ROI). Conseils : commencer par **un produit**, mesurer là où la valeur est revendiquée, sécuriser tôt les métadonnées d'allocation (logs de passerelle, clé d'API par produit), inclure le travail humain. Détails techniques : fiche 02 § 14.

**Coût moyen vs marginal** : le glossaire définit le *unit cost* comme le coût d'une unité **incrémentale** (coût marginal). Une partie des coûts est fixe (cluster toujours allumé, licences) : le coût moyen baisse avec le volume même sans optimisation. Pour décider d'ajouter un client ou un flux, raisonner en **marginal**.

#### Joindre coût et télémétrie

Le coût vient de l'export de facturation (FOCUS, Cost Management, `system.billing.usage`) ; le dénominateur vient de la télémétrie opérationnelle (logs de jobs, métriques applicatives, tables d'audit). La jointure demande :

| Exigence | Concrètement |
|---|---|
| **Clé commune** | Tag (`team`, `app`, `pipeline`), `ResourceId`, `job_id`, cluster id. Sans tag/ID, pas de jointure → l'allocation (fiche 01) est un **prérequis** |
| **Même grain temporel** | Agréger les deux côtés au jour ou au mois, même **fuseau** (la facturation est souvent en UTC) |
| **Même périmètre** | Mêmes environnements (prod seule ou tout), mêmes coûts partagés |
| **Délai des données** | La facturation arrive avec plusieurs heures de retard, parfois 24–48 h selon le fournisseur (à vérifier par fournisseur) ; la télémétrie est quasi temps réel → comparer des périodes **closes** |
| **Émettre le compteur dès le dev** | Le Framework (Crawl) recommande d'émettre un **compteur d'usage** pendant le développement pour que le dénominateur existe plus tard |

#### Mini-exemple chiffré (un mois)

Pipeline `orders_silver`, octobre : coût effectif 4 200 € (DBU + VM + stockage alloués via le tag `pipeline=orders_silver`), télémétrie : 700 runs dont 650 réussis, 140 To traités.
- Coût par To = 4 200 ÷ 140 = **30 €/To**.
- Coût par run réussi = 4 200 ÷ 650 ≈ **6,46 €**.
- Si les 50 runs échoués ont coûté 300 € : **Pipeline Jobs Waste** = 300 ÷ 4 200 ≈ **7,1 %**.
- Prévision driver-based de novembre : le métier annonce 160 To → 160 × 30 = **4 800 €** (hors économies d'échelle).

**Lecture de tendance** (dans un même scope) :
- Coût total ↑ + coût unitaire ↓ → croissance saine (économies d'échelle).
- Coût total ↑ + coût unitaire ↑ → **dérive** (*runaway cost driver*) à investiguer.
- Coût total stable + coût unitaire ↑ → perte d'efficacité, même sans dépassement de budget.
- Un agrégat plateforme peut **masquer** un pipeline qui dérive : descendre au grain job (voir le lab).

Formules du Framework (à reconnaître) :
- `Cost per API Call = Total API Costs / Number of API Calls`
- `Cost per GB Stored = Cloud Storage Costs / Number of GB stored`
- `Data Value Density = Total Business Revenue or Value Index / Total Data Platform TCO` (≤ 1,0 : la plateforme coûte plus qu'elle ne rapporte)
- `ROI = (Financial Benefits – Costs) / Costs × 100`
- `Time to Breakeven (days) = Total Cost of AI Service / daily Cost of Alternative solution`
- `CPI = Earned Value / Effective Cost`, avec `Earned Value = Budgeted Cost × % Complete` et `% Complete = Expected Unit Economic / Actual Unit Economic × 100` ; CPI > 1 = mieux que le plan.

Maturité : *Crawl* = métriques techniques, coût variable direct, une seule catégorie (souvent le cloud public), estimations « pour 1 000 requêtes » en revue de conception ; *Walk* = métriques construites par les équipes avec le Practitioner, autres catégories, fully loaded et TCO, gouvernance des définitions ; *Run* = chaque scope a ses unit metrics, fully loaded, multi-granularité, avec propriétaire, utilisées pour build vs buy, architecture, placement.

### 2. KPIs d'ingénierie

La KPI Library ne fixe **presque jamais de cible chiffrée** : la cible est fixée par l'organisation et durcit avec la maturité. Les « repères » ci-dessous sont des ordres de grandeur courants, **non officiels**.

| KPI | Formule | Lecture / repère |
|---|---|---|
| **% coûts conformes à la politique de tags** (KPI Library) | Coût effectif des ressources conformes ÷ coût effectif total × 100 | ↑ ; exigence qui durcit avec la maturité |
| **% coûts non alloués / non tagués** (KPI Library) | Coût non attribué (ou non tagué) ÷ coût total | ↓ ; prérequis des unit metrics |
| **Computational Waste Percentage** (KPI Library) | (Unités consommées par les jobs en échec + temps idle + *technical spillage*) ÷ unités totales × 100 | ↓ ; spécifique aux data platforms |
| **Pipeline Jobs Waste** (KPI Library) | Coût des jobs Failed / Error / Cancelled / Timed out ÷ coût total des jobs | ↓ en prod ; « les jobs en échec sont des coûts irrécupérables » |
| **Cost of idle** (pratique) | Coût des heures où la ressource est allouée mais sous un seuil d'utilisation (ex. cluster idle avant auto-termination) | ↓ ; levier : auto-termination, scale-to-zero |
| **% Resource Utilization** (KPI Library) | Ressource utilisée ÷ provisionnée (CPU p95, mémoire) | Trop bas = surdimensionné |
| **COIN** (KPI Library) | `[1 − (Total Savings Opportunity / Total Cost)] × 100` | 0–100, ↑ ; 87,66 ≈ 12 % de gaspillage identifié |
| **Commitment coverage** | KPI Library : `Compute Cost after Commitment Discount / On-Demand Compute Cost` (compute hors Spot, mois précédent, formule telle que publiée). Définition usuelle : dépense éligible couverte ÷ dépense éligible | Équilibre avec l'**utilisation** ; jamais avant d'avoir optimisé l'usage |
| **Effective Savings Rate** (KPI Library) | `1 − (Actual Spend with Discounts / Equivalent Spend at On Demand Rate)` ou (économies − coût pour les obtenir) ÷ équivalent on-demand | ↑ ; mesure le résultat réel des remises |
| **Tendance du coût unitaire** | (Coût unitaire M − M-1) ÷ M-1 | ↓ ou stable à volume croissant |
| **Cost per deployment** (pratique, pas dans la KPI Library) | Coût CI/CD + environnements éphémères ÷ nombre de déploiements | Surveille le coût de la vélocité |
| **Cost Visibility Delay** (KPI Library) | Délai entre la consommation et la disponibilité de la donnée de coût | ↓ ; conditionne la réactivité des alertes |
| **Forecast Accuracy Rate** | `(Forecast − Actual) ÷ Forecast` | Seuil défini par l'organisation |
| **% Variance Budget vs Actual** | `(Budget − Actual) ÷ Budget` | Négatif = défavorable |
| **Délai de remédiation** (pratique) | Date d'action − date de détection d'une recommandation | ↓ |
| **Cost per successful outcome** (IA, paper *AI FinOps Overview*) | Coût total de **tous** les runs ÷ runs qui atteignent le niveau de qualité | ↓ ; métrique de tête pour l'IA, à reporter en distribution (médiane, p95) |
| **Cache hit rate** (IA) | Lectures du cache ÷ (lectures cache + écritures cache + entrées non cachées) | ↑ ; dépend de la structure des prompts |
| **Model fit** (IA) | Part des requêtes envoyées à un modèle plus puissant que nécessaire | ↓ ; levier : routage vers des modèles plus petits |
| **SaaS Unit Cost** (Licensing & SaaS) | Coût SaaS total ÷ unités consommées | ↓ ; voir fiche 02 § 11 |

Un bon KPI ingénieur est **actionnable par l'équipe** qui le reçoit, au bon grain (ressource, job), avec une **tendance** et un **propriétaire**.

### 3. Estimer avant de déployer (shift-left)

**Planning & Estimating** = estimer le coût **et la valeur** (et les opportunités d'automatisation, de durabilité, d'optimisation) d'un workload **avant** qu'il n'existe ; mené par **Engineering** avec le soutien du FinOps. Le Framework attend des ingénieurs qu'ils **estiment l'impact coût des changements de code et de configuration**. *Shift Left FinOps* = déplacer les décisions de coût plus tôt dans le cycle de vie produit et ingénierie.

Techniques du Framework : **calculateurs** (bons pour substituer un service, moins pour un environnement entier) · calculateurs **carbone** · comparaison avec une **application similaire** · **extrapolation** des coûts passés (bien pour un changement isolé dans un gros système) · **phasage** des environnements · **trial run** (créer l'environnement en IaC quelques jours, mesurer, détruire ; très réaliste, teste aussi les scripts ; financé par la R&D ou un budget existant).

#### Où se place chaque contrôle dans le SDLC

| Étape | Contrôle coût | Outil / artefact | Qui |
|---|---|---|---|
| Idéation, priorisation | Estimation grossière en fourchette, unit cost cible, *affordability* | Calculateur public, comparaison avec un système similaire | Product + Engineering |
| Conception, revue d'architecture | **Cost model** (coût initial, run rate, coûts récurrents) ; options comparées ; decision record | Azure WAF CO:02, AWS Well-Architected Cost pillar, calculateurs | Architecte, FinOps |
| PoC / trial run | Valider les **compteurs de facturation** des gros postes (WAF CO:06) | Environnement éphémère en IaC, export de coût | Engineering |
| Code (IDE) | Prix des ressources pendant l'écriture de l'IaC | Extension IDE Infracost, `infracost price` | Développeur |
| **Pull request / CI** | **Diff de coût** commenté dans la PR ; politiques (tags, SKU interdits) ; seuil d'approbation si +X €/mois | Infracost en CI (GitHub Actions, Azure DevOps, GitLab), policy as code | Reviewer, plateforme |
| Release gate, déploiement | Tags obligatoires, budget créé avec la ressource, limites | Azure Policy, budgets en IaC (fiche 05) | Plateforme |
| Run | Budgets *actual* et *forecasted*, anomalies, unit cost au quotidien | Cost Management, dashboards | Équipe propriétaire |
| Feedback | **Estimé vs réel**, recalibrage du modèle, CPI | Registre d'estimations | FinOps + Engineering |

Bonnes pratiques :
- Donner une **fourchette** et un **niveau de confiance**, pas un chiffre unique (Run).
- Inclure : tarifs réels (remises), coûts partagés et support, **egress**, licences, environnements hors prod, objectifs carbone.
- Crawl : estimation ponctuelle isolée ; Walk : modèle commun **par gate** mais refait à chaque gate ; Run : la **même estimation suit la décision** de gate en gate, puis est comparée au réel.

#### Limites de l'estimation sur l'IaC
- Elle voit les **ressources déclarées**, pas l'**usage** : egress, transactions de stockage, DBU consommés, requêtes serverless exigent des hypothèses d'usage (Infracost : fichier ou valeurs d'usage).
- Elle part des **prix publics** par défaut, pas forcément des remises négociées.
- Elle ignore ce qui n'est pas en IaC (création manuelle, coûts SaaS, Marketplace).
- Elle ne dit rien de la **valeur** : un +500 €/mois peut être le bon choix.

#### Calculateurs fournisseurs
- **Azure Pricing Calculator** : prix publics par service et région, estimation exportable et partageable ; **TCO Calculator** pour comparer on-prem vs Azure.
- **AWS Pricing Calculator** : version publique + version **dans la console** (GA mai 2025) avec *workload estimates* (types de tarifs : avant remises, après remises, après remises et engagements ; gratuits) et *bill estimates* (repartent de la facture consolidée du mois précédent avec les Savings Plans et RI existants ; 5 gratuits par mois puis 2 $ l'unité).

### 4. Prévoir à partir des drivers d'usage

La prévision = modèle de la dépense future d'un scope, à partir des estimations, de l'historique et des **changements prévus** ; elle sert de **base au budget**.

| Méthode | Principe | Maturité (Framework) |
|---|---|---|
| **Historique** | Prolonger la dépense passée, manuellement | Crawl |
| **Trend-based** | Tendance (régression, moyenne mobile) ; ajouter la **saisonnalité** (fins de mois, soldes, clôtures) quand elle existe | Walk |
| **Rolling** | Re-prévision à cadence régulière sur une fenêtre glissante | Walk |
| **Driver-based** | `Coût = volume du driver prévu × coût unitaire attendu` (+ part fixe) | Run, **combiné** avec rolling et trend |

- **Driver-based = unit economics à l'envers** : sans unit metric fiable, pas de prévision driver-based.
- Intégrer les **changements prévus** : lancements, migrations, optimisations (Run), achats et **expirations** d'engagements (Walk).
- Données **amorties et ajustées des remises** (Run).
- La saisonnalité n'est pas citée sur la page Forecasting actuelle ; c'est une bonne pratique statistique (et l'ancienne page la mentionnait).

KPIs :
- **Forecast Accuracy Rate (Spend)** = `(Forecast − Actual) ÷ Forecast` ; variantes **Usage** et **Carbon**. Négatif = réel **au-dessus** de la prévision. On compare la valeur absolue au seuil.
- **Forecast Drift Rate** = `(Nouvelle prévision − Prévision précédente) ÷ Prévision précédente` : stabilité du modèle (changements de priorités, rightsizing, engagements).
- **Chaque organisation définit son écart acceptable** (page Forecasting actuelle) ; alerter quand il est dépassé.
- Prévoir l'**usage** (To, requêtes) puis le valoriser permet de séparer l'erreur de volume de l'erreur de prix.

### 5. Budgets et alertes comme boucle de feedback ingénieur

- Le budget fixe l'**enveloppe** (engagement de financement) ; la prévision dit si on va la tenir.
- Alerte sur le **réel** (déjà dépensé) et sur le **prévu** (on va dépasser) : sur Azure, `thresholdType` *Actual* ou *Forecasted* dans la notification du budget.
- Un budget = **par équipe, par environnement, par scope**, créé **en IaC avec la ressource** (fiche 05), routé vers **l'équipe propriétaire** (action group, e-mail, chat), avec un propriétaire et un délai de réponse par seuil (Budgeting Run).
- Prévoir une **marge** pour le délai des données de facturation : en Run, les seuils déclenchent alerte, gate d'approbation ou *throttle* **avant** le dépassement.
- Sur Azure, un budget **ne coupe rien** seul : il notifie et peut déclencher un action group (runbook, fonction). Sur AWS, les **Budgets actions** peuvent appliquer une politique IAM/SCP ou arrêter des instances EC2/RDS ; la réponse vendor-neutral reste « le budget est un **signal** ; l'arrêt est une automatisation explicite ».
- Variance : `(Budget − Actual) ÷ Budget` ; budget vs prévision : `(Budget − Forecast) ÷ Budget`.

### 6. Dashboards et showback pour ingénieurs

| Besoin de l'ingénieur | Traduction | Anti-pattern |
|---|---|---|
| **Grain fin** | Ressource, job, cluster, environnement | Total par BU ou centre de coût |
| **Fraîcheur** | Quotidien au minimum ; télémétrie d'usage pour le quasi temps réel | Rapport mensuel après facture |
| **Actionnable** | Propriétaire, recommandation, impact en €/mois, lien vers la ressource | Liste de coûts sans action |
| **Contexte** | Coût unitaire à côté des métriques de perf (latence, durée de job) | Coût isolé de la valeur |
| **Dans ses outils** | PR, IDE, chat, Grafana/notebook, ticket | Portail finance séparé |
| **Tendance + anomalies** | Courbe, delta vs semaine précédente, alerte | Chiffre instantané |

- **Showback** = montrer le coût aux équipes sans le facturer ; **chargeback** = imputer le coût à leur budget. Showback d'abord pour bâtir la confiance dans les données.
- KPI associé : **Cost Visibility Delay** (plus il est court, plus l'ingénieur peut corriger tôt).

### 7. Décider avec les données

- **Seuils de valeur** : fixer une cible par scope (ex. coût par To ≤ 35 €, coût par client ≤ 20 % du revenu par client) ; au-delà, revue ou arbitrage. Analyse marginale : tant que le revenu marginal > coût marginal, croître est rentable.
- **Expériences coût vs performance** : faire varier une seule variable (taille de cluster, SKU, Photon, tier de stockage), mesurer **coût par unité** *et* métrique de service (durée, latence p95), choisir la config **la moins chère qui respecte le SLA/SLO** (*Iron Triangle* : coût, vitesse, qualité).
- **Coût d'une feature (A/B)** : feature flag + tag dédié ; comparer coût par utilisateur de la variante vs gain (conversion, rétention). Une feature qui coûte plus mais rapporte plus peut être la bonne décision.
- Pas de sacrifice d'un **SLA** pour une économie ; la bonne réponse maximise la **valeur**, pas la baisse brute.

### 8. Reporter : savings vs run-rate reduction vs avoidance

| Terme | Définition (Framework / glossaire) | Exemple ingénieur |
|---|---|---|
| **Run rate reduction** (souvent appelée *savings*) | Baisse de la dépense **existante** suite à une action directe | Rightsizing d'un cluster : 20 k€ → 14 k€/mois |
| **Savings** (sens strict du glossaire) | Dépense **inférieure au budget** fixé par la Finance | Fin de trimestre sous budget |
| **Cost avoidance** | Dépense **future évitée**, pas une baisse du run rate | Diff Infracost en PR : design corrigé de +2 000 € à +500 €/mois avant merge → 1 500 €/mois évités |

- Tenir **séparés** avoidance, savings et cost reduction ; ne **jamais** les additionner sans le dire.
- Une avoidance crédible exige : **baseline contrefactuelle documentée avant l'action** (Walk), hypothèses de demande stables, preuve de l'intervention, horizon de temps, **validation après coup** (Run).
- KPI : *Anomaly-Detected Cost Avoidance* (anomalie corrigée avant qu'elle ne coûte).

### 9. Benchmarker les équipes

- Interne : comparer des **unit metrics normalisées** et des **tendances**, pas des totaux (une équipe plus grosse dépense plus). Walk : mécanismes cohérents de comparaison entre équipes ; Run : programmes d'**incitation et de reconnaissance**.
- **Gamification** (Framework : optionnelle, pour encourager les bons comportements) : leaderboards, badges, « waste hunter du mois ». Les mots *leaderboard* et *scorecard* ne sont pas sur la page ; c'est de la pratique.
- Risques : métrique truquée (loi de Goodhart), comparaison de scopes non comparables, humiliation publique. Conditions : KPIs clairement définis, données exactes, objectifs transparents, leadership qui soutient.
- Externe : protéger prix et usage, données agrégées, canaux encadrés (State of FinOps, communauté).

### 10. Decision record avec le coût

Garder la trace de **pourquoi** une option a été choisie, avec ses chiffres, pour pouvoir comparer au réel. Modèle (ADR enrichi) :

```markdown
# DR-042 — Ingestion orders : streaming vs batch horaire
- Statut : accepté · Date : 2026-12-20 · Propriétaire : équipe data-ingest
- Contexte : volume prévu 160 To/mois (+15 %/trim.), SLO fraîcheur < 2 h
- Options :
  | Option | Coût estimé €/mois (fourchette, confiance) | Coût unitaire | Perf / risque |
  |---|---|---|---|
  | A. Streaming continu | 9 000–11 000 (moyenne) | ~62 €/To | fraîcheur 5 min |
  | B. Batch horaire job compute | 4 500–5 500 (haute) | ~31 €/To | fraîcheur 1 h |
- Décision : B, respecte le SLO au coût unitaire le plus bas
- Hypothèses : prix publics − remise 15 %, 24 runs/jour, auto-termination 10 min
- Avoidance revendiquée : baseline A (10 000 €) − B (5 000 €), à valider à M+3
- Métriques de suivi : coût par To, Pipeline Jobs Waste, fraîcheur p95
- Revue : M+3 (estimé vs réel, CPI) ; réouvrir si fraîcheur < 15 min exigée
```

## Mind map
```mermaid
mindmap
  root((Data-Driven Decision Making))
    Unit economics
      Coût sur unité
      Bon dénominateur
      Jointure coût télémétrie
      Coût effectif amorti
      Tendance par scope
    KPIs ingénierie
      Pourcentage conforme tags
      Waste et idle
      Pipeline Jobs Waste
      Couverture engagements
      COIN
    Shift left
      Calculateurs
      Revue architecture
      Diff IaC en PR
      Trial run mesuré
      Estimé contre réel
    Prévision
      Historique en Crawl
      Rolling et trend
      Driver based en Run
      Saisonnalité
      Accuracy et drift
    Budgets et dashboards
      Alertes réel et prévu
      Owner et délai
      Vue ressource quotidienne
      Showback actionnable
    Décider
      Seuil de valeur
      Expériences coût perf
      Savings contre avoidance
      Benchmark normalisé
      Decision record
```

## Cheat codes
- **« Total monte, unitaire baisse = on gagne »** ; total ↑ + unitaire ↑ = dérive.
- **« Dénominateur CIMCT »** : Corrélé, Influençable, Mesuré automatiquement, Compris, difficile à Truquer.
- **« Runs réussis, To traités »** : on divise par ce qui a produit de la valeur, pas par ce qui a été lancé.
- **« Effectif ou faux »** : unit economics sur `EffectiveCost` amorti, fully loaded en Walk/Run.
- **« Pas de tag, pas de jointure »** : l'allocation précède les unit metrics.
- **« Estimer = explorer, prévoir = s'engager »** : Planning & Estimating vs Forecasting.
- **« Histo → Rolling + Trend → + Driver »** : prévision en Crawl, Walk, Run.
- **« Driver × unitaire »** : prévision driver-based = volume prévu × coût unitaire.
- **« Prévu moins réel sur prévu »** ; budget : **« budget moins réel sur budget »**.
- **« Le diff de coût vit dans la PR »** : shift-left = avant le merge, pas après la facture.
- **« IaC voit les ressources, pas l'usage »** : egress et consommation demandent des hypothèses.
- **« PR évitée = avoidance ; facture qui baisse = run rate »**.
- **« Moins cher qui tient le SLA »** : règle des expériences coût/perf.
- **« Comparer des unitaires, pas des totaux »** pour benchmarker des équipes.

## Pièges d'examen
- Un coût total en hausse n'est pas un problème en soi : regarder le coût unitaire et la valeur.
- Le **coût par run** peut monter alors que l'efficacité s'améliore (runs plus gros) : vérifier que le dénominateur suit vraiment le coût.
- Diviser par les runs **lancés** au lieu des runs **réussis** cache le gaspillage.
- Utiliser le coût **facturé** (BilledCost) pour les unit economics → pics d'achats d'engagement ; prendre l'**EffectiveCost** amorti.
- Joindre un coût en UTC à une télémétrie en heure locale, ou une journée de facturation non close → coût unitaire faux.
- La prévision doit intégrer optimisations, expirations d'engagements et lancements, pas seulement la tendance.
- La page Forecasting actuelle ne fixe pas de pourcentage d'écart : c'est l'organisation qui le définit (20/15/12 = Budgeting).
- Forecast accuracy et budget variance se divisent par la **référence** (prévision, budget), jamais par le réel.
- Shift-left = chiffrer **pendant la conception et la PR**, pas analyser la facture après coup.
- Une estimation Infracost n'est pas une prévision : elle ignore l'usage réel et les remises négociées.
- Un budget n'est pas un garde-fou bloquant (sauf automatisation explicite) : c'est un signal.
- Un dashboard mensuel par BU n'aide pas l'ingénieur : il faut grain ressource, fraîcheur, propriétaire, action.
- Créditer une avoidance sans baseline documentée **avant** l'action = Crawl.
- Leaderboard sur la dépense totale = mauvaise idée ; comparer des unit metrics et des tendances.
- « Coût par vCPU » est une resource efficiency metric, pas une business unit metric.
- IA : le « coût par token » est une métrique d'efficacité de ressource ; la métrique de valeur est le **coût par résultat réussi** (échecs inclus au numérateur), et une moyenne seule cache la variabilité entre runs.

## Lab guidé

**Durée : 60 min · Coût : ~0 €** (aucune ressource déployée ; compte Infracost gratuit ; DuckDB local).

### (a) Infracost : estimer puis comparer un changement de SKU (30 min)

Infracost **ne lit pas Bicep/ARM** (formats listés : Terraform, Terragrunt, CloudFormation, AWS CDK, plan JSON Terraform) → on utilise un mini projet Terraform `azurerm`. Aucune ressource n'est créée : Infracost parse le HCL, **sans identifiants cloud**.

1. **Installer** : `choco install infracost` (ou binaire depuis GitHub Releases), puis `infracost --version`.
2. **S'authentifier** (clé gratuite) : `infracost auth login` (ou l'assistant `infracost setup`).
3. **Créer** `lab-infracost/main.tf` :

```hcl
terraform {
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "~> 4.0" }
  }
}
provider "azurerm" {
  features {}
}

resource "azurerm_resource_group" "rg" {
  name     = "rg-finops-lab"
  location = "westeurope"
}

resource "azurerm_service_plan" "api" {
  name                = "asp-finops-lab"
  resource_group_name = azurerm_resource_group.rg.name
  location            = azurerm_resource_group.rg.location
  os_type             = "Linux"
  sku_name            = "P1v3"
}

resource "azurerm_managed_disk" "data" {
  name                 = "disk-finops-lab"
  resource_group_name  = azurerm_resource_group.rg.name
  location             = azurerm_resource_group.rg.location
  storage_account_type = "Premium_LRS"
  create_option        = "Empty"
  disk_size_gb         = 256
}
```

4. **Estimation initiale** : `infracost scan ./lab-infracost --currency EUR --json > avant.json` puis `infracost inspect ./lab-infracost --summary`. Noter le coût mensuel par ressource et le total.
5. **Changer le SKU** : `sku_name = "B1"` et `storage_account_type = "StandardSSD_LRS"`, puis `infracost scan ./lab-infracost --currency EUR --json > apres.json` et de nouveau `inspect --summary`.
6. **Calculer le diff** : total après − total avant, en €/mois et en %. Dans une PR, l'intégration CI (`infracost ci setup`, GitHub Actions, Azure DevOps) poste ce delta en commentaire.
7. **Variante CLI historique (v0.10)**, encore présente dans beaucoup de tutoriels et de pipelines :
   `infracost breakdown --path . --format json --out-file infracost-base.json` (sur la branche principale) puis `infracost diff --path . --compare-to infracost-base.json` (sur la branche de travail).
8. **Interpréter** : le diff est une **cost avoidance potentielle** si le changement est fait avant le déploiement ; vérifier que B1 tient la charge (pas de slots, moins de vCPU/mémoire) : la décision dépend du SLA, pas du seul prix.

> La CLI a été refondue (Infracost 2.0 : `scan`, `inspect`, `price`) ; les options exactes évoluent vite (à vérifier avec `infracost scan --help`). Bicep : aucun support listé dans la doc au 2026-12-20.

### (b) Requête de coût unitaire : coût par To et par run sur 3 mois (30 min)

Dans DuckDB (`duckdb` en CLI ou `pip install duckdb`) ou un notebook Databricks SQL :

```sql
CREATE TABLE cost AS SELECT * FROM (VALUES
  ('2026-09', 'bronze_ingest',  'SUCCEEDED', 2850.0),
  ('2026-09', 'bronze_ingest',  'FAILED',     150.0),
  ('2026-09', 'gold_aggregates','SUCCEEDED', 1900.0),
  ('2026-09', 'gold_aggregates','FAILED',     100.0),
  ('2026-10', 'bronze_ingest',  'SUCCEEDED', 3300.0),
  ('2026-10', 'bronze_ingest',  'FAILED',     100.0),
  ('2026-10', 'gold_aggregates','SUCCEEDED', 2150.0),
  ('2026-10', 'gold_aggregates','FAILED',     250.0),
  ('2026-11', 'bronze_ingest',  'SUCCEEDED', 3520.0),
  ('2026-11', 'bronze_ingest',  'FAILED',      80.0),
  ('2026-11', 'gold_aggregates','SUCCEEDED', 2800.0),
  ('2026-11', 'gold_aggregates','FAILED',     400.0)
) t(usage_month, job_name, run_status, effective_cost_eur);

CREATE TABLE job_metrics AS SELECT * FROM (VALUES
  ('2026-09', 'bronze_ingest',   570, 30,  95.0),
  ('2026-09', 'gold_aggregates', 300, 10,  40.0),
  ('2026-10', 'bronze_ingest',   600, 20, 120.0),
  ('2026-10', 'gold_aggregates', 300, 25,  42.0),
  ('2026-11', 'bronze_ingest',   610, 16, 128.0),
  ('2026-11', 'gold_aggregates', 300, 40,  43.0)
) t(usage_month, job_name, runs_succeeded, runs_failed, tb_processed);

WITH c AS (
  SELECT usage_month, job_name,
         SUM(effective_cost_eur) AS total_cost,
         SUM(CASE WHEN run_status <> 'SUCCEEDED' THEN effective_cost_eur ELSE 0 END) AS failed_cost
  FROM cost GROUP BY usage_month, job_name
), u AS (
  SELECT c.*, m.runs_succeeded, m.tb_processed,
         ROUND(c.total_cost / m.tb_processed, 2)   AS cost_per_tb,
         ROUND(c.total_cost / m.runs_succeeded, 2) AS cost_per_successful_run,
         ROUND(100 * c.failed_cost / c.total_cost, 2) AS pipeline_jobs_waste_pct
  FROM c JOIN job_metrics m USING (usage_month, job_name)
)
SELECT *,
       ROUND(100 * (cost_per_tb / LAG(cost_per_tb) OVER (PARTITION BY job_name ORDER BY usage_month) - 1), 1)
         AS cost_per_tb_mom_pct
FROM u ORDER BY job_name, usage_month;
```

Puis le même calcul au niveau plateforme : `SELECT usage_month, SUM(total_cost) / SUM(tb_processed) ...` sur les deux jobs.

**Questions** : (1) Quel job dérive ? (2) Pourquoi le coût par run de `bronze_ingest` monte-t-il alors que son coût par To baisse ? (3) Que montre l'agrégat plateforme ? (4) Quelle action et quelle prévision pour décembre si `bronze_ingest` traite 140 To ?

<details><summary>Résultats attendus et interprétation</summary>

| Mois | Job | Coût total | €/To | €/run réussi | Waste % |
|---|---|---|---|---|---|
| 09 | bronze_ingest | 3 000 | 31,58 | 5,26 | 5,00 |
| 10 | bronze_ingest | 3 400 | 28,33 | 5,67 | 2,94 |
| 11 | bronze_ingest | 3 600 | 28,13 | 5,90 | 2,22 |
| 09 | gold_aggregates | 2 000 | 50,00 | 6,67 | 5,00 |
| 10 | gold_aggregates | 2 400 | 57,14 | 8,00 | 10,42 |
| 11 | gold_aggregates | 3 200 | 74,42 | 10,67 | 12,50 |

Colonne `cost_per_tb_mom_pct` : bronze −10,3 % puis −0,7 % ; gold +14,3 % puis +30,2 %. (Requête testée sous DuckDB.)

Plateforme : 09 = 5 000 ÷ 135 = 37,04 €/To ; 10 = 5 800 ÷ 162 = 35,80 €/To ; 11 = 6 800 ÷ 171 = 39,77 €/To.

1. **gold_aggregates dérive** : volume quasi stable (+7,5 %) mais coût +60 %, coût par To +49 %, waste 5 % → 12,5 % : *runaway cost driver* (retries, cluster changé, petits fichiers, jointure qui explose).
2. Chaque run de `bronze_ingest` traite plus de données (0,17 → 0,21 To/run) : le **coût par run** n'est pas le bon dénominateur pour ce job, le **coût par To** l'est (et il baisse : économies d'échelle).
3. L'agrégat ne monte que de ~7 % sur 3 mois : il **masque** la dérive de gold. D'où l'intérêt du grain job pour l'ingénieur.
4. Action : analyser les échecs de gold (Pipeline Jobs Waste), comparer la config avant/après septembre, fixer un seuil (ex. ≤ 55 €/To). Prévision driver-based bronze : 140 × ~28 €/To ≈ **3 940 €**.

**Version Databricks** (esquisse, noms de colonnes à vérifier) : coût = `system.billing.usage` (`usage_metadata.job_id`, `usage_quantity`) joint à `system.billing.list_prices` (`pricing.default`, **prix catalogue**, pas les remises) ; statut des runs = `system.lakeflow.job_run_timeline` (`result_state`) ; To traités = table d'audit du pipeline ou métriques Delta (`DESCRIBE HISTORY` → `operationMetrics`).
</details>

## Questions d'entraînement

**Q1** *(Data-Driven Decision Making)* — A platform team runs a shared data ingestion service. Some batches are tiny, others are several terabytes. Which unit metric best reflects the team's efficiency over time?
- A. Cost per pipeline run started
- B. Cost per terabyte successfully processed
- C. Total monthly cost of the platform
- D. Cost per employee of the data department

<details><summary>Réponse</summary>**B.** Le coût par To traité avec succès est corrélé au coût, influençable par l'équipe et mesurable automatiquement. A : la taille des runs varie énormément, le coût par run bouge sans lien avec l'efficacité, et les runs lancés incluent les échecs. C : un total ne dit rien de l'efficacité ni de la valeur. D : dénominateur hors du contrôle de l'équipe et non corrélé à l'usage.</details>

**Q2** *(Data-Driven Decision Making, calcul)* — A pipeline cost $12,000 in March for 300 TB processed, and $13,500 in April for 375 TB. What happened to the cost per TB?
- A. It increased by 12.5 %
- B. It decreased by 10 %
- C. It decreased by 25 %
- D. It stayed flat

<details><summary>Réponse</summary>**B.** 12 000 ÷ 300 = 40 $/To ; 13 500 ÷ 375 = 36 $/To → (36 − 40) ÷ 40 = −10 %. A : +12,5 % est la hausse du coût total, pas du coût unitaire. C : +25 % est la hausse du volume. D : faux, l'unitaire baisse : croissance efficace.</details>

**Q3** *(Automation)* — An organization wants engineers to see the cost impact of infrastructure changes as early as possible in the delivery workflow. Where should an IaC cost estimate be produced to have the most influence?
- A. In the monthly showback report after the invoice is received
- B. In the pull request, as an automated comment showing the cost difference before merge
- C. In the quarterly budget review with Finance
- D. In an anomaly detection alert after deployment

<details><summary>Réponse</summary>**B.** Le diff de coût dans la PR intervient avant le merge, quand changer coûte le moins : c'est le shift-left. A : après la facture, la dépense a déjà eu lieu. C : trop tard et trop agrégé pour l'ingénieur. D : la détection d'anomalies est utile mais réactive ; elle arrive après le déploiement.</details>

**Q4** *(Data)* — An engineer wants to compute daily cost per API request by joining billing export data with application request logs. Which issue is most likely to produce incorrect unit costs?
- A. Using a consistent resource tag present in both datasets
- B. Joining billing data in UTC with request logs in local time, including a billing day that is not yet complete
- C. Aggregating both datasets at the same daily grain
- D. Limiting both datasets to the production environment

<details><summary>Réponse</summary>**B.** Fuseaux différents et journée de facturation non close (la donnée de coût arrive en retard) décalent numérateur et dénominateur. A, C, D : ce sont justement les bonnes pratiques de jointure (clé commune, même grain, même périmètre).</details>

**Q5** *(FOCUS)* — Which FOCUS cost column is the most appropriate numerator for unit economics when the organization uses commitment discounts with upfront payments?
- A. BilledCost
- B. ListCost
- C. EffectiveCost
- D. ContractedCost

<details><summary>Réponse</summary>**C.** EffectiveCost amortit les paiements initiaux et intègre les remises : le coût unitaire reflète la consommation réelle sans pics. A : BilledCost montre l'achat initial le mois du paiement, d'où des pics artificiels. B : ListCost est le prix public sans remise. D : ContractedCost applique les prix négociés mais n'amortit pas les engagements.</details>

**Q6** *(Data-Driven Decision Making)* — During code review, an automated comment shows a change would add $2,000 per month. The engineer switches to a cheaper storage tier and the final change adds $500 per month before it is merged. How should the $1,500 per month be reported?
- A. As cost savings, because the monthly bill went down
- B. As cost avoidance, documented against the $2,000 baseline from the review
- C. As a run rate reduction
- D. It should not be reported because nothing was deployed

<details><summary>Réponse</summary>**B.** La dépense évitée n'a jamais existé : c'est de l'avoidance, crédible car la baseline (2 000 $) est documentée avant l'action. A et C : la facture existante n'a pas baissé, il n'y a pas de réduction du run rate. D : l'avoidance se reporte, séparément des savings, avec sa baseline et une validation après coup.</details>

**Q7** *(Data-Driven Decision Making, calcul)* — A driver-based forecast assumed 500 TB at $30 per TB. Actual spend was $16,500. Using the FinOps Forecast Accuracy Rate formula, what is the result?
- A. −10 %
- B. −9.1 %
- C. +10 %
- D. +9.1 %

<details><summary>Réponse</summary>**A.** Prévision = 500 × 30 = 15 000 $ ; (15 000 − 16 500) ÷ 15 000 = −10 % (réel au-dessus de la prévision). B : on a divisé par le réel (1 500 ÷ 16 500). C : signe inversé (convention réel − prévu, pas la formule de la KPI Library). D : division par le réel et signe inversé.</details>

**Q8** *(The Iron Triangle)* — A nightly job must finish within 90 minutes. Tests give: Config X runs 120 min for $40, Config Y runs 60 min for $50, Config Z runs 30 min for $90. Which configuration should the team choose?
- A. Config X, because it is the cheapest
- B. Config Y, because it is the cheapest option that meets the requirement
- C. Config Z, because it is the fastest
- D. Run X and Z alternately to average cost and speed

<details><summary>Réponse</summary>**B.** On choisit la config la moins chère qui respecte l'exigence (90 min). A : X viole l'exigence ; économiser en dégradant le service n'est pas de la valeur. C : Z paie une vitesse que personne n'a demandée (+40 $ par run). D : alterner violerait l'exigence une nuit sur deux.</details>

**Q9** *(Data-Driven Decision Making)* — Which dashboard design best supports engineers in acting on cloud cost?
- A. A monthly PDF of total spend by business unit sent by Finance
- B. Daily, resource-level cost with owner, trend, unit cost next to performance metrics, and actionable recommendations
- C. A real-time view of the organization's total cloud bill only
- D. An annual benchmark of the company against industry peers

<details><summary>Réponse</summary>**B.** L'ingénieur a besoin du grain ressource, d'une donnée fraîche, d'un propriétaire, du contexte (coût unitaire, perf) et d'une action. A : trop tardif et trop agrégé. C : temps réel mais sans grain ni action. D : utile au Leadership, pas actionnable par une équipe au quotidien.</details>

**Q10** *(Data-Driven Decision Making)* — Leadership wants a leaderboard to encourage teams to optimize. Which approach aligns best with FinOps benchmarking guidance?
- A. Rank teams by total monthly spend, lowest first
- B. Rank teams on clearly defined, normalized KPIs such as unit cost trend and waste percentage, with supportive leadership and accurate data
- C. Publish each team's raw invoice lines company-wide
- D. Avoid any internal comparison until data is perfect

<details><summary>Réponse</summary>**B.** Le benchmarking interne exige des KPIs clairement définis, des données exactes et un leadership qui soutient ; la gamification est encouragée sur des métriques normalisées. A : une équipe qui sert plus de clients dépense plus ; classer sur le total pénalise la croissance. C : pas normalisé ni actionnable. D : le Framework dit de ne pas attendre des données parfaites.</details>

## Auto-test
1. Le coût de la plateforme data passe de 40 k€ à 50 k€/mois, le volume traité de 200 To à 400 To. Bonne ou mauvaise nouvelle ?
<details><summary>Réponse</summary>Bonne : le coût par To passe de 200 € à 125 € (−37,5 %). Croissance efficace (économies d'échelle).</details>

2. Quelle méthode de prévision relie le coût aux volumes métier attendus, et à quel niveau de maturité apparaît-elle ?
<details><summary>Réponse</summary>Driver-based (volume prévu × coût unitaire attendu) : niveau Run, combinée avec rolling et trend-based.</details>

3. Prévision 100 k€, réel 92 k€. Forecast accuracy rate selon la formule du Framework ?
<details><summary>Réponse</summary>(100 − 92) ÷ 100 = +8 % : le réel est **en dessous** de la prévision de 8 %. On compare |8 %| au seuil fixé par l'organisation.</details>

4. Trois techniques d'estimation avant déploiement citées par le Framework ?
<details><summary>Réponse</summary>Calculateurs, comparaison avec une application similaire, extrapolation des coûts passés (aussi : calculateurs carbone, phasage des environnements, trial run d'un environnement temporaire en IaC).</details>

5. Pourquoi inclure les coûts partagés dans un coût par client ?
<details><summary>Réponse</summary>Pour obtenir un coût fully loaded réaliste ; sinon le coût unitaire est sous-estimé et fausse les décisions de prix, de build vs buy ou d'architecture.</details>

## Sources
- https://www.finops.org/framework/capabilities/unit-economics/
- https://www.finops.org/framework/capabilities/planning-estimating/
- https://www.finops.org/framework/capabilities/forecasting/
- https://www.finops.org/framework/capabilities/kpis-benchmarking/
- https://www.finops.org/topic/shift-left-finops/
- https://www.finops.org/wg/finops-kpis/ (FinOps KPI Library)
- https://www.finops.org/kpi/computational-waste-percentage/
- https://www.finops.org/kpi/pipeline-jobs-waste/
- https://www.finops.org/kpi/cost-optimization-index-coin/
- https://www.finops.org/kpi/effective-savings-rate-percentage/
- https://www.finops.org/kpi/percentage-of-csp-cloud-costs-that-are-tagging-policy-compliant/
- https://www.finops.org/kpi/percent-of-compute-spend-covered-by-commitment-based-discounts/
- https://www.infracost.io/docs/
- https://www.infracost.io/docs/features/cli_commands/
- https://github.com/infracost/infracost (Infracost 2.0, formats IaC supportés)
- https://www.infracost.io/blog/infracost-diff (workflow historique `breakdown` / `diff --compare-to`)
- https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/checklist
- https://docs.aws.amazon.com/cost-management/latest/userguide/pc-concepts.html
- https://aws.amazon.com/about-aws/whats-new/2025/05/aws-pricing-calculator-discounts-purchase-commitments
- https://www.finops.org/wg/finops-for-ai-overview/ (KPIs IA : cost per successful outcome, cache hit rate, model fit)
- https://www.finops.org/wg/total-cost-of-ai-tca/ (Total Cost of AI)
- https://www.finops.org/framework/capabilities/licensing-saas/ (SaaS Unit Cost)
- Fiche FOCP : [Quantify Business Value](../../03-finops-practitioner/topics/04-quantify-business-value.md) (glossaire savings / avoidance, budgeting)

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
