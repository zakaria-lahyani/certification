# Révision express J-1 — FinOps Certified Practitioner (FOCP)

> Une page à relire la veille. Le détail est dans la [fiche de synthèse](fiche-synthese.md) et les topics.

## L'examen en 3 lignes

- **50 QCM · 60 min · 75 %** pour réussir (38/50), soit ~1 min 10 par question. En ligne sur learn.finops.org, en anglais (EN, JA).
- Répartition **estimée** (pondérations officielles non publiées) : Principes et culture 8 · Personas 6 · Phases, maturité, scopes 6 · Understand 9 · Quantify 7 · Optimize 8 · Manage 6.
- L'examen teste le **vocabulaire du framework**, agnostique : choisis la réponse la plus conforme au framework, pas la plus « terrain ».

## Les principes (un par topic)

| Topic | Le principe en une phrase | La question à se poser |
|---|---|---|
| [01 · Principes, scopes, personas](topics/01-principes-scopes-personas.md) | Le FinOps maximise la valeur de la technologie : chaque équipe possède son usage, une fonction centrale outille et pilote l'achat des engagements (Procurement négocie les contrats), tous décident ensemble. | « Qui consomme, qui achète, qui décide ? » Vise-t-on la valeur, ou seulement une facture plus basse ? |
| [02 · Phases et maturité](topics/02-phases-maturite.md) | On boucle Inform (voir), Optimize (choisir), Operate (faire) sur chaque capability, et on ne la fait mûrir que si la valeur business le justifie. | Le verbe de l'énoncé, c'est voir, choisir ou faire ? Quel besoin business justifie ce niveau ? |
| [03 · Understand Usage & Cost](topics/03-understand-usage-cost.md) | Avant d'optimiser, il faut voir : collecter et normaliser les coûts, les rattacher à un propriétaire, les rendre lisibles, repérer l'inattendu. | Payer la facture (`BilledCost`) ou responsabiliser une équipe (`EffectiveCost`) ? Est-ce proportionné à la maturité actuelle ? |
| [04 · Quantify Business Value](topics/04-quantify-business-value.md) | Montrer que chaque euro technologique produit la valeur attendue : on estime, prévoit et budgète la dépense, puis on la rapporte à la valeur. | Options pas encore choisies, travail prévu, financement ou valeur par euro ? Je divise bien par la référence ? |
| [05 · Optimize Usage & Cost](topics/05-optimize-usage-cost.md) | Coût = quantité × taux : Engineering réduit la quantité, l'équipe FinOps centrale baisse le taux, sans engager ce qui va disparaître. | Cette action change-t-elle la quantité ou le prix unitaire, et donc qui doit agir ? |
| [06 · Manage the FinOps Practice](topics/06-manage-finops-practice.md) | Le domaine organise la pratique : un sponsor fixe le cap, une petite équipe forme et outille, des règles proportionnées au risque guident, la Finance impute, et chaque équipe reste propriétaire de son usage. | Cette réponse aide-t-elle chaque équipe à décider elle-même, de façon progressive et documentée ? |

## Les 20 chiffres clés

| Chiffre | Ce que c'est |
|---|---|
| 6 | Principes, sans ordre d'importance (« Ces Bons Outils Donnent Ces Valeurs ») |
| 4 · 22 (4-5-5-8) | Domaines et capabilities : Understand 4, Quantify 5, Optimize 5, Manage 8 |
| 6 · 5 | Core personas (« 3P qui FÊLent ») · allied personas (« 3 IT + 2 S » : ITAM, ITFM, ITSM, Security, Sustainability) |
| 7 (+) | Technology categories : Public Cloud, Private Cloud, Data Center · SaaS, Licenses · Data Platform, AI (liste ouverte) |
| 3 | Structures d'équipe : Centralized, Distributed, Hub and spoke (aucune progression imposée) |
| 3 · 3 | Phases (Inform, Optimize, Operate) · niveaux (Crawl, Walk, Run ; pas de « Fly ») |
| ≥ 70 / ≥ 85 / > 90 % | Coûts alloués à un propriétaire, Crawl / Walk / Run |
| ≈ 60 / > 75 / > 80 % | Couverture des engagements, Crawl / Walk / Run |
| < 20 / < 10 / < 5 % | Écart **prévision**/réel, Crawl / Walk / Run (page Maturity Model) |
| 20 / 15 / 12 % | Écart **budget**/réel, Crawl / Walk / Run (page Budgeting ; l'ancienne page Forecasting les donnait pour la prévision). Prévision : Maturity Model ou 10 % dans les options → 20/10/5 |
| ~80 % · < 9 mois · > 10 % | « 80 / 9 / 10 » : utilisation cible resource-based stable, break-even max, ROI min d'un engagement |
| 8 / 8,9 / 10 mois | Break-even de l'exemple officiel (12 mois, 33 % de remise) à 100 / 90 / 80 % d'utilisation |
| 4 | Colonnes de coût FOCUS : List, Contracted, Billed, Effective |
| 5 · 1 | `ChargeCategory` (Usage, Purchase, Tax, Credit, Adjustment) · `ChargeClass` (Correction, sinon null) |
| > 90 % | Overall Tagging Compliance (pas 100 %) |
| 5 | Façons de traiter un coût partagé : even split, proportional, fixed, proxy, informed ignore |
| 5 × 0-4 = 20 | Lenses K-P-M-A-O (Knowledge, Process, Metrics, Automation, Outcomes) et score max d'une capability |
| 1 / 2 à 4 / 4 par an | Cadence d'assessment Crawl / Walk / Run (« 1 · 2-4 · 4 ») |
| 3 | Mécanismes de gouvernance : guidelines, guardrails, automation |
| 3 à 12 jours | Arrivée de la facture après la fin du mois (d'où estimation puis *true-up*) |

## Les 10 pièges majeurs

1. **Piège** : « le but est de réduire la facture », « coupez tout » → **Réponse** : le FinOps **maximise la valeur business** ; réduire n'est qu'un moyen.
2. **Piège** : « l'équipe FinOps est responsable des coûts des équipes » → **Réponse** : elle *enable* ; **chaque équipe possède son usage** (principe 3).
3. **Piège** : « Rate Optimization = Procurement seul » ou « chaque équipe achète ses réservations » → **Réponse** : le **FinOps central mène**, avec Procurement et Leadership.
4. **Piège** : « le chargeback est l'étape de maturité après le showback » → **Réponse** : aucun n'est plus mature ; le **showback est toujours requis**, le chargeback dépend de la compta.
5. **Piège** : « viser Run partout », « cible = score actuel + 1 » → **Réponse** : la **valeur business** fixe la cible, capability par capability ; on priorise le plus grand écart.
6. **Piège** : « finir Inform avant d'optimiser », « Optimize = appliquer » → **Réponse** : cycle **itératif** ; Optimize identifie les options, **Operate** les exécute.
7. **Piège** : « virtuel = Crawl, central = Walk, hub and spoke = Run » → **Réponse** : aucune progression officielle ; Centralized convient à **toute** maturité.
8. **Piège** : confondre coverage et utilization, ou ESR et remise → **Réponse** : coverage = couvert ÷ éligible ; utilization = utilisé ÷ acheté ; ESR < remise affichée.
9. **Piège** : allouer en coût facturé, rapprocher la facture en `EffectiveCost` → **Réponse** : allouer en **amorti** (`EffectiveCost`) ; rapprocher la facture en **`BilledCost`**.
10. **Piège** : « la facture monte, donc c'est un problème » → **Réponse** : regarder le **coût unitaire** ; s'il baisse, la croissance est saine.

## Les noms qui ont changé

| Ancien | Nouveau |
|---|---|
| Executive · Engineering & Operations · Business/Product Owner | **Leadership** · **Engineering** · **Product** (+ Core / Allied, 2024) |
| Cost Allocation (Metadata & Hierarchy) + Managing Shared Cost | **Allocation** |
| Data Analysis and Showback | **Reporting & Analytics** |
| Managing Commitment Based Discounts | **Rate Optimization** (tous les leviers de taux) |
| Resource Utilization & Efficiency + Workload Management & Automation → Workload Optimization | **Usage Optimization** |
| Chargeback & Finance Integration | **Invoicing & Chargeback** (domaine Manage) |
| Establishing FinOps Culture + Decision & Accountability Structure | **FinOps Practice Operations** |
| *Onboarding Workloads* | **Retirée** (le domaine Manage compte 8 capabilities) |

## Réflexes du jour J

- Rythme : ~1 min 10 par question ; marque les questions longues et reviens-y.
- Ancien nom dans l'énoncé : traduis-le avec le tableau ci-dessus, puis réponds sur le fond.
- Entre deux réponses plausibles, prends celle qui dit **collaboration, valeur, visibilité d'abord, itératif**.
- Élimine d'office : tout centraliser, imposer d'emblée, acheter l'outil trop tôt, accorder une exception, « coupez tout ».
- Calculs : divise par la **référence** (prévision, budget, on-demand) ; break-even avec le **taux payé**, pas avec la remise.
