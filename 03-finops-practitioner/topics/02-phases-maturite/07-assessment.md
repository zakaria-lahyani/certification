# FinOps Assessment : mesurer la maturité — FinOps Certified Practitioner
> Fiche détaillée du sujet « Assessment » de la mind map de [02 — Phases et modèle de maturité](../02-phases-maturite.md). Domaine officiel : **FinOps Maturity Model**, via la capability **FinOps Assessment** du domaine *Manage the FinOps Practice* ; pondération non publiée par la FinOps Foundation (voir le [programme](../../README.md)).

## L'essentiel en 5 lignes
- **Principe** : un FinOps Assessment mesure, de façon répétable, l'écart entre la maturité actuelle d'une capability et la cible fixée par le besoin business.
- C'est une **capability** du domaine **Manage the FinOps Practice**, pas une phase ; 3 activités : **Define Assessment Goals**, **Set Assessment Baseline**, **Continuous Assessment**.
- On évalue **peu de capabilities** sur un **petit target group** ; l'équipe FinOps **s'auto-évalue d'abord**, puis élargit aux BU.
- Guide du working group : **5 lenses** notées **0 à 4** (**20 max**) ; cible fixée **avant** la notation ; priorité au plus grand **écart**.
- Cadence de la capability : **annuelle** (Crawl), **semestrielle ou trimestrielle** (Walk), **trimestrielle** (Run) ; le guide ajoute des réévaluations sur **déclencheur**.

## La capability FinOps Assessment : objectifs, base de référence, réévaluation
### Définition et place dans le framework
- Domaine : **Manage the FinOps Practice** (avec Executive Strategy Alignment, FinOps Practice Operations, Governance Policy & Risk, FinOps Education & Enablement, Invoicing & Chargeback, Automation Tools & Services, Intersecting Disciplines). Voir [01 — Lead](../06-manage-finops-practice/01-lead.md).
- Définition : *« Conducting repeatable, measurable, thoughtful analysis of the maturity of a FinOps Practice »*, soit une **analyse répétable, mesurable et réfléchie de la maturité** d'une pratique FinOps, dans le contexte du FinOps Framework.
- Usages : permettre à l'équipe FinOps de **mesurer sa propre efficacité**, **relier** ses activités aux **objectifs de l'organisation**, trouver les **axes de maturation** où progresser apporte de la valeur.
- Démarche : comprendre l'**état actuel** → définir un **état cible** aligné sur les objectifs → tracer le **chemin** entre les deux.
- Un assessment peut se faire **à n'importe quel stade** du parcours FinOps.
- Associer des **KPIs** à l'objectif aide à repérer où les objectifs ne sont pas atteints.
- **Objectif secondaire** (page capability) : favoriser la **collaboration et la compréhension entre personas**, renforcer une **terminologie commune** et une **culture de la conscience des coûts**.

### Target group : s'auto-évaluer d'abord, puis élargir
- On évalue en général un **Target Group** : un **sous-ensemble représentatif** de l'organisation (BU, ligne de produits, équipe d'ingénierie, avec ses personas).
- *« Assessments are more effective when assessing a subset of FinOps Capabilities and a small Target Group »* : évaluer **tout le framework sur toute l'entreprise** est la mauvaise réponse type.
- *« FinOps teams should self-assess before moving out to other Target Groups »* : l'**équipe FinOps s'évalue d'abord elle-même**, puis élargit (BU pilote, équipes de Champions).
- Pourquoi : on apprend la méthode sur soi, on calibre les questions, on évite de mobiliser toute l'entreprise pour une première mesure peu fiable.
- Des **target groups différents** peuvent justifier des **capabilities différentes** à évaluer.
- Le guide du working group prévient : *« a wide Boundary or broad Group multiplies stakeholder conversations »* jusqu'à fatiguer les participants et rendre les données difficiles à comparer. Il recommande de choisir la Boundary **avec un leadership transverse**, pas au sein de la seule équipe FinOps.

### Les 3 groupes d'activités (page capability)

| Activité | Contenu |
|---|---|
| **Define Assessment Goals** | Comprendre la maturité des capabilities et **choisir celles à évaluer** ; identifier les **groupes de l'organisation** qui tireraient profit d'un assessment |
| **Set Assessment Baseline** | Choisir le **processus et l'outillage** ; faire une **première évaluation** au bon niveau de détail |
| **Continuous Assessment** | Planifier les **réévaluations**, ou **étendre** le périmètre / les équipes ; **revoir les objectifs** ; réévaluer au besoin |

### Maturité de la capability FinOps Assessment elle-même

| Niveau | Caractéristiques (page capability) |
|---|---|
| **Crawl** | Assessment **annuel** de l'équipe FinOps centrale, pour des environnements relativement simples ; objectifs annuels liés à des KPIs ; documentation manuelle possible |
| **Walk** | Assessments **semestriels ou trimestriels** avec l'équipe centrale ; objectifs annuels suivis et ajustés ; focus sur les capabilities dont les KPIs ratent la cible |
| **Walk** (suite) | **Formats cohérents** pour comparer ; un assesseur désigné avec une **banque de questions** ; BU ou Champions évalués **de façon irrégulière** |
| **Run** | Assessments **trimestriels** de l'équipe centrale (environnements complexes ou distribués) ; **plus de capabilities** évaluées ; **plusieurs assesseurs formés** ; **dépôt central** des assessments passés et questions standard par capability |
| **Run** (suite) | BU évaluées **régulièrement** par des **FinOps Champions** dédiés ; résultats partagés avec les équipes partenaires ; formation à l'évaluation partagée avec Engineering et les autres personas |

Moyen mnémotechnique **« 1 · 2-4 · 4 »** : 1 assessment par an (Crawl), 2 à 4 (Walk), 4 (Run).

### KPIs du programme d'assessment (page capability)

| KPI | Exemple de lecture |
|---|---|
| Nombre d'assessments réalisés par an, par capability évaluée | 4 par an sur Allocation |
| % de Business Units évaluées | 6 BU sur 10 = 60 % |
| % du FinOps Framework évalué | 5 capabilities sur 22 ≈ 23 % |
| Nombre d'employés formés pour mener des assessments | 8 assesseurs |

Chaque capability a en outre ses **propres KPIs**, documentés dans la **KPI Library** de la FinOps Foundation. Pour se comparer au marché, la page cite les données **State of FinOps** comme benchmark.

### Personas (page capability)

| Persona | Rôle |
|---|---|
| **FinOps Practitioner** | Porter des assessments **cohérents et exacts** ; s'assurer qu'il y a assez d'**assesseurs formés** ; utiliser les résultats pour fixer les objectifs de la pratique |
| **Leadership** | **Fixer des objectifs business clairs** pour que l'assessment mesure l'impact ; **financer et prioriser** les assessments ; encourager la participation des BU et la transparence |
| Product | Participer **franchement** ; défendre l'assessment dans sa BU ; appliquer les enseignements au **sprint planning** et aux décisions produit |
| Finance | Participer franchement ; défendre l'assessment ; appliquer les enseignements aux **décisions financières** |
| Procurement | Participer franchement ; défendre l'assessment ; appliquer les enseignements aux **décisions d'achat** |
| Engineering | Participer franchement ; défendre l'assessment ; appliquer les enseignements aux **décisions d'architecture** |

Entrées citées : **FinOps Framework Assessment Tool** et **FinOps Framework Assessment Paper** ; ressource associée : **FinOps Assessment Guide** (working group).

## La méthode du working group : 5 lenses notées de 0 à 4
### Le cycle d'un assessment (guide actuel)
Le guide du working group décrit une boucle en 4 étapes, lancée par un **déclencheur** ou une **cadence régulière** :

| Étape | Contenu |
|---|---|
| **Define** | Choisir le **Group** (BU, ligne de produits, équipe) et la **Boundary** (capabilities évaluées, éventuellement dans des scopes ou catégories technologiques) ; garder une Boundary **étroite**, validée avec un leadership transverse |
| **Define** (suite) | Identifier les participants ; **fixer les Target Scores**, les **Target Outcomes** et une éventuelle **pondération des lenses** |
| **Measure** | Expliquer le but et la Boundary ; parcourir les **Discovery Questions** de chaque lens ; réunir des **preuves documentées** ; noter chaque lens de **0 à 4** ; l'**Actual Score** = somme (ou somme pondérée) ; consigner les désaccords et leur résolution |
| **Analyze** | Comparer réel et cible **par lens et par capability** ; trier par **taille de l'écart**, pas par score brut ; chercher des motifs (une lens faible partout) ; suivre les tendances d'un cycle à l'autre |
| **Act** | Traduire en **actions**, évaluer chacune en **impact et complexité**, les regrouper en tranches (**Now, Next, Later**), donner **un seul responsable** par action ; publier un **rapport de résultats** |

Correspondance avec la page capability : Define ≈ *Define Assessment Goals* ; Define + Measure ≈ *Set Assessment Baseline* ; la répétition du cycle ≈ *Continuous Assessment*.

### Les 5 lenses actuelles

| Lens | Question posée |
|---|---|
| **Knowledge** | Le groupe comprend-il la capability assez bien pour agir ? |
| **Process** | Les actions et leur documentation sont-elles efficaces, à temps et proportionnées ? |
| **Metrics** | Les mesures sont-elles bien définies et **réellement utilisées** pour décider ? |
| **Automation** | Les tâches répétables aux décisions prévisibles sont-elles automatisées ? (l'automatisation assistée par IA ne compte que si ses sorties sont *« trusted, reviewed, and governed »*) |
| **Outcomes** | La capability produit-elle la valeur business attendue, mesurée contre le **Target Outcome** ? |

Mnémotechnique : **« Savoir, faire, mesurer, automatiser, récolter »** : on comprend (Knowledge), on agit avec méthode (Process), on mesure (Metrics), on automatise (Automation), on récolte les résultats (Outcomes). C'est l'ordre du guide.

### L'échelle de notation 0-4

| Score | Knowledge | Process | Metrics | Automation | Outcomes |
|---|---|---|---|---|---|
| 0 | No Knowledge | No Process | No Metrics | No Automation | Missed |
| 1 | Partial Knowledge | Emerging Process | Identified Metrics | Automation Identified | Falling Short |
| 2 | Working Knowledge | Functional Process | Baseline Metrics | Early Automation | Approaching |
| 3 | Applied Knowledge | Scaled Process | Decision-Informing Metrics | Broad Automation | Meeting |
| 4 | Knowledge Leadership | Optimized Process | Business-Linked Metrics | Full Automation | Exceeding |

- 5 lenses × 4 points = **20 points maximum** par capability ; la **pondération** des lenses est **optionnelle**.

### Anciennes lenses
- Supports 2024 et antérieurs : **Knowledge, Process, Metrics, Adoption, Automation**.
- Actuel : **Outcomes** remplace **Adoption**. Si une question liste *Adoption*, elle s'appuie sur l'ancienne version ; raisonne avec le même barème (5 lenses × 0-4).

### Exemple de Discovery Questions (guide, annexe B)
- Knowledge : *« Who in this Group could explain this Capability, unprompted, without checking documentation first? »*
- Metrics : *« What number would tell you this Capability is working? Does that number exist today? »*
- Outcomes : *« What specific outcome is this Capability supposed to produce, in plain terms? »*

### Exemple chiffré : noter et analyser
Group : BU e-commerce ; Boundary : Allocation et Anomaly Management. Cibles fixées **avant** la notation.

| Capability | Lens | Cible | Réel | Écart |
|---|---|---|---|---|
| Allocation | Knowledge | 3 | 3 | 0 |
| | Process | 3 | 2 | −1 |
| | Metrics | 3 | 1 | −2 |
| | Automation | 2 | 1 | −1 |
| | Outcomes | 3 | 2 | −1 |
| | **Total** | **14** | **9** | **−5** |
| Anomaly Management | Knowledge | 3 | 2 | −1 |
| | Process | 3 | 1 | −2 |
| | Metrics | 2 | 1 | −1 |
| | Automation | 3 | 0 | −3 |
| | Outcomes | 3 | 1 | −2 |
| | **Total** | **14** | **5** | **−9** |

1. Totaux : Allocation 3 + 2 + 1 + 1 + 2 = **9/20** ; Anomaly Management 2 + 1 + 1 + 0 + 1 = **5/20**.
2. Écarts à la cible : −5 et **−9** → on trie par **taille de l'écart** : Anomaly Management d'abord.
3. Motif : la lens **Metrics** et la lens **Automation** sont faibles sur les deux capabilities → action transverse (définir les KPIs, outiller la détection).
4. Act : *Now* = détection automatisée des anomalies (responsable : lead plateforme) ; *Next* = KPI de % alloué publié chaque mois (responsable : FinOps Practitioner) ; *Later* = correction automatique des tags.

### Exemple chiffré : le score brut trompe
Allocation : réel **10/20**, cible 14 → écart **4**. Anomaly Management : réel **9/20**, cible 10 → écart **1**.
On traite d'abord **Allocation** : son score brut est meilleur, mais son **écart à la cible** est plus grand.

### Exemple chiffré : pondération optionnelle
Si l'organisation pondère *Outcomes* × 2 (les autres × 1), le maximum passe à 4 × 4 + 4 × 2 = **24**. Allocation réelle : 3 + 2 + 1 + 1 + 2 × 2 = **11/24** ≈ 46 % (contre 9/20 = 45 % sans pondération).

## Fixer la cible avant de noter
### Les règles du guide
- La cible *« comes from what the business needs from the Capability, not from your current results »*.
- Relier chaque cible à une **raison business précise** et **noter qui l'a validée**.
- Fixer les cibles **de façon collaborative** (équipe FinOps + parties prenantes / experts) ; une **cible provisoire** est acceptable si elle est revue après le premier cycle.
- Pour *Outcomes* : convenir du **Target Outcome**, de la **preuve** qui le démontrera et de la **période** couverte.
- Exemple du guide : *« Perhaps 12 out of 20 is "good enough" for your present roadmap »*, surtout pour une capability nouvelle, *« But don't just pick a number »* : le chiffre doit découler du résultat business attendu.

### Score et Crawl / Walk / Run : deux échelles distinctes
- Le guide rappelle : *« Reaching Run is not the goal, and it is not the end of the line »*.
- Une capability *« can sit at Crawl and meet its Target Score, or sit at Run and miss it »* : un score sur 20 ne se convertit pas en niveau de maturité.

### Pourquoi avant ?
- Une cible fixée après la notation risque d'être calée sur le score obtenu (« actuel + 1 ») au lieu du besoin.
- La cible sert à mesurer un **écart**, pas à valider un résultat. Voir [06 — Target maturity](06-target-maturity.md).

### Réévaluer
- Cadence du guide : **annuelle** pour les capabilities stables, **trimestrielle ou semestrielle** pour celles qu'on fait mûrir activement ; ou sur **déclencheur** (nouvelle catégorie technologique, jalon, réorganisation).
- Garder **la même Boundary et le même Group** pour que les résultats restent **comparables**.

## Préparer un premier assessment : checklist (approfondissement)
1. Obtenir un **sponsor** (Leadership) et des **objectifs business** explicites.
2. Choisir le **Group** : une BU ou une équipe représentative, pas toute l'entreprise.
3. Choisir la **Boundary** : quelques capabilities liées aux objectifs (2 à 5 dans un premier temps, ordre de grandeur indicatif, non officiel) (ex. Allocation, Anomaly Management).
4. Fixer les **Target Scores** et **Target Outcomes**, avec la raison business et le nom de qui les valide.
5. Préparer les **Discovery Questions** et la liste des **preuves** attendues (rapports, policies, dashboards).
6. Mener les entretiens, **noter chaque lens de 0 à 4**, consigner les désaccords.
7. Analyser les **écarts**, publier le rapport, lancer les actions **Now / Next / Later** avec un responsable chacune.
8. Planifier la **réévaluation** avec la même Boundary et le même Group.

### Exemple de déroulé sur 4 semaines (Group = l'équipe FinOps elle-même)

| Semaine | Action |
|---|---|
| 1 | Objectifs avec le sponsor ; Boundary = 3 capabilities prioritaires (ex. Allocation, Reporting & Analytics, Anomaly Management) |
| 2 | Target Scores selon le besoin ; Discovery Questions ; collecte de preuves (dashboards, procédures, KPIs) |
| 3 | Notation des 5 lenses de 0 à 4 ; calcul des écarts à la cible |
| 4 | Actions *Now / Next / Later* avec un responsable chacune ; court rapport au sponsor ; date du prochain assessment (annuel en Crawl) |

- Ensuite : même Boundary et même Group pour comparer, puis élargir à une BU pilote.
- Écueil : transformer l'assessment en **audit sanction**. Le framework attend une participation **franche** de chaque persona et une culture de **transparence** soutenue par Leadership.

## Tableaux de comparaison / de décision
### Bonne ou mauvaise pratique d'assessment

| Bonne pratique | Mauvaise pratique |
|---|---|
| Sous-ensemble de capabilities, petit target group | Tout le framework, toute l'entreprise, d'un coup |
| Cible fixée avant, depuis le besoin business | Cible = score actuel + 1, fixée après |
| Preuves documentées | Notes sur simple déclaration |
| Tri par taille de l'écart | Tri par score brut |
| Un responsable par action | Actions sans propriétaire |
| Réévaluation planifiée, même Boundary | Assessment unique à la création de l'équipe |

### Cadence d'assessment : deux sources, deux angles

| Source | Angle | Cadence |
|---|---|---|
| Page capability FinOps Assessment | Maturité de la **pratique d'assessment** | Annuelle (Crawl), semestrielle ou trimestrielle (Walk), trimestrielle (Run) |
| Guide du working group | Stabilité de la **capability évaluée** | Annuelle si stable, trimestrielle ou semestrielle si en maturation, ou sur déclencheur |

### Reconnaître le niveau de la capability Assessment

| Indice dans la question | Niveau |
|---|---|
| *Annual assessment of the core FinOps team* | Crawl |
| *Designated assessor with a documented question bank* | Walk |
| *BU assessed regularly by dedicated FinOps Champions, central repository* | Run |

### Maturity Model ou lenses ?

| | Crawl / Walk / Run | Lenses 0-4 |
|---|---|---|
| Source | Page Maturity Model + pages capabilities | Guide du working group FinOps Assessment |
| Granularité | 3 niveaux par capability | 5 lenses × 5 scores par capability |
| Usage | Langage commun, repères | Mesure fine, écart à la cible, plan d'action |

## Pièges d'examen
- « Évaluer tout le framework sur toute l'entreprise » → faux : **sous-ensemble** de capabilities, **petit target group**.
- « Cible = score actuel + 1 » → faux : cible = **besoin business**, fixée **avant** la notation.
- « L'assessment se fait une fois, à la création de l'équipe » → faux : **Continuous Assessment**, réévaluations planifiées.
- « FinOps Assessment est une phase » → faux : c'est une **capability** du domaine **Manage the FinOps Practice**.
- « Les lenses vont de 1 à 5 » → faux : **0 à 4**, max **20** par capability.
- Lens actuelle **Outcomes** (l'ancienne liste avait **Adoption**).
- « Leadership note les capabilities » → faux : Leadership **fixe les objectifs business** et **alloue les ressources** ; le Practitioner porte la cohérence des assessments.
- « On priorise la capability au score le plus bas » → faux : on trie par **taille de l'écart** à la cible.
- « Commencer par évaluer les BU » → faux : l'équipe FinOps **s'auto-évalue d'abord**, puis élargit.
- « Un score de 16/20 signifie Run » → faux : score et niveau Crawl/Walk/Run sont deux échelles distinctes.
- Crawl de la capability Assessment = **annuel** ; Run = **trimestriel** avec plusieurs assesseurs formés.

## Questions flash
1. Définition officielle de FinOps Assessment ?
<details><summary>Réponse</summary>

*« Conducting repeatable, measurable, thoughtful analysis of the maturity of a FinOps Practice »*.
</details>

2. Dans quel domaine se trouve la capability FinOps Assessment ?
<details><summary>Réponse</summary>

**Manage the FinOps Practice**.
</details>

3. Les 3 groupes d'activités de la capability ?
<details><summary>Réponse</summary>

**Define Assessment Goals**, **Set Assessment Baseline**, **Continuous Assessment**.
</details>

4. Les 5 lenses actuelles ?
<details><summary>Réponse</summary>

**Knowledge, Process, Metrics, Automation, Outcomes** (l'ancienne liste avait Adoption au lieu d'Outcomes).
</details>

5. Échelle et score maximal par capability ?
<details><summary>Réponse</summary>

**0 à 4** par lens, **20** au maximum (pondération optionnelle).
</details>

6. Cadence d'assessment en Crawl, Walk, Run (page capability) ?
<details><summary>Réponse</summary>

**Annuelle** ; **semestrielle ou trimestrielle** ; **trimestrielle**.
</details>

7. Quel est le rôle de Leadership dans un assessment ?
<details><summary>Réponse</summary>

Fixer des **objectifs business clairs**, **prioriser les ressources**, encourager la participation des BU et la transparence.
</details>

8. Cite deux KPIs du programme d'assessment.
<details><summary>Réponse</summary>

Nombre d'assessments par an (par capability), % de BU évaluées, % du framework évalué, nombre d'employés formés pour évaluer.
</details>

9. Allocation : écart −5 ; Anomaly Management : écart −9. Laquelle traiter d'abord ?
<details><summary>Réponse</summary>

**Anomaly Management** : on trie par **taille de l'écart** à la cible.
</details>

10. Les 4 étapes du cycle décrit par le guide du working group ?
<details><summary>Réponse</summary>

**Define, Measure, Analyze, Act**.
</details>

## Sources
- https://www.finops.org/framework/capabilities/finops-assessment/ — définition, domaine, auto-évaluation d'abord, objectif secondaire, 3 activités, maturité Crawl/Walk/Run, KPIs, State of FinOps, personas, entrées
- https://www.finops.org/wg/finops-assessment/ — cycle Define / Measure / Analyze / Act, 5 lenses, échelle 0-4, 20 points, cible avant notation (exemple 12/20), Run n'est pas le but, Boundary étroite, réévaluation, Discovery Questions
- https://www.finops.org/framework/maturity-model/ — référence à l'assessment comme rubrique de positionnement
- https://www.globaldots.com/resources/blog/optimizing-cloud-spend-through-finops-maturity-assessment/ — anciennes lenses (Adoption), 2024
