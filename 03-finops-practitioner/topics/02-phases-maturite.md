# Phases (Inform, Optimize, Operate) et modèle de maturité (Crawl, Walk, Run)
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md)

## Fiches détaillées par sujet
- [Inform : Visibility & Allocation](02-phases-maturite/01-inform.md) — capabilities citées, allocation, prévisions, benchmarks, unit metrics, validation de l'impact
- [Optimize : Rates & Usage](02-phases-maturite/02-optimize.md) — identifier les options, usage (Engineering) vs rate (Procurement + Leadership), priorisation et backlog
- [Operate : Continuous Improvement & Usage](02-phases-maturite/03-operate.md) — mise en œuvre, culture de la responsabilité, maturation des capabilities, rebouclage
- [Le cycle itératif (FinOps Lifecycle)](02-phases-maturite/04-lifecycle.md) — vite et souvent, commencer petit, analysis paralysis, équipes dans des phases différentes
- [Le modèle de maturité Crawl, Walk, Run](02-phases-maturite/05-maturity-model.md) — caractéristiques officielles, KPIs 70-85-90 / 60-75-80 / 20-10-5, exemples par capability
- [Choisir la maturité cible](02-phases-maturite/06-target-maturity.md) — la valeur business décide, pas de Run partout, cible par capability et target group
- [FinOps Assessment](02-phases-maturite/07-assessment.md) — capability, 3 activités, cycle Define/Measure/Analyze/Act, 5 lenses notées de 0 à 4, cadence

## Ce qu'il faut maîtriser

### Les 3 phases (FinOps Phases)
On pratique le FinOps en **travaillant les capabilities du framework de façon itérative à travers 3 phases**. Les membres d'une équipe FinOps peuvent travailler sur **des phases différentes, ou à une cadence différente**.

| Phase | Sous-titre officiel (page actuelle) | Définition officielle (paraphrase) | But | Activités / capabilities citées |
|---|---|---|---|---|
| **Inform** | *Visibility & Allocation* | Examiner les données de **coût, d'usage et d'efficacité** de la technologie pour comprendre l'état actuel | Une allocation exacte et des rapports fiables ; rester dans le budget, prévoir dépenses et coûts carbone, éviter les surprises ; se comparer (benchmarks) ; KPIs et unit metrics | Data Ingestion, Allocation, Reporting & Analytics, Forecasting, Unit Economics |
| **Optimize** | *Rates & Usage* | **Identifier les opportunités** d'améliorer l'efficacité et la valeur, à partir de la vue construite en Inform | **Identifier et documenter une liste d'options** d'optimisation | Rightsizing, changements d'architecture, élimination du gaspillage ; côté SaaS/licences : contrats, consolidation fournisseurs, suppression des licences inutilisées |
| **Operate** | *Continuous Improvement & Usage* | **Mettre en œuvre** les changements identifiés en Optimize | **Appliquer de façon itérative** les stratégies d'optimisation et affiner les workflows | Agir sur les options priorisées, faire mûrir ou ajouter des capabilities, faire évoluer les opérations FinOps |

Points de détail (page Phases) :
- **Inform** : il faut **y revenir en permanence**. Le cloud, le SaaS et l'IA ont des prix élastiques et des remises complexes ; c'est aussi en Inform qu'on **vérifie l'impact des optimisations**.
- **Optimize** :
  - *Usage optimization* = **consommer moins** de ressources pour un résultat acceptable → surtout **Engineering** ;
  - *Rate optimization* = **payer un juste prix** pour ce dont on a besoin → **Procurement + Leadership** ;
  - les options peuvent **entrer en concurrence** : un processus de priorisation **fondé sur des critères** retient les plus utiles, le reste va dans un **backlog** pour les cycles suivants.
- **Operate** :
  - même une petite action change les **unit metrics** et la valeur produite ;
  - le succès repose sur une **culture de la responsabilité** (*culture of accountability*) : Engineering, Finance et business collaborent, et les décisions se prennent **à tous les niveaux** ;
  - Operate ne se limite pas à ajuster l'usage ou les taux : on peut aussi **faire mûrir ou ajouter des capabilities**, ou **faire évoluer l'organisation FinOps** ;
  - on **reboucle** en continu sur Inform et Optimize.

> ⚠️ **Sous-titre d'Operate** : la page finops.org actuelle (et Microsoft Learn, mis à jour en 2025) affiche ***Continuous Improvement & Usage***. Certains supports de cours plus anciens écriraient *Continuous Improvement & Operations*. Je n'ai trouvé aucune source en ligne pour cette formulation **(à vérifier)**. Inform = *Visibility & Allocation* et Optimize = *Rates & Usage* sont confirmés, et ces deux sous-titres n'ont pas changé. Retiens surtout le fond : **Operate = mettre en œuvre + amélioration continue**.

### Le cycle itératif
- On parcourt les phases **vite et souvent** : des actions rapides à cadence régulière évitent la **paralysie par l'analyse** (*analysis paralysis*).
- On **commence petit**, puis on fait grandir la taille et le périmètre des actions.
- Objectif : affiner les stratégies, mesurer les résultats et créer des routines qui **raccourcissent chaque cycle**.
- Une organisation peut être **dans plusieurs phases à la fois** (une équipe en Inform sur l'IA, une autre en Operate sur le cloud public).
- **Entrer par n'importe quelle phase** : la page Phases ne le dit pas mot pour mot. En revanche, la page Framework décrit un cadre *« flexible and non-prescriptive »* qui permet de commencer là où le besoin est le plus fort, et Microsoft Learn précise que les phases *« don't need to follow a strict sequence »*. Pour l'examen : **pas d'ordre imposé, pas de « fin »**.

### « Quelle phase ? » : classer une activité

| Activité | Phase | Indice |
|---|---|---|
| Ingérer les données de facturation (FOCUS) dans un entrepôt | **Inform** | données, visibilité |
| Définir une stratégie de tags et allouer les coûts par équipe | **Inform** | allocation |
| Publier un dashboard de coûts par produit | **Inform** | reporting |
| Calculer le coût par transaction / par client | **Inform** | unit metrics |
| Comparer les dépenses entre équipes internes ou avec des pairs | **Inform** | benchmarking |
| Prévoir la dépense du trimestre prochain | **Inform** | forecasting |
| Vérifier qu'une optimisation a bien réduit les coûts | **Inform** | valider l'impact |
| Détecter un pic de coût inattendu (anomalie) | **Inform** | visibilité (la *réponse* à l'anomalie relève d'Operate) |
| Repérer les VM sous-utilisées et lister les recommandations de rightsizing | **Optimize** | identifier des options |
| Analyser la couverture des engagements et proposer un achat de savings plans | **Optimize** | rate optimization (option) |
| Identifier les licences SaaS inutilisées | **Optimize** | gaspillage SaaS |
| Évaluer une migration vers une architecture serverless | **Optimize** | architecture (option) |
| Prioriser les options selon des critères et mettre le reste au backlog | **Optimize** | liste documentée d'options |
| Préparer la renégociation d'un contrat fournisseur | **Optimize** | rate (Procurement) |
| Exécuter le rightsizing validé en production | **Operate** | mise en œuvre |
| Acheter les engagements validés | **Operate** | mise en œuvre |
| Mettre en place une policy qui bloque les ressources sans tags | **Operate** | gouvernance appliquée |
| Automatiser l'arrêt des environnements de dev la nuit | **Operate** | action automatisée |
| Lancer un programme de formation FinOps pour les ingénieurs | **Operate** | culture, enablement |
| Nommer des FinOps Champions dans chaque BU | **Operate** | culture de la responsabilité |
| Faire évoluer une capability de Crawl à Walk | **Operate** | faire mûrir les capabilities |
| Réorganiser l'équipe FinOps et ses rituels | **Operate** | faire évoluer les opérations FinOps |

Règle d'or : **comprendre / mesurer → Inform** · **identifier / recommander / prioriser → Optimize** · **exécuter / institutionnaliser / changer l'organisation → Operate**.

### Phases ↔ domaines et capabilities
- Les **domaines** sont les **résultats** visés par une pratique FinOps ; les **capabilities** décrivent **comment** les atteindre (page Framework).
- Les phases ne sont **pas** des domaines : **chaque capability peut passer par les 3 phases**, et on fait tourner le cycle *sur* des capabilities.
- Le framework **ne publie pas de correspondance officielle** entre phases et domaines. Voici une lecture pédagogique, utile pour les questions de scénario :

| Domaine | Affinité de phase | Pourquoi |
|---|---|---|
| Understand Usage & Cost | surtout **Inform** | Data Ingestion, Allocation, Reporting & Analytics sont cités en Inform |
| Quantify Business Value | **Inform** (puis Operate) | Forecasting et Unit Economics sont cités en Inform |
| Optimize Usage & Cost | **Optimize** (identifier), **Operate** (exécuter) | usage et rate optimization |
| Manage the FinOps Practice | surtout **Operate** | culture, gouvernance, faire mûrir la pratique |

### Le modèle de maturité Crawl / Walk / Run
- Le FinOps est itératif : la maturité d'une activité, d'une capability ou d'un domaine **s'améliore par la répétition**.
- Le modèle Crawl/Walk/Run permet de *« start small, and grow in scale, scope, and complexity as business value warrants »*.
- La maturité s'évalue **par capability** (et par *target group* : BU, équipe, scope), **pas** pour l'organisation entière d'un seul coup.

| Niveau | Caractéristiques (page Maturity Model) | Exemples de KPIs publiés |
|---|---|---|
| **Crawl** | Très peu de reporting et d'outillage · les mesures montrent seulement les bénéfices qu'apporterait la maturation · **KPIs basiques** · processus et policies basiques · capability comprise mais **pas suivie par toutes les grandes équipes** · plans centrés sur les ***low hanging fruit*** | Allocation **≥ 70 %** des coûts à un propriétaire connu · couverture cible des engagements **≈ 60 %** · écart prévision/réel **< 20 %** |
| **Walk** | Capability **comprise et suivie dans l'organisation** · cas limites difficiles identifiés, mais décision de ne pas les traiter (***informed ignoring***) · **automatisation et/ou processus couvrent la plupart des besoins** · les cas limites les plus graves (qui menacent la santé financière) sont identifiés et leur effort de résolution est estimé · KPIs **moyens à élevés** | Allocation **≥ 85 %** · couverture **> 75 %** · écart **< 10 %** |
| **Run** | Comprise et suivie par **toutes les équipes** · cas limites difficiles **en cours de traitement** · KPIs **très élevés** · **l'automatisation est l'approche préférée** | **> 90 %** de la dépense allouable · couverture **> 80 %** · écart **< 5 %** |

Autre repère chiffré (page **Budgeting**, actuelle) : écart **budget/réel** maximal de **20 % (Crawl), 15 % (Walk), 12 % (Run)**. À ne pas confondre avec l'écart **prévision/réel** de la page Maturity Model (20/10/5).

### Choisir la maturité cible (business value)
- L'objectif ne doit **jamais** être d'atteindre « Run » dans chaque capability.
- Être en Walk sur une capability **n'est ni bon ni mauvais en soi**.
- Faire mûrir une capability qui **atteint déjà ses mesures de succès**, sans bénéfice supplémentaire, est un **effort gaspillé**.
- **Priorise la maturation des capabilities qui apportent la plus forte valeur business** : c'est la valeur business qui guide la décision.
- Côté assessment, la **cible** vient de **ce dont le business a besoin** de la capability, **pas** de tes résultats actuels. Lie chaque cible à une raison business et note qui l'a validée.
- Critères pratiques : poids de la dépense concernée, risque (anomalies, conformité), complexité de l'environnement, coût de l'automatisation face au gain.

### FinOps Assessment (capability du domaine Manage the FinOps Practice)
- Définition : une **analyse répétable, mesurable et réfléchie de la maturité** d'une pratique FinOps. Elle sert à mesurer l'efficacité, à relier les activités aux objectifs de l'organisation et à trouver les axes de maturation.
- Démarche : **état actuel → état cible (aligné sur les objectifs) → chemin entre les deux** ; associer des **KPIs** à l'objectif aide à repérer les écarts.
- 3 groupes d'activités :
  1. **Define Assessment Goals** : comprendre la maturité, choisir les capabilities, identifier les *target groups* qui comptent ;
  2. **Set Assessment Baseline** : choisir le processus et l'outil, faire une première évaluation au bon niveau de détail ;
  3. **Continuous Assessment** : planifier les réévaluations, revoir les objectifs.
- Évaluer un **sous-ensemble de capabilities** sur un **petit target group** est plus efficace que d'évaluer tout le framework. Des target groups différents peuvent justifier des capabilities différentes.
- Cadence selon la maturité : **Crawl** = évaluation **annuelle** de l'équipe FinOps centrale · **Walk** = **semestrielle ou trimestrielle**, format et banque de questions documentés, quelques BU évaluées sans cadence régulière · **Run** = **trimestrielle**, plusieurs assesseurs formés (dont des Champions de BU), dépôt central, BU évaluées régulièrement.
- KPIs du programme : nombre d'assessments par an, % de BU évaluées, % du framework évalué, nombre d'employés formés pour évaluer.
- Personas : le Practitioner porte des évaluations cohérentes ; **Leadership définit les objectifs business et alloue les ressources** ; Product, Finance, Procurement et Engineering s'engagent et appliquent les enseignements.
- **Lenses** (guide du working group FinOps Assessment) : chaque capability est notée de **0 à 4** sur **5 lenses**, soit **20 points max**, avec une **cible fixée avant la notation** :
  - version actuelle : **Knowledge, Process, Metrics, Automation, Outcomes** ;
  - version antérieure (supports 2024 et avant) : **Knowledge, Process, Metrics, Adoption, Automation**.

### Exemples Crawl → Run (pages capabilities)

| Capability | Crawl | Run |
|---|---|---|
| Allocation | Listes de comptes connus ; tags appliqués de façon inégale ; coûts partagés payés par un budget central | Métadonnées imposées **avant** le provisioning ; visibilité quasi temps réel ; correction automatique des tags |
| Anomaly Management | Réaction **une semaine ou plus** après les faits ; **alertes budget** à la place d'une vraie détection ; tri manuel | Détection automatisée intégrée ; envoi vers le **ticketing et la gestion des incidents** ; seuils adaptés à chaque persona |
| Forecasting | Prévision manuelle ou ad hoc, fondée sur l'historique ; Engineering n'est pas impliquée | Modèles rolling + tendance + drivers ; données **amorties et ajustées des remises** ; flux automatisés |
| Rate Optimization | **On-demand** par défaut ; engagements achetés de façon réactive par chaque équipe | **Stratégie documentée** ; portefeuille d'engagements ajusté **automatiquement** |

### Ancien terme → terme actuel (versions du framework)

| Ancien terme | Terme actuel | Statut |
|---|---|---|
| *FinOps Lifecycle* | *FinOps Phases* (l'URL /framework/lifecycle/ existe encore) | confirmé (livre *Cloud FinOps* + URL) |
| Operate : *Continuous Improvement & Operations* | *Continuous Improvement & Usage* | **(à vérifier)** : aucune source en ligne trouvée pour l'ancien libellé |
| Inform : « cloud cost, usage and efficiency data » | « **technology** cost, usage and efficiency data » | confirmé (le scope s'élargit à SaaS, IA, data center…) |
| Domaines 2024 : *Understand **Cloud** Usage & Cost*, *Optimize **Cloud** Usage & Cost* | *Understand Usage & Cost*, *Optimize Usage & Cost* | confirmé (le mot « Cloud » est retiré) |
| Écart de **prévision** 20/15/12 % (ancienne page Forecasting) | Écart **budget** 20/15/12 % (page Budgeting) ; écart **prévision** 20/10/5 % (page Maturity Model) | confirmé (pages previous-capabilities/forecasting, budgeting, maturity-model) |
| Allocation 80 % (Crawl) → 90 % (Run) (ancienne page Forecasting) ; ancien modèle à 50/80/90 % ? | 70 / 85 / > 90 % (page Maturity Model) | 80 → 90 confirmé ; 50/80/90 **(à vérifier)** |
| Lens d'assessment *Adoption* | Lens *Outcomes* | confirmé (blog GlobalDots 2024 vs guide actuel du working group) |

👉 Si une question cite un chiffre « ancien », raisonne par **ordre** : Crawl < Walk < Run pour l'allocation et la couverture, et un écart qui **diminue** quand on monte de niveau.

## Mind map
```mermaid
mindmap
  root((Phases et maturite))
    Inform
      Visibility and Allocation
      Allocation reporting forecast
      Benchmarks KPIs unit metrics
      Validate optimization impact
    Optimize
      Rates and Usage
      Identify opportunities
      Usage with Engineering
      Rate with Procurement Leadership
      Prioritize then backlog
    Operate
      Continuous Improvement and Usage
      Implement chosen changes
      Culture of accountability
      Mature capabilities
    Lifecycle
      Iterate fast and often
      Start small then grow
      Avoid analysis paralysis
      Teams in different phases
    Maturity Model
      Crawl
        Basic KPIs
        Low hanging fruit
        70 60 20
      Walk
        Informed ignoring
        85 75 10
      Run
        Automation preferred
        90 80 5
    Target maturity
      Business value decides
      Not Run everywhere
      Per capability and group
    Assessment
      Goals baseline continuous
      Five lenses scored 0 to 4
      Target before scoring
```

## Cheat codes
- **« Voir → Choisir → Faire »** → Inform (voir l'état actuel) · Optimize (choisir parmi des options) · Operate (faire les changements). Optimize **identifie**, Operate **exécute**.
- **« I-O-O, et on recommence »** → le cycle est une boucle, pas une séquence unique ; plusieurs équipes, plusieurs phases en même temps.
- **« VA – RU – CI »** → *Visibility & Allocation* · *Rates & Usage* · *Continuous Improvement* (& Usage).
- **« 70-85-90 »** → % de coûts alloués en Crawl / Walk / Run.
- **« 60-75-80 »** → couverture des engagements en Crawl / Walk / Run.
- **« 20-10-5 »** → écart prévision/réel max (la marge est divisée par deux à chaque niveau).
- **« 20-15-12 »** → écart **budget**/réel max (page Budgeting). Les deux séries commencent à 20.
- **« Walk = informed ignoring »** → c'est en Walk qu'on décide en connaissance de cause d'ignorer certains cas limites.
- **« Run = l'automatisation d'abord »** → si la réponse dit *« automation is the preferred approach »*, c'est Run.
- **« Crawl = low hanging fruit »** → quick wins, KPIs basiques, pas suivi par toutes les grandes équipes.
- **« La valeur décide, pas le niveau »** → aucune obligation d'être Run partout ; on priorise les capabilities à forte valeur business.
- **« Cible = besoin business, pas score actuel »** → c'est ainsi qu'on fixe la cible d'un assessment.
- **« K-P-M-A-O »** → lenses actuelles : Knowledge, Process, Metrics, Automation, Outcomes (l'ancienne liste avait Adoption à la place d'Outcomes).
- **« Engineering = Usage, Procurement + Leadership = Rate »** en Optimize.

## Pièges d'examen
- « Les phases se font une seule fois, dans l'ordre » → **faux** : elles sont **itératives**, et différentes équipes peuvent être dans différentes phases en même temps.
- « Il faut terminer Inform à 100 % avant d'optimiser » → **faux** : on commence petit, par actions rapides et régulières (pas de paralysie par l'analyse).
- « Optimize = appliquer les optimisations » → **faux** : Optimize **identifie et documente des options** ; c'est **Operate** qui met en œuvre.
- « Détecter une anomalie = Optimize » → **faux** : la détection relève de la visibilité (Inform) ; la remédiation relève d'Operate.
- « Operate = seulement ajuster usage et tarifs » → **faux** : Operate inclut aussi faire mûrir ou ajouter des capabilities et faire évoluer l'organisation FinOps.
- « L'objectif est d'être Run sur toutes les capabilities » → **faux** : un Walk qui atteint ses mesures de succès peut suffire.
- « La maturité se mesure pour toute l'organisation d'un coup » → **faux** : elle s'évalue **capability par capability**, pour un target group.
- « Crawl = mauvais » → **faux** : Crawl est un point de départ légitime, centré sur les *low hanging fruit*.
- « Informed ignoring = Crawl » → **faux** : c'est un marqueur de **Walk**.
- « Rate optimization est surtout l'affaire d'Engineering » → **faux** : rate = Procurement + Leadership ; usage = Engineering.
- « La cible de maturité se fixe à partir du score actuel + 1 » → **faux** : elle se fixe à partir du **besoin business**.
- Confondre **20/10/5** (prévision, page Maturity Model) et **20/15/12** (budget, page Budgeting).
- Réponses « coupez tout » ou « automatisez tout tout de suite » : le framework vise la **valeur**, avec une progression adaptée.

## Exercice pratique
⏱️ 30–45 min. Fais l'exercice sans regarder la fiche, puis compare avec la solution.

**Partie A : classe chaque activité dans une phase** (Inform / Optimize / Operate).
1. Créer un rapport mensuel des coûts Databricks par workspace et par équipe.
2. Constater que 30 % des clusters all-purpose tournent la nuit sans job, puis recommander une politique d'auto-termination.
3. Déployer la cluster policy d'auto-termination sur tous les workspaces.
4. Calculer le coût par pipeline exécuté.
5. Comparer le coût par To traité entre deux BU.
6. Lister trois options de réduction pour le stockage ADLS (tiering, lifecycle, compression) et les classer par gain et par effort.
7. Signer l'achat de Databricks commit units validé par Finance.
8. Lancer des « FinOps office hours » hebdomadaires pour les data engineers.
9. Vérifier, un mois après, que l'auto-termination a réduit la dépense DBU.
10. Mettre au backlog la migration vers serverless, jugée moins prioritaire.
11. Intégrer les alertes d'anomalie de coût dans ServiceNow.
12. Construire la prévision budgétaire de l'exercice suivant.

**Partie B : évalue la maturité de « DataNova » (scope : Public Cloud + Data Platform)**

| Capability | Constat |
|---|---|
| Allocation | 62 % des coûts attribués à un propriétaire ; tags appliqués de façon inégale ; coûts partagés payés par le budget IT central |
| Anomaly Management | Uniquement des alertes budget Azure ; pics découverts 10 jours après, à la réception de la facture |
| Rate Optimization | Couverture des engagements 78 % ; achats trimestriels par Finance + FinOps ; pas d'automatisation |
| Forecasting | Écart prévision/réel 8 % ; modèle rolling fondé sur la tendance, mis à jour chaque mois à la main |
| Unit Economics | Aucun indicateur ; la direction demande le « coût par client » pour fixer les prix d'ici 6 mois |

Pour chaque capability : niveau actuel, niveau cible justifié, 1–2 actions de roadmap. Puis choisis les 2 priorités.

<details><summary>Solution</summary>

**Partie A**
1 Inform (reporting) · 2 Optimize (identifier et recommander) · 3 Operate (mise en œuvre) · 4 Inform (unit metrics) · 5 Inform (benchmarking interne) · 6 Optimize (liste documentée et priorisée) · 7 Operate (exécuter une décision de rate optimization) · 8 Operate (culture, enablement) · 9 Inform (valider l'impact, retour dans la boucle) · 10 Optimize (backlog des options non retenues) · 11 Operate (intégrer la capability aux processus d'incident = la faire mûrir) · 12 Inform (forecasting/budgeting).

**Partie B**

| Capability | Actuel | Cible | Pourquoi / roadmap |
|---|---|---|---|
| Allocation | **Crawl (incomplet)** : 62 % < repère de 70 % | **Walk** (≥ 85 %) | C'est la base de tout le reste (unit economics, showback). Roadmap : standard de tags obligatoire et policy « deny » à la création ; règle de répartition des coûts partagés ; showback mensuel |
| Anomaly Management | **Crawl** (alertes budget, réaction > 1 semaine) | **Walk** | Risque financier réel sur des clusters qui partent en vrille. Roadmap : service de détection d'anomalies au niveau des tags et des workspaces ; routage vers les propriétaires |
| Rate Optimization | **Walk** (> 75 %, processus coordonné, non automatisé) | **Rester en Walk** | Elle atteint ses mesures de succès : passer en Run n'apporterait qu'un faible gain (informed ignoring possible). Roadmap : simple revue trimestrielle |
| Forecasting | **Walk** (< 10 %, rolling, pas automatisé) | **Walk** pour l'instant | Suffisant pour le besoin actuel ; à réévaluer au prochain assessment |
| Unit Economics | **Inexistante / pré-Crawl** | **Crawl → Walk** en 6 mois | Forte valeur business (pricing). Dépend de l'allocation. Roadmap : choisir l'unité (client), relier coûts alloués et données business, premier KPI publié |

**Priorités** : 1) Allocation (prérequis), 2) Unit Economics (demande directe de la direction). On ne cherche pas le Run : la cible vient de la valeur business. On planifie un **assessment de suivi dans 3–6 mois** sur ces capabilities et ce target group.
</details>

## Questions d'entraînement

**Q1. [Phases : Optimize]** A FinOps team analyzes utilization data, finds 40 underutilized databases and produces a prioritized list of rightsizing recommendations. Which phase is this?
- A. Inform
- B. Optimize
- C. Operate
- D. Assess

<details><summary>Réponse</summary>

**B.** Identifier des opportunités et produire une liste d'options priorisée, c'est le livrable d'Optimize.
- A : Inform s'arrête à la visibilité (comprendre l'utilisation), pas aux recommandations.
- C : Operate commencerait au moment d'**exécuter** le rightsizing.
- D : « Assess » n'est pas une phase ; FinOps Assessment est une capability.
</details>

**Q2. [Phases : Operate]** Which activity best represents the Operate phase?
- A. Building a cost allocation tagging strategy
- B. Benchmarking spend against industry peers
- C. Rolling out a training program and FinOps Champions to build a culture of accountability
- D. Identifying competing optimization options and adding lower-priority ones to a backlog

<details><summary>Réponse</summary>

**C.** Operate couvre la mise en œuvre, la culture de la responsabilité et l'évolution des opérations FinOps.
- A : l'allocation relève d'Inform.
- B : le benchmarking relève d'Inform.
- D : prioriser les options et gérer le backlog, c'est Optimize.
</details>

**Q3. [Cycle itératif]** Which statement about the FinOps phases is TRUE?
- A. An organization must complete the Inform phase for all spend before moving to Optimize.
- B. Different teams can be working in different phases at the same time.
- C. The phases are performed once per fiscal year.
- D. Operate is the final phase, after which the FinOps practice is complete.

<details><summary>Réponse</summary>

**B.** Les membres de l'équipe peuvent travailler sur des phases différentes, à des cadences différentes.
- A : c'est la paralysie par l'analyse que le framework veut éviter ; on commence petit.
- C : on parcourt le cycle **vite et souvent**, pas une fois par an.
- D : Operate reboucle en continu sur Inform et Optimize.
</details>

**Q4. [Maturité : Walk]** A capability is followed across the organization. Difficult edge cases have been identified, but the team has consciously decided not to address them. Which maturity level is this?
- A. Crawl
- B. Walk
- C. Run
- D. Optimized

<details><summary>Réponse</summary>

**B.** L'*informed ignoring* est une caractéristique explicite de Walk.
- A : en Crawl, la capability n'est pas suivie par toutes les grandes équipes, et les cas limites ne sont pas encore analysés.
- C : en Run, les cas limites difficiles **sont traités**.
- D : « Optimized » n'est pas un niveau du modèle FinOps.
</details>

**Q5. [Maturité : Run]** Which characteristic is specific to the Run maturity level?
- A. Plans to address low hanging fruit
- B. Basic KPIs set for measuring success
- C. Automation is the preferred approach
- D. Automation and/or processes cover most requirements

<details><summary>Réponse</summary>

**C.** *« Automation is the preferred approach »* est un marqueur de Run.
- A et B : marqueurs de Crawl.
- D : marqueur de Walk (« la plupart » des besoins, par automatisation **et/ou** processus).
</details>

**Q6. [Maturité : KPIs]** According to the FinOps maturity model examples, an organization able to allocate at least 85% of cost to a known owner, with commitment coverage above 75% and forecast variance under 10%, is at which level?
- A. Crawl
- B. Walk
- C. Run
- D. It cannot be determined from KPIs

<details><summary>Réponse</summary>

**B.** Ce sont les exemples publiés pour Walk (85 / 75 / 10).
- A : Crawl = 70 % / ≈ 60 % / < 20 %.
- C : Run = > 90 % / > 80 % / < 5 %.
- D : le framework publie justement ces KPIs comme exemples par niveau (ce sont des repères, pas des obligations).
</details>

**Q7. [Maturité cible]** A capability is at Walk and consistently meets its measures of success. Leadership asks whether to invest to reach Run. What does the FinOps Framework recommend?
- A. Always invest to reach Run in every capability.
- B. Invest only if maturing it brings additional business value; prioritize capabilities with the highest business value.
- C. Move it back to Crawl to free resources.
- D. Run is required before any chargeback can occur.

<details><summary>Réponse</summary>

**B.** La valeur business guide l'investissement ; faire mûrir une capability qui atteint déjà ses objectifs, sans bénéfice en plus, est un effort gaspillé.
- A : le framework dit que l'objectif ne doit **jamais** être Run partout.
- C : aucun intérêt à faire régresser une capability qui fonctionne.
- D : aucun lien de ce type dans le framework.
</details>

**Q8. [FinOps Assessment]** When setting up a FinOps assessment, what is the recommended approach?
- A. Assess all capabilities of the Framework across the entire company at once.
- B. Assess a subset of capabilities with a defined target group, and set target scores based on business needs.
- C. Set the target score to the current score plus one level.
- D. Run the assessment only once, when the FinOps team is created.

<details><summary>Réponse</summary>

**B.** Évaluer un sous-ensemble de capabilities sur un target group est plus efficace ; la cible découle du besoin business.
- A : le framework déconseille d'évaluer tout le framework d'un coup.
- C : la cible ne dépend pas du résultat actuel.
- D : l'assessment est **continu** (réévaluations planifiées, de annuelle à trimestrielle selon la maturité).
</details>

**Q9. [Optimize : usage vs rate]** In the Optimize phase, which personas are primarily involved in rate optimization?
- A. Engineering and Product
- B. Procurement and Leadership
- C. Finance and Engineering
- D. Sustainability and ITAM

<details><summary>Réponse</summary>

**B.** La page Phases associe rate optimization à Procurement et Leadership.
- A : Engineering porte surtout l'**usage** optimization.
- C : Finance compte, mais la page cite Procurement + Leadership pour les taux ; Engineering va avec l'usage.
- D : ce sont des personas alliés, pas les porteurs principaux.
</details>

**Q10. [Cycle itératif : analysis paralysis]** Why does the FinOps Framework encourage cycling through the phases rapidly with small actions?
- A. To reduce the number of personas involved
- B. To avoid analysis paralysis and build habits that shorten each cycle
- C. Because the Operate phase can only last one week
- D. To reach Run maturity in all capabilities faster

<details><summary>Réponse</summary>

**B.** Des actions rapides et régulières évitent la paralysie par l'analyse et créent des routines qui raccourcissent chaque cycle.
- A : aucun lien avec le nombre de personas.
- C : aucune durée imposée aux phases.
- D : le but n'est pas Run partout.
</details>

## Auto-test
1. Quel est le livrable de la phase Optimize ?
<details><summary>Réponse</summary>Une liste documentée d'options d'optimisation, priorisée selon des critères liés aux objectifs de l'organisation ; les options non retenues restent dans un backlog pour les cycles suivants.</details>

2. À quel niveau de maturité correspond « ≥ 85 % des coûts alloués, couverture > 75 %, écart de prévision < 10 % » ?
<details><summary>Réponse</summary>Walk (Crawl = 70 / ≈ 60 / < 20 ; Run = > 90 / > 80 / < 5).</details>

3. Qu'est-ce que l'« informed ignoring » ?
<details><summary>Réponse</summary>La décision consciente, typique du niveau Walk, de ne pas traiter certains cas limites difficiles déjà identifiés. Les cas les plus graves, eux, sont identifiés et chiffrés.</details>

4. Une capability est en Walk et atteint ses mesures de succès. Faut-il investir pour la passer en Run ?
<details><summary>Réponse</summary>Pas nécessairement. La valeur business guide l'investissement ; on priorise les capabilities à plus forte valeur business. Faire mûrir sans bénéfice supplémentaire, c'est gaspiller de l'effort.</details>

5. Pourquoi faut-il revenir souvent à la phase Inform ?
<details><summary>Réponse</summary>Parce que les prix élastiques (cloud, SaaS, IA) et les remises complexes changent sans cesse : il faut valider l'impact des optimisations et décider sur des données à jour.</details>

## Sources
- https://www.finops.org/framework/phases/
- https://www.finops.org/framework/maturity-model/
- https://www.finops.org/framework/
- https://www.finops.org/framework/capabilities/finops-assessment/
- https://www.finops.org/wg/finops-assessment/ (lenses, score de 0 à 4, cible)
- https://www.finops.org/framework/capabilities/budgeting/ (écart 20/15/12)
- https://www.finops.org/framework/capabilities/forecasting/
- https://www.finops.org/framework/previous-capabilities/forecasting (version précédente : écart de prévision 20/15/12)
- https://www.finops.org/framework/capabilities/allocation/
- https://www.finops.org/framework/capabilities/anomaly-management/
- https://www.finops.org/framework/capabilities/rate-optimization/
- https://www.finops.org/assets/terminology/ (ne définit ni les phases ni les niveaux de maturité)
- https://learn.microsoft.com/en-us/training/modules/get-started-with-finops/5-finops-phases (sous-titres, pas d'ordre strict)
- https://www.globaldots.com/resources/blog/optimizing-cloud-spend-through-finops-maturity-assessment/ (anciennes lenses avec Adoption, 2024)
