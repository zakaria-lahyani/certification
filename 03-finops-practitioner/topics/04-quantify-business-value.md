# Domaine 2 : Quantify Business Value
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-04)

## Le principe
- **En une phrase :** montrer que chaque euro technologique produit la valeur attendue : on estime, prévoit et budgète la dépense, puis on la rapporte à la valeur.
- **L'image à retenir :** un voyage en voiture. Comparer les itinéraires = **estimer** ; calculer l'essence du trajet choisi = **prévoir** ; l'argent confié au conducteur + la roue de secours = **budget + holdback** ; les litres aux 100 km = **coût unitaire** (le plein peut coûter plus cher si l'on roule plus loin, sans que l'on conduise mal).
- **La question à se poser à l'examen :** « De quoi parle l'énoncé ? » Options pas encore choisies → **Planning & Estimating** ; travail déjà décidé → **Forecasting** ; enveloppe de financement → **Budgeting** ; valeur par unité → **Unit Economics**. Puis, pour un calcul : « Est-ce que je divise bien par la référence (prévision, budget, unité) ? »

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| Comparer plusieurs architectures, trial run avant décision | **Planning & Estimating** (what-if, exploratoire) |
| Projeter la dépense du travail déjà décidé | **Forecasting** (modèle statistique entretenu) |
| Fixer l'enveloppe, le holdback, la durée du cycle | **Budgeting** (engagement porté par la Finance) |
| La dépense suit les utilisateurs, commandes, transactions | Prévision **driver-based** (indicateur métier) |
| Workload stable depuis longtemps | Prévision **trend-based** (l'historique suffit) |
| Re-prévoir chaque mois sur 12 mois glissants | **Rolling** ; le Run combine les trois méthodes |
| Dépassement attendu après analyse et optimisation | Demander le **holdback** au budget owner |
| Agir **avant** le dépassement | **Seuils temps réel** (alerte, approbation, throttle) = Run |
| Facture en hausse, CFO inquiet | Regarder le **coût unitaire** (s'il baisse : croissance saine) |
| Coût par vCPU, par Go, par token | **Resource efficiency** metric (maîtrisée par Engineering) |
| Cost to serve, coût par client ou par transaction | **Business unit** metric (signe de maturité) |
| Dépense existante qui baisse (rightsizing, remise) | **Savings** / run rate reduction (visible sur la facture) |
| Dépense future évitée (anomalie, choix de conception) | **Cost avoidance** (baseline contrefactuelle exigée) |
| Se comparer à d'autres entreprises | Benchmark **externe** (données agrégées, infos sensibles protégées) |

## Fiches détaillées par sujet
- [Planning & Estimating](04-quantify-business-value/01-planning-estimating.md) — scénarios what-if, techniques (trial run), Engineering mène, fourchette et confiance, CPI et Time to Breakeven
- [Forecasting](04-quantify-business-value/02-forecasting.md) — modèle statistique, méthodes trend / driver / rolling, maturité, Forecast Accuracy et Drift Rate, seuils selon la source
- [Budgeting](04-quantify-business-value/03-budgeting.md) — budget vs prévision, holdback, escalade, cycle annuel → trimestriel glissant, seuils temps réel, BvA / BvF / burn rate, 20/15/12
- [KPIs & Benchmarking](04-quantify-business-value/04-kpis-benchmarking.md) — benchmark interne et externe, 3 blocs, KPI Library, maturité, avoidance et baseline
- [Unit Economics](04-quantify-business-value/05-unit-economics.md) — coût ÷ unité, resource efficiency vs business metrics, analyse marginale, tendance, TCO et fully loaded
- [Savings vs Avoidance](04-quantify-business-value/06-savings-vs-avoidance.md) — run rate reduction vs dépense future évitée, 5 exigences, ESR, FOCUS, anomalies, doubles comptes

## Ce qu'il faut maîtriser

**Le domaine** (quantifier la valeur business) : relier l'usage et le coût technologiques à la **valeur délivrée** aux parties prenantes. On rattache les métriques d'usage et de coût aux **budgets**, on **prévoit** à partir de l'historique et des plans futurs, on fixe et mesure des **KPIs**, on se **compare** (benchmark) entre équipes et avec d'autres organisations. Objectif : montrer que la valeur créée par l'usage reste **dans les attentes**.
- Coût et valeur se mesurent en **argent**, en **durabilité** (carbone) et via des métriques de **performance** IT ou organisationnelle (disponibilité, fiabilité, satisfaction client), sur des **mesures objectives**.
- Le framework recommande **FOCUS** pour standardiser les données des unit economics et des KPIs.
- 5 capabilities : **Planning & Estimating · Forecasting · Budgeting · KPIs & Benchmarking · Unit Economics**. Chacune a **3 blocs** d'activités officiels (détail dans les fiches).

### Ancien nom → nom actuel (la banque de questions peut mélanger les versions)

| Ancien nom | Nom actuel | Quand | Statut |
|---|---|---|---|
| Domaines *Performance Tracking & Benchmarking* + *Real-Time Decision Making* | **Quantify Business Value** (fusion) | 2024 | Confirmé (finops.org, changements 2024) |
| Forecasting | **Forecasting** (inchangé) | 2024 | Confirmé |
| Budget Management | **Budgeting** | 2024 | Confirmé (lien « former Budget Management page ») |
| Measuring Unit Costs | **Unit Economics** | 2024 | Confirmé (lien « measure-unit-costs ») |
| *(pas d'ancien nom)* | **Planning & Estimating** | 2024 (à vérifier) | Apparue avec le framework 2024, qui annonce 7 nouvelles capabilities (liste en image seulement) ; absente des listes d'avant 2024, présente en 2025 et 2026, non renommée en 2026 |
| Benchmarking | **KPIs & Benchmarking** (nom officiel ; on lit parfois « KPI & Benchmarking ») | 2026 | Confirmé (changements 2026) |

> Les anciennes pages donnaient des **seuils chiffrés différents** (voir « Chiffres à connaître »). Si une question cite un ancien nom, réponds avec la logique de la capability correspondante.

### La chaîne Estimer → Prévoir → Budgéter

| | **Planning & Estimating** | **Forecasting** | **Budgeting** |
|---|---|---|---|
| Question | « Combien coûterait (et rapporterait) **ce scénario** ? » | « Combien allons-nous dépenser pour le **travail prévu** ? » | « Combien **s'engage-t-on à financer**, dans quelles limites ? » |
| Nature | **Exploratoire**, plusieurs scénarios *what-if* | **Modèle statistique** (historique + changements prévus + métriques) | **Engagement** de financement, limites, suivi, ajustements |
| Porteur | **Engineering** (avec le soutien du FinOps) | FinOps Practitioner, Finance, Product | **Finance** (compile les budgets), avec le FinOps sur la stratégie |
| Alimente | Les prévisions et l'optimisation | Les budgets | Les limites des équipes, la responsabilité financière |

**Flux officiels** (pages capabilities, noms actuels) :
- Estimating → Forecasting → Budgeting → **Invoicing & Chargeback** (allocations par cost center) : chaque capability passe sa sortie à la suivante.
- **Reporting & Analytics** fournit coût et usage au Forecasting ; **KPIs & Benchmarking** lui envoie les tendances de KPIs et donne les **priorités** à Usage et Rate Optimization ; **Unit Economics** produit des **cibles par scope** (fourchettes, seuils).
- Budgeting reçoit la stratégie budgétaire de **Leadership et Finance** et la stratégie P&L / cost centers de l'**Allocation**.

Règle officielle : le **budget** = l'engagement de l'organisation à financer les propriétaires à un certain niveau ; la **prévision** = la promesse des propriétaires de délivrer de la valeur pour cette dépense. Une fois une prévision acceptée, le propriétaire doit la tenir **ou** chercher un financement complémentaire (*variance funding*).

### Planning & Estimating
- Estimer et explorer le coût **et la valeur** d'un workload avant qu'il existe ; Engineering mène, le Leadership tranche entre scénarios.
- Techniques : calculateurs (bons pour **substituer un service**), comparaison avec une appli similaire, extrapolation, lancement par phases, **trial run** en IaC (1 à 3 jours, financé par la R&D ou un budget existant).
- Maturité : Crawl = estimation ponctuelle grossière → Walk = modèle commun par gate, remises et carbone inclus → Run = registre entre gates, **fourchette et niveau de confiance**.
- KPIs : **CPI** = Earned Value ÷ Effective Cost (> 1 = mieux que le plan) ; **Time to Breakeven for AI Initiatives** = coût total du service IA ÷ coût journalier de l'alternative. Détail : [fiche](04-quantify-business-value/01-planning-estimating.md).

### Forecasting
- Modèle statistique du coût et de la valeur futurs du travail prévu, sur données **amorties et ajustées des remises** (EffectiveCost).
- Méthodes : **trend-based** (stable), **driver-based** (indicateur métier), **rolling** (re-prévision régulière) ; *static* (ancienne page) = immature.
- Maturité : Crawl = historique manuel, Engineering absent → Walk = rolling + trend, remises incluses → Run = **rolling + trend + driver**, flux automatisé vers la comptabilité.
- KPIs : Forecast Accuracy Rate = (Forecast − Actual) ÷ Forecast ; Forecast Drift Rate = (Nouvelle − Ancienne) ÷ Ancienne. **Chaque organisation fixe son écart acceptable** ; Product et Leadership fixent les seuils. Détail : [fiche](04-quantify-business-value/02-forecasting.md).

### Budgeting
- Processus continu pour fixer des limites, suivre et gérer la dépense technologique ; **la Finance pilote**, chaque centre de coût est responsable.
- **Holdback** : réserve au-delà du périmètre documenté pour changements, dépassements, erreurs de prévision ; elle diminue quand les workloads se stabilisent, se récupère et se réaffecte.
- **Escalade** : alerte de seuil → analyse et optimisation → holdback du budget owner → propriétaire supérieur ou Finance → **Leadership** décide.
- Un écart **fortement favorable** n'est pas idéal (fonds immobilisés) ; un défavorable exige une action immédiate. Investissements IA : cycles courts, financement **par paliers**.
- Maturité : Crawl = tableurs, cycle **annuel**, holdback centralisé à la Finance → Walk = cycle **hybride**, affordability à la gate de priorisation → Run = **trimestriel glissant**, holdback distribué, **seuils temps réel avant** le dépassement. Détail : [fiche](04-quantify-business-value/03-budgeting.md).

### KPIs & Benchmarking
- Utiliser des KPIs pour évaluer optimisation, performance et valeur à travers les catégories technologiques, tous les scopes et face aux pairs. **Pas de donnée parfaite** : affiner en continu.
- **Interne** : KPIs clairs, objectifs transparents, données exactes, leadership qui soutient ; **gamification** possible. **Externe** : **protéger** prix, usage et infos sensibles ; sources = communauté FinOps Foundation, **State of FinOps**, analystes.
- Maturité : Crawl = KPIs larges, avoidance affirmée sans baseline → Walk = KPIs coût, performance, efficacité, durabilité, baseline **avant** de créditer → Run = KPIs curés, benchmark sectoriel, baselines **validées**.
- Formules : **FinOps KPI Library** (la page capability n'en donne aucune). Détail : [fiche](04-quantify-business-value/04-kpis-benchmarking.md).

### Unit Economics
- Rapprocher dépense et valeur : **unit metric = coût ÷ unité** d'usage ou de valeur ; *« Rising costs are not always negative if proportionally more business value is being delivered. »*
- **Resource efficiency** (coût par Go, vCPU, siège, token) vs **business** (cost to serve, coût par client, par transaction) ; IA : du coût par token vers le coût par résultat.
- Analyse marginale : coût marginal vs revenu marginal → seuil de rentabilité ; sinon **proxys** (demande, débit, expérience client). Préférer la **tendance dans un même scope**.
- Maturité : Crawl = une catégorie, coûts techniques → Walk = **fully loaded costs et TCO** → Run = chaque scope a ses unit metrics gouvernées. Succès = de **meilleures décisions**. Détail : [fiche](04-quantify-business-value/05-unit-economics.md).

### Savings vs Avoidance
- **Savings** au sens strict du glossaire = dépense **sous le budget**. Pour **classer une action**, l'examen oppose **run rate reduction** (la dépense existante baisse après une action directe : rightsizing, arrêt, remises) et **cost avoidance** : dépense future évitée, *not a reduction from the existing run rate*.
- Avoidance crédible : **baseline contrefactuelle documentée**, hypothèses de demande stables, preuve de l'intervention, **horizon de temps**, **validation après coup**. Détail : [fiche](04-quantify-business-value/06-savings-vs-avoidance.md).

### Termes finance et coûts (terminologie officielle)

| Terme | Définition (paraphrase de la terminologie) | Piège d'examen |
|---|---|---|
| **Cost to Produce** | Coût total des workloads **hors production** (dev, test), comparé entre équipes et à d'autres métriques business | ≠ cost to serve |
| **Cost to Serve** | Coût des workloads **de production**, à partir de la mise en production ; sert à l'analyse de marge et d'efficacité | Business unit metric |
| **Direct cost** | Coût, fixe ou variable, attribuable à une ressource ou à un groupe de ressources précis | — |
| **Indirect cost** | Quote-part d'une dépense générale, nécessaire au fonctionnement mais non attribuable directement | Se traite comme un coût partagé |
| **Fixed / Variable cost** | Ne change pas avec le volume d'activité / varie avec le volume d'activité | Principe 6 : de plus en plus de catégories deviennent variables |
| **Contribution margin** | En général : revenu − coûts variables (par unité ou au total) | Lien avec l'analyse marginale |
| **Demand driver** | Facteur qui influence fortement l'usage des ressources (utilisateurs, commandes…) | Base de la prévision **driver-based** |
| **Activity Based Costing** | Établir les coûts directs de tâches précises, puis les attribuer aux produits et services | — |
| **CapEx** | Dépense **capitalisée** : crée un actif, amorti ou déprécié dans le temps | Achat de serveurs en data center |
| **OpEx** | Dépense d'exploitation, rattachée à la période où elle est engagée | Facture cloud à la consommation |
| **COGS** | Coûts directement liés au revenu de la période ; la facture cloud d'un produit vendu en fait souvent partie | KPI de Finance, Product et Leadership |
| **Forecast Risk Prevention** | Quand une forte hausse est prévue, le FinOps donne du feedback aux architectes **dès la conception** | Shift left |

### Formules express

| Mesure | Formule officielle | Lecture |
|---|---|---|
| Forecast Accuracy Rate | (Forecast − Actual) ÷ Forecast | Négatif = réel **au-dessus** de la prévision. Convention inverse fréquente : (Actual − Forecast) ÷ Forecast. Seule la **valeur absolue** se compare au seuil |
| Forecast Drift Rate | (Nouvelle − Ancienne prévision) ÷ Ancienne | Stabilité du modèle |
| Budget vs Actual | (Budget − Actual) ÷ Budget | Négatif = **défavorable** (dépassement) |
| Budget vs Forecast | (Budget − Forecast) ÷ Budget | Anticipe un dépassement |
| Burn rate | Dépense réelle ÷ période | Comparer au budget par période |
| Unit cost | Coût ÷ unités du business driver | Suivre la tendance |
| ROI | (Bénéfices − Coûts) ÷ Coûts × 100 | |
| CPI | Earned Value ÷ Effective Cost | > 1 = mieux que le plan |

## Mind map
```mermaid
mindmap
  root((Quantify Business Value))
    Planning and Estimating
      What if scenarios
      Engineering leads
      Range and confidence
      CPI and breakeven
    Forecasting
      Statistical model
      Trend driver rolling
      Run combines all three
      Accuracy and drift rate
    Budgeting
      Finance commitment
      Holdback reserve
      Annual to rolling quarterly
      Live thresholds before overage
      Max variance 20 15 12
    KPIs and Benchmarking
      Internal teams compared
      External protect data
      KPI Library
      Avoidance needs baseline
    Unit Economics
      Cost over unit
      Resource efficiency metrics
      Business unit metrics
      Unit cost down is healthy
      TCO and fully loaded
    Savings vs Avoidance
      Savings cut run rate
      Avoidance prevents future spend
      Baseline before credit
```

## Cheat codes
- **« On explore, on promet, on s'engage »** → l'ordre de la chaîne : Planning & Estimating explore des scénarios what-if, Forecasting promet un coût pour le travail prévu, Budgeting engage le financement.
- **« Le driver, c'est le client qui pousse la facture »** → si la prévision s'appuie sur des utilisateurs actifs, des commandes ou des transactions, c'est du driver-based.
- **« On divise toujours par ce qu'on avait promis »** → (Forecast − Actual) ÷ **Forecast**, (Budget − Actual) ÷ **Budget** : la référence est au dénominateur, jamais le réel ; un résultat négatif signale un dépassement.
- **« Holdback = la roue de secours »** → une réserve hors périmètre documenté pour dépassements et erreurs de prévision ; on la réduit quand la route devient sûre (workloads stables).
- **« Le Run freine avant le mur »** → des seuils temps réel (alerte, approbation, throttle) se déclenchent avant le dépassement, avec une marge pour le retard des données de facturation.
- **« Coût en haut, valeur en bas »** → unit metric = coût ÷ unité ; facture ↑ et coût unitaire ↓ = croissance saine ; les deux ↑ = dérive.
- **« Les savings se voient sur la facture, l'avoidance jamais »** → savings = run rate existant qui baisse ; avoidance = dépense future qui n'arrive pas, à prouver par une baseline contrefactuelle.
- **« En interne on gamifie, en externe on protège »** → benchmark interne : classements et incitations ; externe : données agrégées, prix et remises protégés.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 20 / 15 / 12 % | Écart max **budget vs réel** en Crawl / Walk / Run (page Budgeting actuelle) | On resserre de 5 points, puis de 3 |
| Aucun | Seuil d'écart de la page **Forecasting actuelle** : chaque organisation fixe le sien (Product et Leadership) | |
| < 20 / < 10 / < 5 % | Page **Maturity Model** : exemple illustratif d'écart prévision vs réel | On divise par deux à chaque niveau |
| 5 | Capabilities du domaine, chacune avec **3** blocs d'activités | |
| 5 | Étapes de l'escalade d'un dépassement (alerte → optimisation → holdback → niveau supérieur ou Finance → Leadership) | |
| 5 | Exigences d'une avoidance crédible (baseline, demande, preuve, horizon, validation) | |
| 1 à 3 jours | Durée d'un trial run (« 1-3 days, perhaps ») | |
| CPI > 1 | Mieux que le plan (= 1 conforme, < 1 en retard) | Plus de valeur gagnée que de coût |
| ≤ 1,0 | Data Value Density : la maintenance coûte plus que le bénéfice | |
| 0,005 $ | Cost per API Call officiel : 1 200 $ ÷ 240 000 appels | |
| 150 % | AI Initiative ROI officiel : (50 000 − 20 000) ÷ 20 000 × 100 | |
| 2024 / 2026 | 2024 : fusion de deux domaines en Quantify Business Value ; 2026 : Benchmarking → KPIs & Benchmarking | |

> **Règle unique pour un écart de prévision** : si la question cite le **Maturity Model** ou si **10 %** figure dans les options → **20 / 10 / 5**. Si elle cite l'**ancienne page Forecasting** ou la page **Budgeting** → **20 / 15 / 12**.

#### Anciennes séries (approfondissement)

| Chiffre | Ce que c'était |
|---|---|
| 20 / 15 / 12 % | **Ancienne** page Forecasting : écart max prévision vs réel (mêmes chiffres que l'actuelle page Budgeting) |
| 5 % | **Ancienne** page Budget Management : en Run, on reste dans les 5 % du budget |
| ≥ 80 % / ≥ 90 % | **Ancienne** page Forecasting : part de coût alloué visée en Crawl / Run |

## Pièges d'examen
- « Le budget et la prévision, c'est pareil » → **faux** : la prévision est la promesse des propriétaires ; le budget est l'engagement de financement, construit à partir des prévisions.
- « Un écart favorable au budget est toujours une bonne nouvelle » → **faux** : un fort favorable signale un budget mal estimé et des fonds immobilisés.
- « Une hausse de la facture est toujours un problème » → **faux** : regarder le coût unitaire.
- « Le budget annuel fixe est la cible » → **faux** : Run = **trimestriel glissant** ; Walk = hybride.
- « En Run, on rapproche budget et réel en fin de mois » → **faux** : on agit **avant** le dépassement avec des seuils temps réel.
- « Compter l'évitement comme des économies » → **faux** : avoidance ≠ réduction du run rate ; exige une baseline documentée.
- « Le Forecasting impose 20/15/12 % » → **piège de version** : c'était l'**ancienne** page Forecasting ; aujourd'hui, 20/15/12 est sur la page **Budgeting** (budget vs réel) et Forecasting laisse chaque organisation fixer son seuil. Règle : Maturity Model ou 10 % dans les options → 20/10/5 ; ancienne page Forecasting ou Budgeting → 20/15/12.
- « Le benchmarking externe suffit pour juger la valeur » → **faux** : un input parmi d'autres, avec données sensibles protégées.
- « Attendre des données parfaites avant de définir des KPIs » → **faux** : affiner en continu.
- « Prévoir sur le coût facturé brut » → à éviter : données **amorties et ajustées des remises**.
- Diviser l'écart par le **réel** → **faux** : (Forecast − Actual) ÷ Forecast et (Budget − Actual) ÷ Budget ; seule la valeur absolue se compare au seuil.
- « En Run, on choisit la meilleure des trois méthodes de prévision » → **faux** : on **combine** rolling, trend-based et driver-based (Crawl = historique, Walk = rolling + trend).
- « Le cloud à la consommation est du CapEx » → **faux** : c'est de l'**OpEx** (dépense de la période) ; le CapEx crée un actif amorti, comme des serveurs achetés.
- « Le Planning & Estimating doit être très précis dès le départ » → **faux** : en Crawl, une estimation grossière suffit ; la maturité ajoute **fourchette et niveau de confiance**.
- « Coût par vCPU = business unit metric » → **faux** : c'est une resource efficiency metric ; business = cost to serve, coût par client ou par transaction.
- « Le cost to serve inclut les environnements de dev et de test » → **faux** : c'est le **cost to produce** ; le cost to serve commence à la mise en production.
- « Un coût indirect se rattache directement à une ressource » → **faux** : c'est la définition du **direct cost** ; l'indirect est une quote-part de dépense générale.
- « Le cost to serve sert à comparer des scopes différents » → prudence : la **tendance dans un même scope** est plus exploitable.

## Exercice pratique
**Durée : 45 min.** Scope « Plateforme de paiement » (data platform Databricks + Azure). Données fictives, coût amorti et ajusté des remises.

| Mois | Dépense (k€) | Transactions (millions) | Prévision (k€) | Budget (k€) |
|---|---|---|---|---|
| Janv. | 100 | 2,00 | 98 | 110 |
| Févr. | 108 | 2,25 | 105 | 110 |
| Mars | 115 | 2,50 | 112 | 115 |
| Avr. | 124 | 2,90 | 120 | 115 |
| Mai | 132 | 3,20 | 126 | 120 |
| Juin | 140 | 3,50 | 130 | 120 |

**Questions**
1. Calculez le coût unitaire (€ pour 1 000 transactions) de chaque mois, puis l'évolution janv. → juin de la dépense, du volume et du coût unitaire.
2. Le CFO dit : « La facture a augmenté de 40 % en six mois, c'est inacceptable. » Que répondez-vous, avec le vocabulaire du framework ?
3. Calculez pour juin : Forecast Accuracy Rate (formule officielle), Budget vs Actual, Budget vs Forecast. Quel niveau de maturité l'écart budget/réel de juin respecte-t-il ?
4. Calculez la variance budgétaire cumulée sur le semestre et le burn rate mensuel moyen.
5. Classez chaque action en **savings** (réduction du run rate) ou **cost avoidance** :
   - a) Rightsizing d'un cluster Databricks existant : 20 k€ → 14 k€ par mois.
   - b) Avant le lancement d'un nouveau projet, choix d'un tier de stockage froid : estimation 10 k€ → 6 k€ par mois.
   - c) Achat d'un commitment discount (réservation) sur un usage stable existant : −8 k€ par mois.
   - d) Anomalie détectée et corrigée en 2 jours ; elle aurait coûté 15 k€ d'ici la fin du mois.
6. Quelle méthode de prévision pour : (i) l'entrepôt de reporting interne, stable depuis 2 ans ; (ii) la plateforme de paiement, dont le marketing prévoit +60 % de transactions au S2 ; (iii) l'ensemble du portefeuille, re-prévu chaque mois sur 12 mois glissants ?

<details><summary>Solution détaillée</summary>

**1. Coût unitaire** = dépense ÷ (transactions ÷ 1 000)

| Mois | Calcul | € / 1 000 tx |
|---|---|---|
| Janv. | 100 000 ÷ 2 000 | 50,00 |
| Févr. | 108 000 ÷ 2 250 | 48,00 |
| Mars | 115 000 ÷ 2 500 | 46,00 |
| Avr. | 124 000 ÷ 2 900 | 42,76 |
| Mai | 132 000 ÷ 3 200 | 41,25 |
| Juin | 140 000 ÷ 3 500 | 40,00 |

Dépense : +40 % (100 → 140). Volume : +75 % (2,0 → 3,5). Coût unitaire : **−20 %** (50 → 40).

**2. Réponse au CFO** : la dépense totale seule ne dit rien de la valeur (Unit Economics). Le volume croît plus vite que la dépense : le coût par 1 000 transactions baisse de 20 % → **économies d'échelle**, croissance saine. *Rising costs are not always negative if proportionally more business value is being delivered.* Il y aurait dérive (*runaway cost driver*) si le coût unitaire montait aussi. Proposition : faire de ce coût unitaire un KPI suivi avec une cible par scope.

**3. Juin**
- Forecast Accuracy Rate = (130 − 140) ÷ 130 = **−7,7 %** (réel au-dessus de la prévision de 7,7 % ; avec la convention (A − F) ÷ F : +7,7 %).
- Budget vs Actual = (120 − 140) ÷ 120 = **−16,7 %** (défavorable).
- Budget vs Forecast = (120 − 130) ÷ 120 = **−8,3 %** : la prévision annonçait déjà un dépassement → il fallait alerter et lancer l'escalade (holdback) **avant** la fin du mois.
- 16,7 % > 15 % (Walk) et > 12 % (Run), mais ≤ 20 % → seulement **Crawl**.

**4. Semestre**
- Dépense cumulée = 100 + 108 + 115 + 124 + 132 + 140 = **719 k€** ; budget cumulé = 110 + 110 + 115 + 115 + 120 + 120 = **690 k€**.
- Budget vs Actual = (690 − 719) ÷ 690 = **−4,2 %** : dans le seuil Run sur le semestre ; le problème est la **tendance** des derniers mois.
- Burn rate moyen = 719 ÷ 6 = **119,8 k€/mois**, contre 115 k€/mois de budget moyen.

**5. Classement**
- a) **Savings** : baisse du run rate existant (6 k€/mois) par une action directe (usage optimization).
- b) **Cost avoidance** : dépense future qui n'a jamais existé ; à documenter avec la baseline « 10 k€ estimés » (Planning & Estimating).
- c) **Savings** : rate optimization sur une dépense existante (8 k€/mois).
- d) **Cost avoidance** : dépense future évitée (KPI *Anomaly-Detected Cost Avoidance*) ; contrefactuel = 15 k€ projetés.

**6. Méthodes**
- (i) **Trend-based** (historique stable).
- (ii) **Driver-based** : le coût suit le business driver « transactions » ; avec 40 €/1 000 tx et 3,5 M × 1,6 = 5,6 M tx/mois → ≈ 224 k€/mois, à corriger des économies d'échelle attendues.
- (iii) **Rolling forecast**. En Run, on combine les trois.
</details>

## Questions d'entraînement

**Q1** *(Planning & Estimating)* — Before approving a new analytics platform, engineering wants to compare the cost and value of three candidate architectures, including a short trial deployment in a sandbox. Which FinOps capability does this activity represent?
- A. Forecasting
- B. Planning & Estimating
- C. Budgeting
- D. Unit Economics

<details><summary>Réponse</summary>**B.** Explorer plusieurs scénarios *what-if* avant décision, y compris par un trial run, c'est Planning & Estimating. A : la prévision modélise le coût du travail **déjà prévu**, pas des options alternatives. C : le budget engage un financement, il ne compare pas des architectures. D : les unit metrics peuvent nourrir l'estimation, mais l'activité décrite est une estimation de scénarios.</details>

**Q2** *(Forecasting)* — Which forecasting approach characterizes an organization at the Run maturity level?
- A. Forecasts based primarily on historical spending, updated manually
- B. A static annual forecast reconciled at year end
- C. A combination of rolling, trend-based, and driver-based models using discount-adjusted, amortized data
- D. Forecasts produced only by Finance without Engineering input

<details><summary>Réponse</summary>**C.** La page Forecasting décrit le Run comme une combinaison rolling + trend-based + driver-based, sur des données amorties et ajustées des remises. A : c'est le Crawl. B : une prévision statique est le contraire d'un modèle rolling. D : l'absence d'Engineering est un indicateur Crawl.</details>

**Q3** *(Forecasting, calcul)* — A team forecast $200,000 of cloud spend for the quarter. Actual spend was $230,000. Using the Forecast Accuracy Rate (Spend) formula, what is the variance?
- A. −15 %
- B. −13 %
- C. +13 %
- D. −30 %

<details><summary>Réponse</summary>**A.** (Forecast − Actual) ÷ Forecast = (200 000 − 230 000) ÷ 200 000 = −15 % : le réel dépasse la prévision de 15 %. B et C : on a divisé par le réel (30 000 ÷ 230 000 ≈ 13 %), or on divise par la **prévision**. D : confusion entre l'écart en dollars (30 000) et le pourcentage.</details>

**Q4** *(Unit Economics, calcul)* — Monthly spend for an e-commerce service grew from $80,000 to $100,000 while orders grew from 400,000 to 625,000. What is the best interpretation?
- A. Spend is up 25 %, so the team must cut costs immediately
- B. Cost per order fell from $0.20 to $0.16, a 20 % improvement indicating economies of scale
- C. Cost per order rose from $0.16 to $0.20, indicating a runaway cost driver
- D. Unit cost cannot be assessed without external benchmarks

<details><summary>Réponse</summary>**B.** 80 000 ÷ 400 000 = 0,20 $ ; 100 000 ÷ 625 000 = 0,16 $ → −20 %. La dépense monte mais le coût unitaire baisse : croissance saine. A : réaction « coupez tout » contraire au principe de valeur business. C : calcul inversé. D : la tendance dans un même scope suffit ; elle est même plus exploitable qu'une comparaison externe.</details>

**Q5** *(Budgeting)* — According to the FinOps Framework, what best distinguishes a budget from a forecast?
- A. A budget is the organization's commitment to fund owners at a set level; a forecast is the owners' model and promise of the cost and value of planned work
- B. A budget is calculated by Engineering; a forecast is set by Leadership
- C. They are the same artifact at different maturity levels
- D. A forecast is fixed for the fiscal year; a budget is updated monthly

<details><summary>Réponse</summary>**A.** La page Budgeting oppose l'engagement de financement (budget) et la promesse des propriétaires de délivrer de la valeur pour cette dépense (forecast) ; le budget se construit à partir des prévisions. B : c'est la Finance qui compile les budgets. C : ce sont deux capabilities distinctes. D : c'est l'inverse : la prévision est mise à jour (rolling), et le budget va de l'annuel vers le trimestriel glissant.</details>

**Q6** *(Budgeting)* — A product team expects to exceed its quarterly budget because of an unplanned load test. After investigating and optimizing, what is the next step in the framework's escalation process?
- A. Immediately ask Leadership for a new annual budget
- B. Request holdback funding from the budget owner
- C. Stop all workloads until the next budget cycle
- D. Reclassify the overage as cost avoidance

<details><summary>Réponse</summary>**B.** Escalade : alerte de seuil → analyse et optimisation → **demande de holdback au propriétaire du budget** → propriétaire supérieur ou Finance → Leadership. A : on saute des étapes ; Leadership intervient en dernier. C : couper sans analyse est contraire à la recherche de valeur. D : un dépassement n'est pas de l'avoidance, et ce serait masquer l'écart.</details>

**Q7** *(KPIs & Benchmarking)* — An engineering lead claims $50,000 in "cost avoidance" from redesigning a pipeline. At Walk maturity, what must exist before this claim is credited?
- A. A vendor invoice showing a lower bill than last month
- B. A documented baseline and counterfactual defined before the intervention
- C. Approval from Procurement
- D. An external benchmark from a peer company

<details><summary>Réponse</summary>**B.** En Walk, baseline et contrefactuel sont documentés **avant** de créditer une avoidance (en Run, ils sont aussi validés après coup). A : une facture en baisse traduit une réduction du run rate (savings) ; l'avoidance porte sur une dépense future qui n'apparaît pas sur la facture. C : Procurement n'est pas le garant de la mesure. D : un benchmark externe ne prouve pas l'effet d'une intervention interne.</details>

**Q8** *(KPIs & Benchmarking)* — A FinOps team wants to compare its cost-per-customer KPI with other companies in its industry. What is the most important consideration?
- A. Share detailed pricing and discount data so the comparison is precise
- B. Only internal benchmarking is allowed by the FinOps Framework
- C. Protect pricing, usage, and other commercially sensitive information, using aggregated data through appropriate channels
- D. Wait until perfect data is available before benchmarking

<details><summary>Réponse</summary>**C.** Le benchmarking externe doit protéger les données sensibles, avec des données agrégées et des canaux encadrés (communauté FinOps Foundation, State of FinOps, analystes). A : c'est précisément ce qu'il faut protéger. B : le framework encourage aussi le benchmarking externe. D : le framework dit de ne pas attendre une information parfaite et d'affiner en continu.</details>

**Q9** *(KPIs & Benchmarking / Unit Economics)* — Which action is an example of cost avoidance rather than cost savings?
- A. Rightsizing over-provisioned VMs, reducing daily spend from $100 to $40
- B. Purchasing a commitment discount for existing steady-state usage
- C. Upgrading aging software to prevent future extended-support fees
- D. Decommissioning an unused development environment

<details><summary>Réponse</summary>**C.** Le glossaire FinOps prend exactement cet exemple : agir pour éviter une dépense future. A, B, D : réductions du **run rate** existant par une action directe (rightsizing, achat de remises, décommissionnement), donc des savings / run rate reductions.</details>

**Q10** *(Budgeting, calcul)* — A business unit had a quarterly budget of $500,000 and actual spend of $570,000. Using the Budgeting capability's maximum variance by maturity level (Crawl 20 %, Walk 15 %, Run 12 %), which level does this result satisfy at best?
- A. Run
- B. Walk
- C. Crawl only
- D. None of them

<details><summary>Réponse</summary>**B.** (500 000 − 570 000) ÷ 500 000 = −14 % → |14 %| ≤ 15 % (Walk) mais > 12 % (Run). A : 14 % dépasse 12 %. C : Crawl est respecté, mais Walk aussi ; la question demande le meilleur niveau. D : faux, 14 % < 20 %. (Diviser par le réel, 70 000 ÷ 570 000 ≈ 12,3 %, donnerait aussi Walk, mais la formule officielle divise par le **budget**.)</details>

**Q11** *(Unit Economics, terminologie)* — A team tracks the total monthly cost of its development and test environments and compares it across teams. Which FinOps term describes this measure?
- A. Cost to serve
- B. Cost to produce
- C. Contribution margin
- D. Cost of goods sold

<details><summary>Réponse</summary>**B.** La terminologie FinOps définit le *cost to produce* comme le coût total des workloads **hors production**, comparé entre équipes. A : le *cost to serve* commence à la mise en production. C : revenu − coûts variables. D : coûts directement liés au revenu de la période, donc surtout la production.</details>

**Q12** *(Termes finance)* — A company moves a workload from purchased data-center servers to on-demand public cloud. How does the accounting nature of the spend typically change?
- A. From OpEx to CapEx
- B. From CapEx to OpEx
- C. From fixed to indirect cost
- D. It does not change

<details><summary>Réponse</summary>**B.** L'achat de serveurs est capitalisé (**CapEx** : un actif amorti dans le temps) ; la consommation cloud est une dépense de la période (**OpEx**). A : c'est l'inverse. C : fixe/variable et direct/indirect sont deux axes différents. D : faux, d'où les frustrations de la Finance avec les « modèles CapEx/OpEx hérités ».</details>

## Auto-test
1. Quelle capability compare plusieurs scénarios « what-if » avant une décision d'architecture ?
<details><summary>Réponse</summary>Planning & Estimating (menée par Engineering avec le soutien du FinOps). En Run, chaque estimation porte une fourchette et un niveau de confiance explicites.</details>

2. Qu'est-ce qu'un holdback ?
<details><summary>Réponse</summary>Un financement accordé au propriétaire du budget au-delà du périmètre documenté, réservé aux changements, dépassements, erreurs de prévision et petites corrections. Il se réduit quand les workloads se stabilisent, et on le récupère pour un usage productif une fois les risques compris.</details>

3. Quelle méthode de prévision est caractéristique du niveau Run ?
<details><summary>Réponse</summary>La combinaison rolling + trend-based + driver-based, qui inclut les opportunités d'usage optimization, sur des données amorties et ajustées des remises, avec flux automatisé vers la comptabilité.</details>

4. Donnez un exemple de resource efficiency metric et un exemple de business unit metric.
<details><summary>Réponse</summary>Resource efficiency : coût par Go stocké, par vCPU, par siège utilisé ou par token. Business unit : cost to serve, coût par client, par transaction ou par dossier résolu.</details>

5. Quelle précaution pour le benchmarking externe ?
<details><summary>Réponse</summary>Protéger les prix, l'usage et les autres informations commerciales sensibles ; préférer des données agrégées et des canaux encadrés (communauté FinOps Foundation, State of FinOps, analystes).</details>

## Sources
- https://www.finops.org/framework/domains/quantify-business-value/
- https://www.finops.org/framework/capabilities/planning-estimating/
- https://www.finops.org/framework/capabilities/forecasting/
- https://www.finops.org/framework/previous-capabilities/forecasting/ (ancienne version : seuils 20/15/12 et tableau des méthodes)
- https://www.finops.org/framework/capabilities/budgeting/
- https://www.finops.org/framework/previous-capabilities/budget-management/ (ancienne version : Run dans les 5 %)
- https://www.finops.org/framework/capabilities/kpis-benchmarking/
- https://www.finops.org/framework/capabilities/unit-economics/
- https://www.finops.org/assets/terminology/ (cost to produce / cost to serve, direct / indirect cost, CapEx / OpEx, COGS, demand driver, BvA)
- https://www.finops.org/wg/finops-kpis/ (FinOps KPI Library)
- https://www.finops.org/kpi/percentage-variance-of-budgeted-vs-actual-csp-cloud-spend/
- https://www.finops.org/insights/2024-finops-framework/
- https://www.finops.org/insights/2026-finops-framework/

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
