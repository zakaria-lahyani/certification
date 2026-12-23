# Phases (Inform, Optimize, Operate) et modèle de maturité (Crawl, Walk, Run)
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-02)

## Le principe
- **En une phrase :** on boucle Inform (voir), Optimize (choisir), Operate (faire) sur chaque capability, et on ne la fait mûrir que si la valeur business le justifie.
- **L'image à retenir :** un potager. On regarde ce qui pousse (Inform), on choisit quoi tailler (Optimize), on taille (Operate), puis on regarde à nouveau. On n'équipe pas chaque carré d'un arrosage automatique (Run) si les tomates poussent déjà bien.
- **La question à se poser à l'examen :** le verbe de l'énoncé, c'est voir, choisir ou faire ? Et pour la maturité : quel besoin business justifie ce niveau ?

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| allocate, report, forecast, benchmark, unit metrics, validate the savings | **Inform** (on voit, on mesure). Une capability n'est pas liée à une phase : Forecasting ou Allocation peuvent aussi être optimisées et opérées |
| identify, recommend, prioritize, backlog of options | **Optimize** (on choisit, sans exécuter) |
| implement, deploy, enforce, automate, train, roll out Champions | **Operate** (on fait, on institutionnalise) |
| détecter une anomalie / y répondre | **Inform** / **Operate** (voir, puis agir) |
| moins de ressources, rightsizing, arrêt, architecture | **Usage** : surtout **Engineering** |
| engagement, remise, contrat, négociation | **Rate** : le **FinOps central** mène, avec **Procurement et Leadership** |
| « finir Inform avant d'optimiser », « une fois par an » | **Faux** : petit, vite, souvent, en boucle |
| *low hanging fruit*, *basic KPIs*, pas toutes les grandes équipes | **Crawl** |
| *informed ignoring*, *automation and/or processes cover most* | **Walk** |
| *automation is the preferred approach*, toutes les équipes, cas limites traités | **Run** |
| « viser Run partout », « cible = score actuel + 1 » | **Faux** : la valeur business fixe la cible |
| « évaluer tout le framework sur toute l'entreprise » | **Faux** : peu de capabilities, petit target group, FinOps d'abord |
| lenses 0 à 4, priorité de l'assessment | **Plus grand écart à la cible**, pas le score le plus bas |

## Fiches détaillées par sujet
- [Inform : Visibility & Allocation](02-phases-maturite/01-inform.md) — capabilities citées, allocation, prévisions, benchmarks, unit metrics, validation de l'impact
- [Optimize : Rates & Usage](02-phases-maturite/02-optimize.md) — identifier les options, usage (Engineering) vs rate (FinOps central, avec Procurement et Leadership), priorisation et backlog
- [Operate : Continuous Improvement & Usage](02-phases-maturite/03-operate.md) — mise en œuvre, culture de la responsabilité, maturation des capabilities, rebouclage
- [Le cycle itératif (FinOps Lifecycle)](02-phases-maturite/04-lifecycle.md) — vite et souvent, commencer petit, analysis paralysis, équipes dans des phases différentes, phases et domaines
- [Le modèle de maturité Crawl, Walk, Run](02-phases-maturite/05-maturity-model.md) — caractéristiques officielles, KPIs 70-85-90 / 60-75-80 / 20-10-5, exemples par capability
- [Choisir la maturité cible](02-phases-maturite/06-target-maturity.md) — la valeur business décide, pas de Run partout, cible par capability et target group
- [FinOps Assessment](02-phases-maturite/07-assessment.md) — **fiche de référence de la cert** : capability, auto-évaluation d'abord, 3 activités, cycle Define/Measure/Analyze/Act, 5 lenses notées de 0 à 4, cadence

## Ce qu'il faut maîtriser

### Les 3 phases (FinOps Phases)
On pratique le FinOps en **travaillant les capabilities du framework de façon itérative à travers 3 phases**. Les membres d'une équipe FinOps peuvent travailler sur **des phases différentes, ou à une cadence différente**.

| Phase | Sous-titre officiel | Définition (paraphrase) | Livrable |
|---|---|---|---|
| **Inform** | *Visibility & Allocation* | Examiner les données de **coût, d'usage et d'efficacité de la technologie** pour comprendre l'état actuel | Allocation exacte, rapports, prévisions, benchmarks, KPIs, unit metrics |
| **Optimize** | *Rates & Usage* | **Identifier les opportunités** d'améliorer efficacité et valeur, à partir d'Inform | **Liste documentée d'options**, priorisée, et un backlog |
| **Operate** | *Continuous Improvement & Usage* | **Mettre en œuvre** les changements identifiés en Optimize | Changements appliqués, capabilities mûries, organisation adaptée |

- **Inform** : capabilities citées : Data Ingestion, Allocation, Reporting & Analytics, Forecasting, Unit Economics. On **y revient en permanence** (prix élastiques, remises complexes) et c'est là qu'on **valide l'impact** des optimisations. Détail : [01-inform](02-phases-maturite/01-inform.md).
- **Optimize** : *usage optimization* = **consommer moins** pour un résultat acceptable (surtout **Engineering**) ; *rate optimization* = **payer un juste prix** : le **FinOps central** (l'équipe FinOps) mène, avec **Procurement et Leadership**. Les options **entrent en concurrence** : priorisation par critères liés aux objectifs, le reste au **backlog**. Détail : [02-optimize](02-phases-maturite/02-optimize.md).
- **Operate** : même une petite action change les **unit metrics** ; succès fondé sur une **culture de la responsabilité** (décisions à tous les niveaux) ; on peut aussi **faire mûrir ou ajouter des capabilities** et **faire évoluer l'organisation FinOps** ; on reboucle. Détail : [03-operate](02-phases-maturite/03-operate.md).

Qui porte la rate optimization ? Les deux pages officielles se complètent. La page Phases cite la *collaboration with procurement and leadership*. La page Rate Optimization fait du *central FinOps team* le *primary driver* des achats de remises. Formule à retenir : **le FinOps central mène, avec Procurement et Leadership**.

### Le cycle itératif
- On parcourt les phases **vite et souvent** : des actions rapides à cadence régulière évitent la **paralysie par l'analyse** (*analysis paralysis*).
- On **commence petit**, puis on fait grandir la taille et le périmètre des actions ; les routines **raccourcissent chaque cycle**.
- Pas d'ordre imposé, pas de « fin » : le framework est *« flexible and non-prescriptive »* et Microsoft Learn précise que les phases *« don't need to follow a strict sequence »*.
- Les phases ne sont **pas** des domaines : chaque capability peut passer par les 3 phases. Lecture pédagogique phases ↔ domaines : [04-lifecycle](02-phases-maturite/04-lifecycle.md).

### « Quelle phase ? » : classer une activité
Règle d'or : **comprendre / mesurer → Inform** · **identifier / recommander / prioriser → Optimize** · **exécuter / institutionnaliser / changer l'organisation → Operate**.
- Cas limites : détecter une anomalie = Inform, y répondre = Operate ; vérifier un gain = Inform ; acheter un engagement validé = Operate, le proposer = Optimize ; nommer des Champions ou former = Operate.
- Tableaux complets par phase : [01-inform](02-phases-maturite/01-inform.md), [02-optimize](02-phases-maturite/02-optimize.md), [03-operate](02-phases-maturite/03-operate.md).

### Le modèle de maturité Crawl / Walk / Run
- La maturité **s'améliore par la répétition** ; le modèle permet de *« start small, and grow in scale, scope, and complexity as business value warrants »*.
- Elle s'évalue **par capability** (et par *target group*), **pas** pour l'organisation entière d'un seul coup.

| Niveau | Marqueurs clés (page Maturity Model) | KPIs d'exemple : alloué · couverture · écart de prévision |
|---|---|---|
| **Crawl** | Peu de reporting et d'outillage · **KPIs basiques** · pas suivie par toutes les grandes équipes · ***low hanging fruit*** | ≥ 70 % · ≈ 60 % · < 20 % |
| **Walk** | Suivie dans l'organisation · ***informed ignoring*** · automatisation **et/ou** processus pour **la plupart** des besoins · KPIs moyens à élevés | ≥ 85 % · > 75 % · < 10 % |
| **Run** | Suivie par **toutes les équipes** · cas limites **traités** · KPIs très élevés · ***automation is the preferred approach*** | > 90 % · > 80 % · < 5 % |

- Autre série (page **Budgeting**) : écart **budget/réel** de **20 % / 15 % / 12 %**. À ne pas confondre avec l'écart **prévision/réel** (20/10/5).
- Marqueurs complets et exemples Crawl → Run par capability (Allocation, Anomaly Management, Forecasting, Rate Optimization, Budgeting) : [05-maturity-model](02-phases-maturite/05-maturity-model.md).

### Choisir la maturité cible (business value)
- L'objectif ne doit **jamais** être Run dans chaque capability ; être en Walk **n'est ni bon ni mauvais en soi**.
- Faire mûrir une capability qui **atteint déjà ses mesures de succès**, sans bénéfice en plus, est un **effort gaspillé**.
- **Priorise les capabilities à plus forte valeur business** ; dans un assessment, la cible vient du **besoin business**, avec sa raison et son validateur. Détail : [06-target-maturity](02-phases-maturite/06-target-maturity.md).

### FinOps Assessment (capability du domaine Manage the FinOps Practice)
- Analyse **répétable, mesurable et réfléchie de la maturité** de la pratique : état actuel → cible → chemin. Activités : **Define Assessment Goals**, **Set Assessment Baseline**, **Continuous Assessment**.
- **Peu de capabilities**, **petit target group**, et l'équipe FinOps **s'auto-évalue d'abord**. Cadence : annuelle (Crawl), semestrielle ou trimestrielle (Walk), trimestrielle (Run).
- Guide du working group : **5 lenses** (Knowledge, Process, Metrics, Automation, Outcomes ; anciennement *Adoption* au lieu d'*Outcomes*) notées **0 à 4**, **20 max** ; cible fixée **avant** la notation ; priorité au **plus grand écart**.
- Fiche de référence pour toute la certification : [07-assessment](02-phases-maturite/07-assessment.md).

### Ancien terme → terme actuel (versions du framework)

| Ancien terme | Terme actuel | Source |
|---|---|---|
| *FinOps Lifecycle* | *FinOps Phases* (l'URL /framework/lifecycle/ existe encore) | livre *Cloud FinOps* + URL |
| Inform : « cloud cost, usage and efficiency data » | « **technology** cost, usage and efficiency data » | page Phases (scope élargi au SaaS, à l'IA, au data center…) |
| Domaines 2024 : *Understand **Cloud** Usage & Cost*, *Optimize **Cloud** Usage & Cost* | *Understand Usage & Cost*, *Optimize Usage & Cost* | page Framework |
| Écart de **prévision** 20/15/12 % (ancienne page Forecasting) | Écart **budget** 20/15/12 % (Budgeting) ; écart **prévision** 20/10/5 % (Maturity Model) | pages previous-capabilities/forecasting, budgeting, maturity-model |
| Allocation 80 % (Crawl) → 90 % (Run) (ancienne page Forecasting) | 70 / 85 / > 90 % (page Maturity Model) | pages previous-capabilities/forecasting, maturity-model |
| Lens d'assessment *Adoption* | Lens *Outcomes* | blog GlobalDots 2024 vs guide actuel du working group |

👉 Si une question cite un chiffre « ancien », raisonne par **ordre** : Crawl < Walk < Run pour l'allocation et la couverture, et un écart qui **diminue** quand on monte de niveau. Pour l'écart de **prévision**, règle unique : Maturity Model ou 10 % dans les options → **20/10/5** ; ancienne page Forecasting ou Budgeting → **20/15/12**. Les libellés anciens non confirmés sont listés en fin des fiches [03-operate](02-phases-maturite/03-operate.md) et [05-maturity-model](02-phases-maturite/05-maturity-model.md).

## Mind map
```mermaid
mindmap
  root((Phases et maturite))
    Inform
      Voir l'état actuel
        Allocation et reporting
        Prévisions et unit metrics
      Valider l'impact des actions
    Optimize
      Choisir des options sans exécuter
      Usage porté par Engineering
      Rate mené par le FinOps central
        Avec Procurement et Leadership
      Liste priorisée puis backlog
    Operate
      Faire les changements
      Culture de la responsabilité
      Faire mûrir les capabilities
    Lifecycle
      Boucle vite et souvent
      Commencer petit puis grandir
      Équipes dans des phases différentes
    Maturity Model
      Crawl
        KPIs basiques et quick wins
        Alloué 70 · couverture 60 · écart 20
      Walk
        Informed ignoring
        Alloué 85 · couverture 75 · écart 10
      Run
        Automatisation préférée
        Alloué 90 · couverture 80 · écart 5
    Target maturity
      La valeur business décide
      Jamais Run partout
      Cible par capability et par groupe
    Assessment
      FinOps s'évalue d'abord
      5 lenses notées 0 à 4
      Cible fixée avant la notation
```

## Cheat codes
- **« Voir → Choisir → Faire »… et on recommence**
  Inform voit l'état actuel, Optimize choisit parmi des options, Operate fait les changements ; puis la roue repart (boucle, pas séquence).
- **« VA – RU – CI »**
  Initiales des sous-titres dans l'ordre des phases : *Visibility & Allocation*, *Rates & Usage*, *Continuous Improvement* (& Usage).
- **« L'ingé réduit la quantité, le FinOps central réduit le prix »**
  Usage = Engineering consomme moins ; rate = le FinOps central mène, avec Procurement et Leadership.
- **« Crawl ramasse les fruits tombés »**
  Le bébé qui rampe cueille ce qui est à sa portée : *low hanging fruit*, KPIs basiques.
- **« Walk enjambe les cailloux qu'il a vus »**
  En Walk, on voit les cas limites et on choisit de les enjamber : *informed ignoring*.
- **« Run court en pilote automatique »**
  En Run, *automation is the preferred approach* et les cas limites sont traités.
- **« Le besoin fixe la cible, pas le score »**
  Ni « Run partout », ni « actuel + 1 » : la valeur business décide, cible fixée avant la notation.
- **« Savoir, faire, mesurer, automatiser, récolter »**
  Les 5 lenses dans l'ordre du guide : Knowledge, Process, Metrics, Automation, Outcomes (l'ancienne liste avait Adoption).

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 3 | Phases : Inform, Optimize, Operate | voir, choisir, faire |
| 3 | Niveaux de maturité : Crawl, Walk, Run (pas de « Fly » ni d'« Optimized ») | ramper, marcher, courir |
| ≥ 70 / ≥ 85 / > 90 % | Coûts alloués à un propriétaire, Crawl / Walk / Run (Maturity Model) | la série qui finit à 90 |
| ≈ 60 / > 75 / > 80 % | Couverture des engagements, Crawl / Walk / Run | 10 points sous l'allocation, puis plus serré |
| < 20 / < 10 / < 5 % | Écart prévision/réel, Crawl / Walk / Run (Maturity Model) | la marge est divisée par deux à chaque niveau |
| 20 / 15 / 12 % | Écart **budget**/réel, Crawl / Walk / Run (page Budgeting) | commence aussi à 20 : le piège |
| 80 % → 90 % | Ancien repère d'allocation Crawl → Run (ancienne page Forecasting) | raisonner par ordre |
| 3 | Activités de FinOps Assessment : Goals, Baseline, Continuous | définir, mesurer une fois, recommencer |
| 4 | Étapes du guide : Define, Measure, Analyze, Act | |
| 5 lenses × 0 à 4 = 20 | Score max d'une capability dans un assessment | |
| 1 / 2 à 4 / 4 par an | Cadence d'assessment : annuelle (Crawl), semestrielle ou trimestrielle (Walk), trimestrielle (Run) | « 1 · 2-4 · 4 » |
| > 1 semaine | Délai de réaction aux anomalies, marqueur Crawl d'Anomaly Management | |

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
- « Rate optimization est surtout l'affaire d'Engineering » → **faux** : le **FinOps central** mène, avec **Procurement et Leadership** ; Engineering porte l'usage.
- « La cible de maturité se fixe à partir du score actuel + 1 » → **faux** : elle se fixe à partir du **besoin business**, avant la notation.
- « On priorise la capability au score le plus bas » → **faux** : on priorise le **plus grand écart** à la cible.
- Confondre **20/10/5** (prévision, page Maturity Model) et **20/15/12** (budget, page Budgeting).
- Confondre **70-85-90** (allocation) et **60-75-80** (couverture).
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
| Allocation | **Crawl débutant** : 62 % < repère Crawl de 70 % (pratiques Crawl présentes, seuil pas encore atteint) | **Walk** (≥ 85 %) | C'est la base de tout le reste (unit economics, showback). Roadmap : standard de tags obligatoire et policy « deny » à la création ; règle de répartition des coûts partagés ; showback mensuel |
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

**B.** La page Phases dit que les options de rate optimization *« require collaboration with procurement and leadership »*. Le FinOps central mène (page Rate Optimization), mais il ne figure pas parmi les choix : parmi les personas proposées, ce sont Procurement et Leadership.
- A : Engineering porte surtout l'**usage** optimization.
- C : Finance aide à fixer les règles de la stratégie, mais la page Phases cite Procurement + Leadership pour les taux ; Engineering va avec l'usage.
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
- https://www.finops.org/framework/capabilities/rate-optimization/ (FinOps central *primary driver* des achats de remises)
- https://www.finops.org/assets/terminology/ (ne définit ni les phases ni les niveaux de maturité)
- https://learn.microsoft.com/en-us/training/modules/get-started-with-finops/5-finops-phases (sous-titres, pas d'ordre strict)
- https://www.globaldots.com/resources/blog/optimizing-cloud-spend-through-finops-maturity-assessment/ (anciennes lenses avec Adoption, 2024)
