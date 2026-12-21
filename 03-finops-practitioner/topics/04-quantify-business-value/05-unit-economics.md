# Unit Economics — FinOps Certified Practitioner
> Fiche détaillée du sujet « Unit Economics » de la mind map de [04 — Quantify Business Value](../04-quantify-business-value.md). Domaine officiel : **Quantify Business Value** (domaine 2 du FinOps Framework ; capability *Unit Economics*, ex-*Measuring Unit Costs*).

## L'essentiel en 5 lignes
- **Définition** : rapprocher ce que l'organisation **dépense** en technologie et la **valeur** que cette dépense crée, par des métriques qui montrent l'effet de l'usage technologique sur la valeur d'un produit, service ou activité ; les unit costs sont « plus que des KPIs » : un levier **culturel** de responsabilité partagée.
- **Unit metric = coût (numérateur) ÷ unité d'usage ou de valeur (dénominateur)** ; **Unit cost** (glossaire) = coût alloué à une unité incrémentale mesurable, aussi appelé **coût marginal** ; le dénominateur métier vient souvent de **Product**.
- **Deux familles** : **resource efficiency unit metrics** (coût par Go, par vCPU, par siège, par token : maîtrisées par Engineering) et **business unit metrics** (coût par tenant, par transaction, **cost to serve**, par dossier résolu : signe de maturité).
- **Tendance dans un même scope** : facture ↑ + coût unitaire ↓ = **croissance saine** (économies d'échelle) ; facture ↑ + coût unitaire ↑ = **dérive** (*runaway cost driver*) ; *« Rising costs are not always negative if proportionally more business value is being delivered »*.
- **Maturité** : Crawl = coûts techniques variables d'**une** catégorie ; Walk = autres catégories, **fully loaded costs** et **TCO**, premières business metrics stables ; Run = **chaque scope** a ses unit metrics, cohérentes entre catégories, avec propriétaire et gouvernance.

## Cost over unit (la métrique unitaire)
### Définitions officielles
- Capability : développer et suivre des métriques qui montrent comment l'usage technologique d'une organisation affecte la valeur de ses produits, services ou activités ; on peut suivre le coût par **revenu**, par **utilisateur**, par **transaction**, par **client**, par **dossier**, ou des mesures techniques (par VM, par Go stocké, par token).
- Glossaire **Unit Cost** : *« The cost allocated to a defined and measurable incremental unit of a product or service »*, aussi appelé **marginal cost**.
- Glossaire **Unit Economics** : *« A system of profit maximization based on assessing the impact of incremental costs relative to incremental revenue »*.
- Le domaine recommande **FOCUS** pour standardiser les données des unit economics et des KPIs ([fiche FOCUS](../03-understand-usage-cost/02-focus.md)).

### Construire la métrique
| Élément | D'où vient-il ? | Point d'attention |
|---|---|---|
| **Numérateur** (coût) | Facturation allouée au scope ([Allocation](../03-understand-usage-cost/03-allocation.md)), idéalement **amortie et ajustée des remises** | Inclure ou non les coûts partagés (fully loaded) : à **documenter** |
| **Dénominateur** (unité) | Données business : **Product** fournit la demande et les volumes ; télémétrie Engineering pour les unités techniques | Définition **stable** (que compte-t-on comme « transaction » ?) |
| **Période** | Même période pour les deux | Décalages de facturation |

### Exemple officiel — Cost per API Call
- Formule : coût total des API ÷ nombre d'appels.
- **1 200 $ ÷ 240 000 appels = 0,005 $ par appel**.
- Pas à pas : 1 200 ÷ 240 000 = 12 ÷ 2 400 = 0,005.

### Les 3 blocs d'activités
| Bloc | Contenu |
|---|---|
| **Define Unit Metrics which support Organizational Goals** | Choisir des métriques reliées aux objectifs, avec Leadership, Product, Engineering |
| **Ensure Unit Economic data is available** | Collecter coût **et** valeur ; **documenter** sources, hypothèses, calculs et coûts inclus |
| **Validate Impact of Unit Metrics** | Vérifier qu'elles **changent les décisions** ; cadence pour les adopter, modifier ou **retirer** |

### Entrées et sorties officielles
| Entrées | Sorties |
|---|---|
| Coût et usage, données de **valeur** et de **demande**, référentiel commun (cloud public, data center, SaaS, IA) | **Cibles** d'unit economics (**fourchettes, seuils**) par **FinOps Scope** |
| **FOCUS** comme schéma standard | Métriques **cohérentes** entre scopes, **valeurs cibles** qui peuvent différer |
| Données de performance business des scopes mesurés | Orientations vers [KPIs & Benchmarking](04-kpis-benchmarking.md) |

## Resource efficiency metrics (métriques d'efficacité des ressources)
- Mesures **techniques** : coût par **Go stocké**, par **Go transféré**, par **vCPU**, par **siège utilisé**, par **token**.
- **Directement maîtrisées par Engineering** (choix d'instance, compression, tiering, cache, modèle).
- En **Crawl**, ce sont elles qu'on « shift left » en premier ; les business metrics viennent quand la confiance et les données mûrissent.

### KPI — Cost per Gigabyte Stored
- Formule : coût du stockage cloud ÷ nombre de Go stockés.
- Segmentation possible par colonnes **FOCUS** : **RegionId**, **SubAccountId / compte**, **ServiceCategory**, **SkuId** (la page cite Region ID, Account ID, Service Category ID, SKU ID).
- Exemple : 4 600 € ÷ 200 000 Go = **0,023 €/Go-mois** ; après passage de 60 % des données en tier froid à 0,01 €/Go : coût = 80 000 × 0,023 + 120 000 × 0,01 = 1 840 + 1 200 = 3 040 € → 3 040 ÷ 200 000 = **0,0152 €/Go**, soit −33,9 %.

### IA générative
- Commencer par le **coût par token**, puis aller vers des **résultats** : coût par **assistance**, par **action d'agent**, par **cas évité** (*case deflected*).
- KPIs de la Library : Cost per Inference, Cost per Thought, Cost per Agent Cycle.
- Rendre les unit costs **visibles là où l'usage a lieu** réduit les surprises de dépense.
- Exemple : 30 M tokens à 2 € le million = 60 € ; 12 000 conversations → 60 ÷ 12 000 = **0,005 € par conversation** ; si 3 000 conversations évitent un ticket support, coût par cas évité = 60 ÷ 3 000 = **0,02 €**.

## Business unit metrics (métriques business)
- Mesures **métier** : coût par **tenant**, par **client**, par **transaction**, **cost to serve**, coût par **dossier résolu**.
- Elles donnent au **Leadership** et à **Product** le contexte pour arbitrer **coût / vitesse / qualité / risque** ; leur usage est souvent un **signe de maturité**.

### Termes finance (terminologie officielle)
| Terme | Définition | Piège |
|---|---|---|
| **Cost to Serve** | Coût des workloads **de production**, à partir de la mise en production ; analyse de marge | Business unit metric |
| **Cost to Produce** | Coût total des workloads **hors production** (dev, test), comparé entre équipes | ≠ cost to serve |
| **Direct cost** | Coût attribuable à une ressource ou un groupe précis | — |
| **Indirect cost** | Quote-part d'une dépense générale non attribuable directement | Se traite comme un coût partagé |
| **Fixed / Variable cost** | Ne varie pas / varie avec le volume d'activité | Le cloud rend de plus en plus de coûts variables |
| **Contribution margin** | En général **revenu − coûts variables** | Lien avec l'analyse marginale |
| **Activity Based Costing** | Coûts directs de tâches précises, puis attribution aux produits | — |
| **CapEx** | Dépense **capitalisée** : crée un actif amorti | Serveurs achetés |
| **OpEx** | Dépense rattachée à la **période** | Cloud à la consommation |
| **COGS** | Dépense nécessaire pour générer le revenu de la période | Souvent la facture cloud d'un produit vendu |

### Exemple pas à pas — cost to produce vs cost to serve
Produit « Paiements », mois de juin : production 140 k€ ; dev 18 k€, test 9 k€, staging 7 k€ ; 3,5 M transactions.
1. **Cost to serve** = 140 k€ (production seulement) → 140 000 ÷ 3 500 = **40 €** / 1 000 tx.
2. **Cost to produce** = 18 + 9 + 7 = **34 k€** (hors production).
3. Ratio produce / serve = 34 ÷ 140 = **24,3 %** : comparable entre équipes (la terminologie prévoit de comparer le cost to produce entre équipes et à d'autres métriques business).
4. Une équipe voisine à 45 % mérite une revue (environnements hors production laissés allumés la nuit → Usage Optimization).

### Analyse marginale
- Comparer le **coût marginal** (unit cost) et le **revenu marginal** (unit revenue, si possible) → **seuil de rentabilité**, **marge de contribution**, décisions de **prix**.
- Si le revenu est difficile à attribuer : **proxys** de résultat (demande, débit, expérience client, réduction de risque, niveaux de service).

**Exemple pas à pas** : une plateforme SaaS facture 12 € par tenant et par mois.
1. Coût variable par tenant (compute + stockage) : 180 000 € ÷ 25 000 tenants = **7,20 €**.
2. Marge de contribution unitaire = 12 − 7,20 = **4,80 €** (40 %).
3. Coûts fixes de plateforme : 60 000 €/mois → seuil de rentabilité = 60 000 ÷ 4,80 = **12 500 tenants**.
4. À 25 000 tenants : marge totale = 25 000 × 4,80 − 60 000 = 120 000 − 60 000 = **60 000 €**.

### KPI — Data Value Density
- Formule : revenu total ou indice de valeur ÷ **TCO** total de la data platform.
- Ratio élevé = produit data à forte marge ; **≤ 1,0** = la maintenance coûte plus que le bénéfice.
- Exemple : valeur attribuée 900 k€/an, TCO 600 k€/an → 900 ÷ 600 = **1,5** ; un autre domaine data à 280 k€ de valeur pour 350 k€ de TCO → **0,8** → candidat à la refonte ou au retrait.

### KPI — AI Initiative ROI
- Formule : (bénéfices financiers − coûts) ÷ coûts × 100.
- Exemple officiel : (50 000 − 20 000) ÷ 20 000 × 100 = **150 %**.

### Autres KPIs liés
- **Time to Breakeven for AI Initiatives** et **CPI** : voir [Planning & Estimating](01-planning-estimating.md).

## Unit cost down is healthy (interpréter la tendance)
- Associer dépense et valeur permet de distinguer **économies d'échelle** et **gains de productivité** d'un **runaway cost driver**.
- Préférer la **tendance dans un même scope** aux comparaisons forcées entre produits sans rapport.

| Facture | Coût unitaire | Lecture |
|---|---|---|
| ↑ | ↓ | **Croissance saine** : plus de valeur par euro |
| ↑ | ↑ | **Dérive** à investiguer |
| ↓ | ↑ | Perte de volume ou d'efficacité : coûts fixes mal absorbés |
| ↓ | ↓ | Optimisation réussie |

### Exemple pas à pas (6 mois)
| Mois | Dépense | Transactions | € / 1 000 tx |
|---|---|---|---|
| Janv. | 100 k€ | 2,00 M | 100 000 ÷ 2 000 = 50,00 |
| Mars | 115 k€ | 2,50 M | 115 000 ÷ 2 500 = 46,00 |
| Juin | 140 k€ | 3,50 M | 140 000 ÷ 3 500 = 40,00 |

- Dépense : (140 − 100) ÷ 100 = **+40 %** ; volume : (3,5 − 2,0) ÷ 2,0 = **+75 %** ; coût unitaire : (40 − 50) ÷ 50 = **−20 %**.
- Réponse au CFO qui s'alarme des +40 % : croissance saine, économies d'échelle ; proposer ce coût unitaire comme KPI suivi avec une **cible** par scope.

Exemple QCM : 80 000 $ → 100 000 $ pour 400 000 → 625 000 commandes : 80 000 ÷ 400 000 = 0,20 $ ; 100 000 ÷ 625 000 = **0,16 $** → −20 %.

## TCO and fully loaded (coût complet)
- **TCO** (glossaire) : *« a comprehensive assessment of information technology (IT) or other costs across enterprise boundaries over time »* : acquisition, gestion, support, communications, main-d'œuvre, indisponibilité, formation.
- **Fully loaded costs** : coût unitaire qui inclut les **coûts partagés** (plateforme, support, licences, personnel) selon des **règles d'allocation** définies par la **Finance**. Ils apparaissent en **Walk**, sont la norme en **Run**.

### Exemple pas à pas — du coût direct au fully loaded
Scope « Paiements », mois de juin : coût cloud direct 140 k€ ; coûts partagés de la plateforme 60 k€ répartis au prorata de la dépense directe (Paiements = 70 % de la dépense directe totale) ; support et licences 8 k€ ; 2 ETP d'exploitation à 7 k€ chacun.
1. Quote-part partagée = 60 × 0,70 = **42 k€**.
2. Personnel = 2 × 7 = **14 k€**.
3. Fully loaded = 140 + 42 + 8 + 14 = **204 k€**.
4. Coût unitaire direct = 140 000 ÷ 3 500 = 40 € / 1 000 tx ; fully loaded = 204 000 ÷ 3 500 = **58,29 €** / 1 000 tx.
5. Leçon : un prix fixé sur le coût **direct** (40 €) sous-estimerait le vrai coût de 45,7 % ((58,29 − 40) ÷ 40).

## Maturité et personas
| Niveau | Indicateurs |
|---|---|
| **Crawl** | Unit economics de base au niveau coût total ou résultats globaux ; coûts **techniques** et **variables directs**, souvent d'**une seule catégorie** (cloud public) ; adoption faible ; pratiques : questions de coût unitaire en **revue de conception**, estimations « au dos de l'enveloppe », tagging et compteurs d'usage en dev, coûts unitaires approximatifs **au point de consommation** |
| **Walk** | Construites par Leadership, Product ou Engineering **avec le Practitioner** ; extension au **SaaS** et au **data center** pour les scopes clés ; business metrics **stables** référencées par les dirigeants ; **fully loaded costs et TCO** ; gouvernance formelle des définitions |
| **Run** | **Tous les scopes opérationnels** ont des unit metrics alignées sur le business ; cohérentes sur **toutes** les catégories ; fully loaded, **plusieurs granularités** ; forte confiance, **propriétaire** et gouvernance ; orientent tôt **build vs buy**, architecture, **placement**, migration, sourcing, **pricing** |

| Persona | Rôle |
|---|---|
| **Leadership** | Choisit les unit metrics qui comptent ; sponsorise propriété, gouvernance, contrôle des changements ; distingue métriques business et métriques de contrôle technique |
| **Product** | Fixe objectifs de résultat, **hypothèses de demande** et cibles de **cost to serve** ; clarifie sources et définitions d'unité (le **dénominateur**) ; étend les métriques IA au-delà des tokens |
| **Finance** | Aligne sur budget, prévision, reporting ; **règles d'allocation des fully loaded costs** ; explique les écarts par les unit metrics ; compare prix, engagements, marketplace, BYOL |
| **Engineering** | Utilise les métriques d'efficacité pour architecture, performance, placement ; définit les **drivers contrôlables** ; instrumente |
| **Procurement** | Utilise les unit metrics pour le sourcing, les **renouvellements** et les modèles commerciaux |
| **FinOps Practitioner** | Relie dépense et stratégie ; **documente** définitions, hypothèses, coûts inclus ; visibilité au point de consommation ; gouvernance de revue, changement, retrait ; sépare avoidance, savings, cost reduction |

- **Mesure de succès** : amélioration des **décisions**, pas l'existence de dashboards ; % d'équipes qui utilisent les unit metrics pour décider ; métriques assez stables pour **clore les débats de définition** ; revue périodique.

## Tableaux de comparaison / de décision
| Métrique | Famille |
|---|---|
| Coût par vCPU, par Go, par token, par siège | **Resource efficiency** |
| Coût par client, par transaction, par tenant, cost to serve | **Business** |
| Coût des environnements dev/test | **Cost to produce** |
| Revenu − coûts variables | **Contribution margin** |

| Situation | Réponse |
|---|---|
| Comparer deux produits sans rapport | Préférer la **tendance** dans chaque scope |
| Revenu non attribuable | **Proxys** de résultat |
| Fixer un prix de vente | Coût unitaire **fully loaded** et marge de contribution |
| Début de la démarche IA | **Coût par token**, puis coût par résultat |

## Pièges d'examen
- « Une hausse de la facture est un problème » → **faux** : regarder le **coût unitaire**.
- « Coût par vCPU = business unit metric » → **faux** : resource efficiency.
- « Le cost to serve inclut dev et test » → **faux** : c'est le **cost to produce**.
- « Comparer les coûts unitaires de scopes différents » → prudence : la **tendance** dans un même scope est plus exploitable.
- « Succès = un beau dashboard » → **faux** : succès = **meilleures décisions**.
- « Les cibles doivent être identiques entre scopes » → **faux** : **définitions** cohérentes, **cibles** différentes.
- « Unit metric = unité ÷ coût » → **faux** : **coût en haut**, unité en bas (sauf ratios de valeur comme Data Value Density).
- « Le coût direct suffit pour piloter la marge » → **faux** : fully loaded / TCO en Walk.
- « Data Value Density 0,9 = rentable » → **faux** : ≤ 1,0 = maintenance > bénéfice.
- Ancien nom *Measuring Unit Costs* = **Unit Economics**.

## Questions flash
1. Formule d'une unit metric ?
<details><summary>Réponse</summary>

**Coût ÷ unité** d'usage ou de valeur (numérateur coût, dénominateur unité).
</details>

2. Quelle persona fournit le dénominateur métier ?
<details><summary>Réponse</summary>

**Product** (hypothèses de demande, définitions d'unité, cibles de cost to serve).
</details>

3. 1 200 $ pour 240 000 appels : coût par appel ?
<details><summary>Réponse</summary>

**0,005 $**.
</details>

4. Facture +30 %, volume +50 % : lecture ?
<details><summary>Réponse</summary>

Coût unitaire = 1,30 ÷ 1,50 = 0,867 → **−13,3 %** : croissance saine.
</details>

5. Différence cost to serve / cost to produce ?
<details><summary>Réponse</summary>

Cost to serve = **production** ; cost to produce = **hors production** (dev, test).
</details>

6. Formule et seuil de Data Value Density ?
<details><summary>Réponse</summary>

Valeur ou revenu ÷ TCO de la data platform ; **≤ 1,0** = maintenance plus coûteuse que le bénéfice.
</details>

7. AI Initiative ROI : bénéfice 90 k€, coût 60 k€ ?
<details><summary>Réponse</summary>

(90 − 60) ÷ 60 × 100 = **50 %**.
</details>

8. À quel niveau apparaissent fully loaded costs et TCO ?
<details><summary>Réponse</summary>

**Walk**.
</details>

9. Sortie officielle de la capability ?
<details><summary>Réponse</summary>

Des **cibles** d'unit economics (fourchettes, seuils) par **FinOps Scope**.
</details>

10. Par quoi commencer pour l'IA générative ?
<details><summary>Réponse</summary>

Le **coût par token**, puis des métriques de résultat (par assistance, par action d'agent, par cas évité).
</details>

## Sources
- https://www.finops.org/framework/capabilities/unit-economics/ — définition, familles de métriques, analyse marginale, tendances, IA, maturité, personas, KPIs (Cost per API Call, Data Value Density, AI ROI, Cost per GB), entrées / sorties
- https://www.finops.org/assets/terminology/ — Unit Cost, Unit Economics, TCO, Cost to Serve / Produce, Contribution Margin, CapEx / OpEx, COGS
- https://www.finops.org/framework/domains/quantify-business-value/ — FOCUS pour standardiser unit economics et KPIs
- https://www.finops.org/wg/finops-kpis/ — KPI Library (Cost per Inference, Cost per Thought, TCO per Workload…)
- https://focus.finops.org/ — spécification FOCUS (colonnes de segmentation)
