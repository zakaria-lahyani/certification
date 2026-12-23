# Stickers — FinOps Certified Practitioner (FOCP)

> Un post-it par topic : ce qu'il y a à apprendre, ce qu'il ne faut pas oublier. Une minute par sticker. Le détail est dans chaque topic.

| # | Topic | Poids |
|---|---|---|
| [01](#topic-01) | Définition, principes, scopes et personas | ~14/50 (estimé) |
| [02](#topic-02) | Phases et modèle de maturité | ~6/50 (estimé) |
| [03](#topic-03) | Understand Usage & Cost | ~9/50 (estimé) |
| [04](#topic-04) | Quantify Business Value | ~7/50 (estimé) |
| [05](#topic-05) | Optimize Usage & Cost | ~8/50 (estimé) |
| [06](#topic-06) | Manage the FinOps Practice | ~6/50 (estimé) |

---

<a id="topic-01"></a>
## 01 · Définition, principes, scopes et personas

> **Le principe** : le FinOps maximise la valeur de la technologie : chaque équipe possède son usage, une fonction centrale outille et pilote l'achat des engagements (Procurement négocie les contrats), tous décident ensemble.

```mermaid
mindmap
  root((Fondations FinOps))
    Définition et principes
      Réciter la définition orientée valeur
      Relier un symptôme au principe
      Concilier ownership et enabled centrally
    Scopes et catégories
      Partir des Five whys
      Distinguer scope et catégorie
      Citer les 7 catégories
    Core personas
      Dire qui consomme achète décide
      Situer Product côté valeur
    Allied personas
      Classer core ou allied
      Choisir ITAM pour les licences
    Modèles d'équipe
      Choisir centralized distributed ou hub
      Lancer un programme Champions
```

**À ne pas oublier**
- Le but n'est pas de réduire la facture : **maximiser la valeur business de la technologie**.
- Principes **non classés** ; *enabled centrally* ne centralise que **rate, commitments, remises** : le FinOps central mène, avec Procurement et Leadership.
- Un scope suit une **décision business**, jamais un compte, un abonnement ou un fournisseur ; il peut chevaucher d'autres scopes.
- **7** catégories, liste ouverte, **5** pages dédiées ; Public Cloud, SaaS et Data Center étaient les scopes **2025**.
- **6** core, **5** allied (3 IT + 2 S) : Security et ITAM sont **allied**, Procurement et Product sont **core**.
- **Aucune progression officielle** entre modèles d'équipe : Centralized = **toute maturité**, Hub and spoke = **medium to high**.
- Champions **sélectionnés** dans un **programme formel** ; rattachement surtout **CTO/CIO (78 %)**, aucune règle imposant le CFO.

**Phrase-clé** : « Le syndic achète le gaz en gros, chaque locataire règle son chauffage »

→ [Topic complet](topics/01-principes-scopes-personas.md)

---

<a id="topic-02"></a>
## 02 · Phases et modèle de maturité

> **Le principe** : on boucle Inform (voir), Optimize (choisir), Operate (faire) sur chaque capability, et on ne la fait mûrir que si la valeur business le justifie.

```mermaid
mindmap
  root((Phases et maturité))
    Inform Optimize Operate
      Classer un verbe voir choisir faire
      Situer détection et réponse anomalie
      Séparer usage et rate
    Cycle itératif
      Boucler vite et souvent
      Commencer petit puis élargir
    Crawl Walk Run
      Reconnaître les marqueurs par niveau
      Ranger les séries 70 85 90
      Distinguer prévision et budget
    Maturité cible
      Fixer la cible par besoin
      Refuser Run partout
    Assessment
      Auto-évaluer l'équipe FinOps d'abord
      Noter 5 lenses sur 4
      Prioriser le plus grand écart
```

**À ne pas oublier**
- Optimize **identifie et priorise** sans exécuter ; **Operate** met en œuvre. Détecter une anomalie = **Inform**, y répondre = **Operate**.
- Phases **itératives**, sans ordre imposé ni fin : finir Inform à 100 % avant d'optimiser est **faux**.
- *Informed ignoring* = **Walk**, pas Crawl ; *low hanging fruit* = **Crawl** ; *automation is the preferred approach* = **Run**.
- Alloué **70/85/90 %**, couverture **60/75/80 %**, écart prévision **20/10/5 %** ; écart budget **20/15/12 %** (page Budgeting).
- Maturité évaluée **par capability et target group** ; jamais **Run partout**, ni cible = **score actuel + 1**.
- Assessment : **5 lenses × 0 à 4 = 20** ; cible fixée **avant** la notation ; cadence **1, 2 à 4, 4** par an.

**Phrase-clé** : « Le besoin fixe la cible, pas le score »

→ [Topic complet](topics/02-phases-maturite.md)

---

<a id="topic-03"></a>
## 03 · Understand Usage & Cost

> **Le principe** : avant d'optimiser, il faut voir : collecter et normaliser les coûts, les rattacher à un propriétaire, les rendre lisibles, repérer l'inattendu.

```mermaid
mindmap
  root((Understand Usage and Cost))
    Data Ingestion
      Dimensionner selon la maturité actuelle
      Mesurer la fraîcheur des données
    FOCUS
      Choisir BilledCost ou EffectiveCost
      Classer une ChargeCategory
      Repérer une Correction
    Allocation
      Combiner hiérarchie et tags
      Choisir une méthode de partage
      Imposer les tags dès la création
    Showback vs Chargeback
      Montrer toujours imputer si exigé
      Situer Invoicing and Chargeback
    Reporting and Analytics
      Afficher estimé contre réel
      Indiquer la base de coût
    Anomaly Management
      Dérouler Detect Enable Manage
      Corriger ajuster ou documenter
```

**À ne pas oublier**
- **BilledCost** pour rapprocher la facture ; **EffectiveCost** (amorti) pour allouer, showback, forecast ; achat d'engagement = **0 en Effective**.
- ChargeCategory : **5** valeurs (Usage, Purchase, Tax, Credit, Adjustment) ; ChargeClass **Correction** seulement si la période est **déjà close**.
- Showback **toujours requis**, chargeback si la compta l'exige, **aucun plus mature** ; chargeback = capability **Invoicing & Chargeback** (Manage).
- **Informed ignore** = budget central **explicite**, légitime en Crawl ; équipes de tailles très différentes → **proportional**, pas even split.
- Tagging compliance **> 90 %**, pas 100 % ; validation de la répartition = **100 %** ; données fournisseurs **au moins une fois par jour**.
- Alertes budget mensuelles seules = **Crawl** ; un **lancement prévu** déclenche aussi une alerte ; issue possible : **ajuster le coût attendu**.
- FOCUS = **spécification**, pas un outil ; version **1.5** ; **ServiceProviderName** remplace ProviderName depuis la **1.3**.

**Phrase-clé** : « Le miroir de l'engagement : l'achat vaut 0 en Effective, l'usage couvert vaut 0 en Billed »

→ [Topic complet](topics/03-understand-usage-cost.md)

---

<a id="topic-04"></a>
## 04 · Quantify Business Value

> **Le principe** : montrer que chaque euro technologique produit la valeur attendue : on estime, prévoit et budgète la dépense, puis on la rapporte à la valeur.

```mermaid
mindmap
  root((Quantify Business Value))
    Planning and Estimating
      Comparer des scénarios what if
      Donner fourchette et confiance
    Forecasting
      Choisir trend driver ou rolling
      Calculer Forecast Accuracy Rate
    Budgeting
      Distinguer budget et prévision
      Escalader via le holdback
      Poser des seuils temps réel
    KPIs and Benchmarking
      Comparer en interne et externe
      Protéger les données sensibles
    Unit Economics
      Diviser le coût par unité
      Classer resource ou business metric
      Lire facture et coût unitaire
    Savings vs Avoidance
      Distinguer run rate et futur
      Exiger une baseline contrefactuelle
```

**À ne pas oublier**
- On divise par **la référence** : (Forecast − Actual) ÷ **Forecast**, (Budget − Actual) ÷ **Budget** ; négatif = dépassement.
- **20/15/12 %** = budget vs réel (**Budgeting**, ancienne page Forecasting) ; Maturity Model ou 10 % dans les options → **20/10/5**.
- Run = **rolling + trend + driver combinés**, budget **trimestriel glissant**, **seuils temps réel avant** le dépassement.
- Écart budget **fortement favorable** = pas idéal : fonds immobilisés, budget mal estimé.
- Facture en hausse et coût unitaire en baisse = **croissance saine** ; coût par vCPU = **resource efficiency**, pas business metric.
- Avoidance ≠ savings : **pas une baisse du run rate**, exige une **baseline contrefactuelle** documentée (**5** exigences).
- **Cost to serve** = production ; **cost to produce** = dev et test ; cloud à la consommation = **OpEx**, pas CapEx.

**Phrase-clé** : « Coût en haut, valeur en bas »

→ [Topic complet](topics/04-quantify-business-value.md)

---

<a id="topic-05"></a>
## 05 · Optimize Usage & Cost

> **Le principe** : Coût = quantité × taux : Engineering réduit la quantité, l'équipe FinOps centrale baisse le taux, sans engager ce qui va disparaître.

```mermaid
mindmap
  root((Optimize Usage and Cost))
    Architecting and Placement
      Documenter le trade off model
      Chiffrer les transition states
    Usage Optimization
      Choisir rightsizing scheduling ou autoscaling
      Appliquer des value thresholds
      Calculer le COIN
    Rate Optimization
      Choisir resource ou spend based
      Distinguer coverage et utilization
      Calculer ESR et break even
      Couvrir la base stable
    Licensing and SaaS
      Repérer le shelfware
      Négocier avant la signature
    Sustainability
      Classer Scopes 1 2 3
      Montrer engagement contre carbone
```

**À ne pas oublier**
- Usage = **Engineering** ; rate = **FinOps central, avec Procurement et Leadership** ; accord d'entreprise négocié par **Procurement**.
- Plus c'est rigide, plus c'est remisé : **3 ans > 1 an**, **resource > spend-based**, **standard > convertible**.
- Repères **80 / 9 / 10** : utilisation ~80 %, break-even **< 9 mois**, ROI **> 10 %** ; achats **étalés sur l'année**.
- Break-even avec le **taux payé** : 12 × 0,60 = **7,2 mois** pour 40 % de remise ; ESR presque toujours **inférieur à la remise**.
- Viser **100 % de couverture** fait baisser l'ESR ; ne pas attendre la fin du rightsizing pour s'engager.
- **True-up sans true-down** ; rightsizing n'est **pas une capability** ; le spot compte en rate **ou** en usage.
- PUE **1,0 = idéal** ; carbon intensity = carbone **par unité d'énergie**, pas par euro dépensé.

**Phrase-clé** : « Coût = Quantité × Taux »

→ [Topic complet](topics/05-optimize-usage-cost.md)

---

<a id="topic-06"></a>
## 06 · Manage the FinOps Practice

> **Le principe** : le domaine organise la pratique : un sponsor fixe le cap, une petite équipe forme et outille, des règles proportionnées au risque guident, la Finance impute, et chaque équipe reste propriétaire de son usage.

```mermaid
mindmap
  root((Manage the FinOps Practice))
    Diriger
      Obtenir un sponsor exécutif
      Rendre le FinOps input obligatoire
      Auto-évaluer peu de capabilities
    Équipe
      Choisir la forme d'équipe
      Documenter le modèle de décision
      Former toutes les personas
    Règles et argent
      Choisir guideline guardrail ou automation
      Estimer puis faire le true up
      Trancher une contestation de BU
    Outils et voisins
      Cartographier besoins puis comparer outils
      Choisir natif tiers ou interne
      Coordonner ITAM ITSM ITFM existants
```

**À ne pas oublier**
- **8** capabilities en **4 paires** ; framework : **22 = 4 + 5 + 5 + 8** ; **Executive Strategy Alignment** est **nouvelle en 2026**.
- **Onboarding Workloads** est **retirée** ; *Establishing FinOps Culture* et *Decision & Accountability Structure* → **FinOps Practice Operations**.
- Facture **3 à 12 jours** après le mois : **estimation puis true-up**, sans attendre la facture définitive.
- Une BU qui conteste n'obtient **pas d'exception** : on révise la règle **FinOps + Finance** pour toutes les BU.
- **Guidelines** quand le contexte varie ; **guardrails** pour les décisions répétitives **à faible valeur** ; trop de blocages freinent l'innovation.
- Certifications : **Engineer** pour Engineering, **Practitioner** pour les autres personas ; en Run, formation **requise pour toutes les personas**.
- Intersecting Disciplines : **coordonner** là où la discipline existe, **sans la créer** ni lui imposer ses processus.

**Phrase-clé** : « Sponsor d'abord, outil après »

→ [Topic complet](topics/06-manage-finops-practice.md)

---
