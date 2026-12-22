# FinOps Scopes — FinOps Certified Practitioner
> Fiche détaillée du sujet « Scopes » de la mind map de [01 — Définition, principes, scopes et personas](../01-principes-scopes-personas.md). Domaine officiel : **Scopes et catégories technologiques** (programme du [README](../../README.md) ; l'examen blanc l'estime dans « Phases, maturité et scopes », environ 6 questions sur 50, car la FinOps Foundation ne publie pas de pondération officielle).

## L'essentiel en 5 lignes
- Principe : un scope découpe la dépense selon une **décision business** (produit, cost center, environnement), pas selon l'infrastructure.
- Il fixe le **contexte de décision** : Personas engagées, Capabilities appliquées, Domains de succès. La catégorie est le *what*, le scope le *why*.
- On ne crée un scope que s'il améliore les décisions : ***few, simple, and purposeful***, car chacun ajoute de la charge.
- Il naît d'une **question de Leadership**, creusée avec les ***Five whys*** avant toute définition.
- Les scopes sont **situationnels** (ils s'éteignent une fois l'objectif atteint) et **pas toujours exclusifs** : exclure l'usage ou documenter son effet.

## Un segment aligné sur une construction business

Définition actuelle (Framework 2026) : *"A FinOps Scope is a defined segment of spending across technology categories, aligned to business constructs–such as product, cost center, or environment–that guide the application of FinOps to maximize technology value."*

### Le texte de la définition, fragment par fragment

| Fragment | Sens |
|---|---|
| *a defined segment of spending* | Un sous-ensemble délimité de la dépense |
| *across technology categories* | Il peut traverser plusieurs catégories (cloud + SaaS + data center…) |
| *aligned to business constructs* | Il suit une construction **business** : produit, cost center, environnement |
| *that guide the application of FinOps* | Il dit **comment** appliquer le Framework à ce segment |
| *to maximize technology value* | Finalité : la valeur, comme dans la définition du FinOps |

- La page d'accueil du Framework illustre les scopes par trois exemples : **Custom Scope**, **Product**, **Cost Center**, suivis d'un « + » (liste ouverte).
- Au-dessus des scopes, la page d'accueil place **Business Strategy** et **Technology Strategy** : ce sont elles qui façonnent les scopes.

### Decision context et practice profile
- *"The Technology Category is the 'what.' The Scope is the 'why.'"*
- *"FinOps Scopes establish the decision context and a shared reference to align stakeholders, activities, and outcomes within a FinOps practice."*
- Ce contexte permet de construire des ***practice profiles*** : quelles Personas, quelles Capabilities, quels Domains.
- Une pratique FinOps définit généralement **plusieurs scopes**. Pour chacun, on décide notamment :
  - à quelle **fréquence** chaque capability est exécutée ;
  - avec quelle **rigueur** la gouvernance s'applique ;
  - quels **niveaux de KPI** sont attendus ;
  - quelle **ampleur** ont les actions d'optimisation.
- Inclure ou exclure un élément du Framework doit être **intentionnel** ; on peut le visualiser en lisant le **poster du Framework de haut en bas** (du scope vers les personas, domaines et capabilities).

### Mêmes capabilities, réglages différents
- Le **but** d'une capability reste le même d'un scope à l'autre ; ses **inputs, KPIs, maturité et mesures du succès** varient.
- Exemple : *Forecasting* dans un scope « cloud global » exige une faible variance ; dans un scope « IA expérimentale », une variance plus large est acceptable.
- Exemple officiel de segment : un **Kubernetes hybride** (public cloud + data center de l'organisation) peut justifier un scope propre.

### Ce qu'un scope n'est pas
- *"Scopes Reflect Decision Context, Not Infrastructure Boundaries."*
- Un scope peut couvrir **plusieurs produits, cost centers ou environnements**.
- Plusieurs scopes peuvent exister **dans une même zone de dépense** si les objectifs diffèrent.
- Un scope n'est **pas** un compte, un abonnement, un fournisseur ou une source de données. La FAQ 2025 le dit : *"Scopes are not simply a data source or type of infrastructure."*

### Scope vs Capability vs Technology Category

| Élément | Question à laquelle il répond | Exemple |
|---|---|---|
| **Technology Category** | *Quoi* : quelle technologie consomme-t-on ? | Public Cloud, SaaS, AI |
| **Scope** | *Pourquoi* : quelle décision business veut-on éclairer ? | « Valeur de l'assistant IA du support » |
| **Capability** | *Comment* : quelle activité pratique-t-on ? | Allocation, Forecasting |
| **Domain** | *Pour quel résultat* ? | Quantify Business Value |

- FAQ 2025 : une capability décrit comment atteindre un résultat ; un scope est *"a collection of Capabilities for a specific context"*.

## Peu de scopes, simples et utiles

### Quand créer un scope
- *"Only Create a New Scope When It Enables Better Decisions."*
- Un nouveau scope se justifie seulement par un **résultat business distinct**, une **contrainte** ou un **contexte de décision** qui demande un traitement différent.
- *"Maintaining many Scopes introduces overhead, so Scopes should remain few, simple, and purposeful."*
- Un socle commun de capabilities, personas et domaines s'applique souvent à tous les scopes **avec peu de variations**.

### D'où vient un scope : la question de Leadership
- Les scopes ne naissent pas *"because a topic is interesting or because a Practitioner wants to analyze a new area of spend"*.
- Ils répondent à des **attentes business explicites**, le plus souvent exprimées par une **question de Leadership**.
- La question initiale suffit rarement : le practitioner doit comprendre **pourquoi** elle est posée et **quel résultat** est visé.

### La méthode Five whys (exemple officiel)

| Tour | Leadership répond |
|---|---|
| Question | *"What are we spending on AI?"* |
| Why ? 1 | Comprendre comment l'équipe A et l'équipe B utilisent l'IA |
| Why ? 2 | Investir dans le bon type d'infrastructure IA, au bon endroit, pour les équipes produit clés |
| Why ? 3 | Que ces produits innovent grâce à l'IA pour nous différencier |
| Why ? 4 | Rester devant les concurrents dans l'adoption de l'IA et gagner des parts de marché |

- Résultat : le FinOps passe de la **visibilité rétrospective** de la dépense au rôle de **partenaire stratégique**.
- Le practitioner peut alors cibler la dépense pertinente, identifier les décisions à influencer et décider si les scopes existants suffisent ou s'il en faut un nouveau.
- *"Only once this outcome and decision context is clear should a FinOps Scope be defined."*
- But : éviter une réponse *"technically correct but strategically unhelpful"* (ex. un tableau par abonnement cloud).

### Exemple officiel 2026 : un scope pour l'IA
Le Framework 2026 décrit un scope « IA » axé sur **la vitesse et la qualité** :

| Rubrique | Contenu de l'exemple |
|---|---|
| Business strategies | Accepter de dépenser plus et un peu de gaspillage pour aller plus vite ; soutenir l'innovation sans freiner la R&D ; surveiller l'empreinte carbone |
| Technology strategies | Entraînement en data center ; développement et inférence en public cloud ; frameworks tiers ; plateforme Kubernetes IA |
| Technology categories | Public Cloud (comptes AWS, Google, OCI précis) ; data center en colocation ; SaaS (IA facturée au token) |
| Personas engagées | Leadership (tenir informé) ; Product (approche agressive orientée features) ; Engineering (soutenir, informer, nettoyer sans gêner) ; Data Science (entraîner, soutenir, informer) |
| Capabilities clés | Data Ingestion (Walk), Anomaly Management (Run), Allocation, Reporting ; Estimating ; Rate Optimization (Crawl) ; Practice Operations |
| Cadence et maturité | Cadence la plus rapide ; faible maturité acceptable |

À retenir : un même scope peut viser **Run** sur une capability et **Crawl** sur une autre. La maturité cible dépend du scope ([Target maturity](../02-phases-maturite/06-target-maturity.md)).

## Chevauchement et cycle de vie

### Les scopes évoluent
- Beaucoup de pratiques démarrent avec un **scope par défaut aligné sur le cloud** (« Cloud FinOps »). Même ce scope *"is rarely about the technology itself"* : il reflète les objectifs de l'adoption du cloud (efficacité, modernisation, vitesse).
- Avec la maturité, on crée des scopes plus ciblés, définis par un contexte business. Exemples officiels :
  - la valeur d'un **portefeuille produit clé** ;
  - une **initiative d'innovation** ;
  - une **nouvelle application** pour conquérir vite un nouveau marché ;
  - la dépense liée à une **conformité SOC 2 ou FedRAMP**.
- Puis des scopes qui **traversent plusieurs catégories** (cloud, SaaS, data center, IA). L'IA renforce cette logique : le scope se définit par *"what the business is investing in"*, pas par l'endroit où tourne la technologie.

### Cycle de vie
- *"FinOps Scopes are situational, they flex in duration and intensity to match the business objective being served."*
- Le practitioner doit savoir reconnaître quand un scope **a rempli son rôle** : ajuster légèrement, ou laisser ses activités **s'éteindre** (*fade away*).
- *"The goal is to keep FinOps aligned with business priorities, not to preserve Scopes for their own sake."*
- Le Framework 2025 relie aussi le scope au cycle Inform → Optimize → Operate : les résultats de la phase Operate font évoluer le scope.

### Chevauchement
- *"FinOps Scopes are not always mutually exclusive."* Un usage peut être dans plusieurs scopes en même temps.
- Exemple officiel : un scope **cloud global** attend un forecast très précis et peu de variance ; un scope **IA agentique pour la productivité des développeurs** couvre une partie du même cloud mais tolère l'expérimentation et la variabilité.
- Deux options :
  1. **exclure** l'usage IA du scope cloud ;
  2. le **garder** dans le scope cloud en documentant explicitement sa contribution à la **variance du forecast**.

### Exemple chiffré : l'effet d'un scope IA sur la variance du forecast
Forecast mensuel du scope cloud : 500 000 $, dont 50 000 $ d'IA agentique. Réel : 470 000 $ hors IA + 80 000 $ d'IA = 550 000 $.
1. Variance globale : (550 000 − 500 000) / 500 000 = **+10 %**.
2. Variance hors IA : (470 000 − 450 000) / 450 000 = **+4,4 %**.
3. Variance de l'IA seule : (80 000 − 50 000) / 50 000 = **+60 %**.
4. Lecture : si la tolérance du scope cloud est de ±5 %, garder l'IA dedans le fait « échouer ». Soit on **l'exclut**, soit on **documente** que 30 000 $ sur 50 000 $ d'écart viennent de l'IA.

(Exemple illustratif ; les seuils de variance sont propres à chaque organisation.)

### Scopes et organisation
- Dans un modèle **hub and spoke**, chaque spoke peut gérer **des scopes différents** avec ses propres priorités, selon la stratégie de son business unit (Framework 2025). Voir [07 — Team models](07-team-models.md).

## Exemple guidé : définir un scope pas à pas
Contexte : e-commerce, dépense Azure 70 %, SaaS 15 %, Databricks 10 %, petit data center 5 %. Le CEO demande « combien dépense-t-on en IA ? ».

| Étape | Action | Résultat |
|---|---|---|
| 1. Partir de la question | Ne pas produire tout de suite un rapport par abonnement | Éviter la réponse *technically correct but strategically unhelpful* |
| 2. Five whys | Creuser avec le CEO | « Savoir si l'assistant IA du support réduit le coût par ticket » |
| 3. Vérifier les scopes existants | Le scope « cloud global » répond-il à la question ? | Non : il ne relie pas l'IA au coût par ticket |
| 4. Délimiter le segment | Azure OpenAI, jobs Databricks d'entraînement, SaaS de support | Scope **« IA service client »**, multi-catégories |
| 5. Choisir les personas | Leadership (sponsor), Product (support), Engineering IA, Finance | Practitioner responsable du scope |
| 6. Choisir capabilities et maturité | Allocation et Unit Economics prioritaires ; Rate Optimization en Crawl | Cadence rapide, faible maturité acceptée au départ |
| 7. Fixer KPIs et tolérances | Coût par ticket résolu ; variance de forecast tolérée plus large | Règle de chevauchement : IA exclue du scope cloud ou documentée |
| 8. Prévoir la fin | Revue trimestrielle de l'utilité du scope | Scope fermé ou absorbé quand la décision est prise |

Calcul du KPI à la fin du premier trimestre : coût du scope 54 000 $ ; 36 000 tickets résolus → coût par ticket = 54 000 / 36 000 = **1,50 $** (exemple illustratif). On compare à la baseline sans IA pour éclairer la décision du CEO.

## Historique : de « scope = techno » à « scope = décision business »

| Période | Définition / usage | À retenir |
|---|---|---|
| Oct. 2024 | Le TAC approuve les scopes comme nouvel élément du Framework | — |
| Mars 2025 (Framework 2025) | *"a segment of technology-related spending to which FinOps Practitioners apply FinOps concepts"* ; premiers scopes identifiés : **Public Cloud, SaaS, Data Center** | La Foundation ne limite pas les scopes ; chacun crée ses *custom scopes* |
| Mars 2026 (Framework 2026) | Définition actuelle *"…aligned to business constructs…"* ; Public Cloud, SaaS, Data Center deviennent des **Technology Categories** | Guidance enrichie : questions business, cycle de vie, chevauchements |

- Le Framework 2026 précise que cette guidance *"is simply improved documentation and does not represent a change to the original purpose of scopes"*.
- Une vieille question peut dire « les FinOps Scopes sont Public Cloud, SaaS et Data Center » : c'était la présentation 2025. Aujourd'hui, ce sont des **technology categories** ([04](04-technology-categories.md)).

## Tableaux de comparaison / de décision

### Faut-il créer un nouveau scope ?

| Situation | Décision |
|---|---|
| Un analyste trouve un poste de dépense « intéressant » | Non : pas d'attente business explicite |
| Le CEO demande « combien dépense-t-on en IA ? » | Pas encore : *Five whys* d'abord |
| Un objectif business distinct avec des attentes différentes (variance tolérée, cadence rapide) | Oui, si le scope existant ne permet pas de bien décider |
| Un objectif atteint (certification SOC 2 obtenue) | Simplifier ou laisser le scope s'éteindre |
| Un usage déjà couvert par le scope cloud mais avec d'autres attentes | Scope distinct possible : exclure ou documenter l'effet sur la variance |

### Bon et mauvais découpage

| Mauvais (infrastructure) | Bon (business) |
|---|---|
| Un scope par abonnement Azure | Un scope « lancement au Brésil » traversant cloud et SaaS |
| Un scope par fournisseur d'IA | Un scope « IA du support client » avec KPI coût par ticket |
| Un scope « Kubernetes » parce que c'est technique | Un scope « Kubernetes hybride » parce que la décision de placement est commune |

## Pièges d'examen
- « Un scope = un compte, un abonnement ou un fournisseur » : faux ; il suit un **besoin de décision business**.
- « Les scopes sont mutuellement exclusifs » : faux.
- « Il faut un scope par catégorie technologique » : faux ; un scope peut traverser plusieurs catégories et il en faut **peu**.
- « Un scope est permanent » : faux ; il est **situationnel** et peut s'éteindre.
- « On crée un scope dès qu'un dirigeant pose une question » : faux ; on clarifie d'abord la décision visée (*Five whys*).
- « La Foundation fixe la liste des scopes » : faux ; elle ne définit ni ne limite les scopes possibles.
- « Toutes les capabilities doivent viser le même niveau de maturité dans chaque scope » : faux ; un scope IA peut accepter une faible maturité.
- Confondre **scope** (pourquoi) et **technology category** (quoi).
- Réponse « build a report by subscription » à une question de direction : techniquement correcte, stratégiquement inutile.

## Questions flash
1. Définition actuelle d'un FinOps Scope ?
<details><summary>Réponse</summary>

*"A defined segment of spending across technology categories, aligned to business constructs–such as product, cost center, or environment–that guide the application of FinOps to maximize technology value."*
</details>

2. Quels trois éléments du Framework un scope détermine-t-il ?
<details><summary>Réponse</summary>

Les **Personas** engagées, les **Capabilities** appliquées, les **Domains** qui définissent le succès.
</details>

3. Quels trois adjectifs décrivent les scopes ?
<details><summary>Réponse</summary>

***Few, simple, and purposeful***.
</details>

4. Quelle technique pour comprendre une question de Leadership avant de créer un scope ?
<details><summary>Réponse</summary>

Les ***Five whys***.
</details>

5. Un usage peut-il appartenir à deux scopes ?
<details><summary>Réponse</summary>

Oui : les scopes ne sont pas toujours mutuellement exclusifs. On exclut l'usage d'un scope ou on documente son effet sur la variance.
</details>

6. Que se passe-t-il quand l'objectif d'un scope est atteint ?
<details><summary>Réponse</summary>

On l'ajuste ou on laisse ses activités s'éteindre : on ne garde pas un scope pour lui-même.
</details>

7. Quels exemples de scopes la page d'accueil du Framework affiche-t-elle ?
<details><summary>Réponse</summary>

**Custom Scope**, **Product**, **Cost Center** (plus un « + »).
</details>

8. Scope vs technology category en deux mots ?
<details><summary>Réponse</summary>

La catégorie est le **what**, le scope est le **why**.
</details>

9. Forecast 500 k$ dont 50 k$ d'IA ; réel 550 k$ dont 80 k$ d'IA. Variance globale et hors IA ?
<details><summary>Réponse</summary>

Globale +10 % ; hors IA (470 vs 450 k$) +4,4 % ; IA seule +60 %.
</details>

10. Quels étaient les premiers « scopes » du Framework 2025 ?
<details><summary>Réponse</summary>

Public Cloud, SaaS, Data Center : ce sont aujourd'hui des technology categories.
</details>

## Sources
- https://www.finops.org/framework/scopes/ — définition, decision context, practice profiles, règles de création, évolution, Five whys, cycle de vie, chevauchement
- https://www.finops.org/framework/ — exemples Custom Scope / Product / Cost Center, Business Strategy et Technology Strategy
- https://www.finops.org/insights/2026-finops-framework/ — définition affinée, *what* vs *why*, exemple de scope IA, guidance 2026
- https://www.finops.org/insights/2025-finops-framework/ — définition 2025, premiers scopes Public Cloud / SaaS / Data Center, FAQ scope vs capability, scopes non exclusifs, hub and spoke et scopes
- Contenu FinOps Foundation sous licence CC BY 4.0, cité et paraphrasé.
