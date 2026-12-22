# Les six FinOps Principles — FinOps Certified Practitioner
> Fiche détaillée du sujet « Six Principles » de la mind map de [01 — Définition, principes, scopes et personas](../01-principes-scopes-personas.md). Domaine officiel : **Définition et principes** (programme du [README](../../README.md) ; l'examen blanc l'estime à environ 8 questions sur 50 sous « Principes, définition et culture », car la FinOps Foundation ne publie pas de pondération officielle).

## L'essentiel en 5 lignes
- Principe : six règles **sans ordre ni hiérarchie** (*in no particular order*), une *north star* à pratiquer toutes ensemble.
- Les six : collaborer, la valeur guide, chacun possède son usage, données fiables et rapides, enablement central, coût variable.
- Tension clé : l'**usage** est décentralisé (principe 3), les **taux** (engagements, remises) sont centralisés (principe 5) pour les économies d'échelle.
- Framework 2025 : **4 principes** reformulés, première modification depuis **2019** ; les principes 1 et 6 sont inchangés.
- Le principe 6 garde seul le mot *cloud* : il demande de **décider selon le modèle de coût**, pas de tout passer à la demande.

## Vue d'ensemble

| # (ordre d'affichage) | Principe officiel | Idée en une ligne | Phrase la plus testée |
|---|---|---|---|
| 1 | **Teams need to collaborate** | Tout le monde travaille ensemble, par catégorie technologique | *"Teams work together to continuously improve for efficiency and innovation."* |
| 2 | **Business value drives technology decisions** | La valeur, pas la dépense totale, guide les choix | *"Make conscious trade-off decisions among cost, quality, and speed."* |
| 3 | **Everyone takes ownership for their technology usage** | La responsabilité du coût descend jusqu'aux équipes | *"…consider cost as a first-class metric from the beginning of the software development lifecycle."* |
| 4 | **FinOps data should be accessible, timely, and accurate** | Données partagées vite, pour tous, fiables | *"Fast feedback loops result in more efficient behavior."* |
| 5 | **FinOps should be enabled centrally** | Une fonction centrale facilite et achète en gros | *"Rate, commitment, and discount optimization are best centralized…"* |
| 6 | **Take advantage of the variable cost model of the cloud** | Choisir selon le modèle de coût, planifier en continu | *"Embrace just-in-time prediction, planning, and purchasing of capacity…"* |

- Phrase d'introduction officielle : *"FinOps Principles act as a north star, guiding the activities of our FinOps practice."* Et : *"These principles are in no particular order"* ; tous doivent être pratiqués.
- Moyen mnémotechnique : **« Ces Bons Outils Donnent Ces Valeurs »** → Collaborate · Business value · Ownership · Data · Centrally · Variable.

## Principe 1 : les équipes collaborent

### Texte officiel
- *"Finance, technology, product, and leaders work together to manage each technology category at the speed and granularity each requires."*
- *"Coordination from executives to engineers, and across all Personas ensures everyone is focused on the most valuable strategic goals."*
- *"Teams work together to continuously improve for efficiency and innovation."*

### À comprendre
- **Chaque catégorie a son rythme** : un public cloud se pilote à la journée, un contrat de licence au cycle de renouvellement. La collaboration s'adapte à *"the speed and granularity each requires"*.
- La coordination va **du haut vers le bas** (*executives to engineers*) et **en travers** (*across all Personas*).
- Amélioration **continue** : ni projet ponctuel, ni audit annuel.
- C'est le principe cité dans la définition (*through collaboration*) et dans le programme FinOps Champions, qui doit éviter les *Communication Silos* ([07 — Team models](07-team-models.md)).

### Symptômes de violation
- Finance découvre la facture en fin de mois sans parler aux ingénieurs.
- Procurement renouvelle un contrat sans consulter FinOps ni ITAM.
- Chaque équipe travaille en silo avec ses propres chiffres.

## Principe 2 : la valeur business guide les décisions

### Texte officiel
- *"Unit economics and value-based metrics demonstrate business impact better than just aggregate or categorized technology spend."*
- *"Make conscious trade-off decisions among cost, quality, and speed."*
- *"Use the strengths of each technology category to derive value and support innovation."*
- *"Differentiate with FinOps Scopes to target the business value of specific organizational goals."*

### À comprendre
- **Unit economics > dépense agrégée** : 120 000 $ pour 1,5 M commandes (0,08 $/commande) vaut mieux que 100 000 $ pour 1 M (0,10 $/commande). Voir [Unit Economics](../04-quantify-business-value/05-unit-economics.md).
- **Triangle coût / qualité / vitesse** : on choisit consciemment ; parfois plus cher et plus rapide est le bon choix.
- **Forces de chaque catégorie** : on place la charge là où elle crée le plus de valeur (public cloud pour l'élasticité, data center pour une charge stable, etc.).
- **Scopes** : le principe cite explicitement les FinOps Scopes pour viser la valeur d'objectifs précis ([03 — Scopes](03-scopes.md)).
- Le Framework 2026 donne à ce principe une **structure opérationnelle au niveau exécutif** via la capability *Executive Strategy Alignment*.

### Symptômes de violation
- On impose la plus petite taille de VM partout ; la latence double et la conversion chute.
- On pilote uniquement la dépense totale, sans unit cost.
- On refuse un investissement qui ferait baisser le coût par transaction parce que la facture monterait.

## Principe 3 : chacun possède son usage

### Texte officiel
- *"Accountability of usage and cost is pushed to the edge, with engineers taking ownership of costs from architecture design to ongoing operations."*
- *"Individual feature and product teams are empowered to manage their own mix of technology usage against budgets they help control."*
- *"Decentralize the decision-making around cost-effective architecture, resource usage, and optimization."*
- *"Technical teams must consider cost as a first-class metric from the beginning of the software development lifecycle."*

### À comprendre
- ***Pushed to the edge*** : la responsabilité va aux équipes qui consomment, pas à une fonction centrale.
- **De la conception à l'exploitation** : le coût se pense dès l'architecture (*shift left*), pas après la mise en production.
- ***Budgets they help control*** : les équipes participent à fixer leurs budgets, elles ne les subissent pas.
- ***First-class metric*** : le coût est une métrique d'ingénierie au même titre que la performance ou la disponibilité.
- Décentralisé = décisions d'**architecture, d'usage et d'optimisation d'usage**. Les achats d'engagements restent centraux (principe 5).

### Symptômes de violation
- « Le coût, c'est le problème de la Finance (ou de l'équipe FinOps) ; nous, on livre. »
- Les ingénieurs ne regardent le coût qu'à réception de la facture.
- L'équipe centrale doit approuver chaque déploiement (goulot d'étranglement et déresponsabilisation).

## Principe 4 : des données accessibles, rapides et exactes

### Texte officiel
- *"Process and share cost data as soon as it becomes available."*
- *"Real-time visibility autonomously drives better technology utilization."*
- *"Fast feedback loops result in more efficient behavior."*
- *"Consistent visibility into technology spend is provided to all levels of the organization."*
- *"Create, monitor, and improve real-time financial forecasting and planning."*
- *"Trending and variance analysis helps explain cost trends."*
- *"Internal team benchmarking drives best practices and celebrates wins."*
- *"Use FOCUS and other methods to continuously improve normalization, accuracy and consistency in data across technology categories."*

### Les trois adjectifs

| Adjectif | Phrases officielles qui le portent | Contraire à reconnaître |
|---|---|---|
| **Accessible** | *Consistent visibility… to all levels of the organization* | Rapport réservé au CFO |
| **Timely** | *as soon as it becomes available* · *Real-time visibility* · *Fast feedback loops* | Rapport à M+6 semaines |
| **Accurate** | *Use FOCUS… normalization, accuracy and consistency* · *Trending and variance analysis* | Chiffres différents selon l'outil |

### À comprendre
- **Boucle de rétroaction rapide** : un ingénieur qui voit l'effet de son changement le lendemain corrige vite ; à M+1, il a oublié.
- **Benchmarking interne** : comparer les équipes pour diffuser les bonnes pratiques et ***célébrer les réussites***, pas pour sanctionner.
- **FOCUS** est cité nommément : la normalisation entre catégories fait partie du principe. Voir [FOCUS](../03-understand-usage-cost/02-focus.md).
- *Accurate* a été ajouté en 2025 : *"data has always needed to be accurate"*.

### Symptômes de violation
- Rapports mensuels à six semaines, envoyés au seul CFO.
- Deux outils donnent deux totaux différents ; personne ne sait lequel croire.
- Aucune analyse de variance entre forecast et réel.

## Principe 5 : une fonction centrale rend le FinOps possible

### Texte officiel
- *"A centralized FinOps function encourages, evangelizes, and enables best practices in a shared accountability model."*
- *"Executive level communication and business and technology strategies alignment is better enabled through a central team or function."*
- *"Rate, commitment, and discount optimization are best centralized to take advantage of economies of scale and allows Engineers to stay focused on optimizing their usage."*

### À comprendre
- Trois rôles de la fonction centrale :
  1. **diffuser les bonnes pratiques** (*encourages, evangelizes, and enables*) dans un modèle de responsabilité **partagée** ;
  2. **parler à la direction** et aligner stratégies business et technologique ;
  3. **centraliser les taux** : réservations, savings plans, committed use discounts, remises négociées. Le FinOps central (l'équipe FinOps) mène ces achats, avec Procurement (programmes négociés) et Leadership (soutien à l'achat central).
- Pourquoi centraliser les taux : **économies d'échelle** (un portefeuille d'engagements couvre l'ensemble de l'organisation) et **division du travail** (les ingénieurs se concentrent sur l'usage). Voir [Rate Optimization](../05-optimize-usage-cost/03-rate-optimization.md).
- Ancien nom : *"A centralized team drives FinOps"*. Le nouveau verbe **enabled** décrit mieux *"the bottoms-up approach that FinOps employs"* : le centre facilite, il ne pilote pas tout.
- « Centralement » ne veut pas dire « une équipe centrale obligatoire » : une fonction centrale peut être un comité virtuel ou un hub ([07](07-team-models.md)).

### Calcul : pourquoi un portefeuille central couvre mieux
Trois équipes ont chacune une charge de base stable ; un engagement couvre une consommation horaire fixe.

| Équipe | Base stable (heures-instances/h) | Achat isolé prudent (80 % de la base) |
|---|---|---|
| A | 40 | 32 |
| B | 35 | 28 |
| C | 25 | 20 |
| **Total** | **100** | **80** |

1. Achat **isolé** : chaque équipe se protège contre ses propres creux → 80 couverts sur 100, soit 80 % de couverture.
2. Achat **central** : les creux d'une équipe sont compensés par les pics d'une autre ; si l'agrégat ne descend jamais sous 95, le central peut couvrir 95 → **95 %** de couverture.
3. Les 15 points de couverture en plus passent du tarif à la demande au tarif remisé, sans risque de sous-utilisation.

Ces chiffres sont **illustratifs** (exemple pédagogique, pas une donnée du Framework).

### Symptômes de violation
- Chaque équipe achète ses propres réservations, avec chevauchements et engagements inutilisés.
- Aucune fonction ne diffuse les bonnes pratiques ni ne parle à la direction.

## Principe 6 : tirer parti du modèle de coût variable

### Texte officiel
- *"Each technology category — public cloud, data center, SaaS, Licenses, Data Cloud Platforms, etc. — entails cost models that have pros and cons for any business."*
- *"An increasing amount of every technology category is becoming consumption-based, granular, and more variable. Use lessons learned in managing cloud in other categories."*
- *"The variable cost model of the cloud, the fixed cost model of the data center, or other models present opportunities to deliver more value."*
- *"Make technology decisions based not only on technical requirements, but also on cost model considerations."*
- *"Embrace just-in-time prediction, planning, and purchasing of capacity wherever valuable to reduce overall waste."*
- *"Agile iterative planning is preferred over static long-term planning in an increasing percentage of the technology estate."*
- *"Shift to more proactive system architecture and design with continuous adjustments over infrequent reactive cleanups."*

### À comprendre
- Le principe ne dit **pas** que le variable est toujours meilleur : le **fixed cost model** du data center offre aussi des opportunités. Il faut **connaître le modèle de coût** de chaque catégorie et en tirer parti.
- Les leçons du cloud s'appliquent ailleurs, car de plus en plus de catégories deviennent **à la consommation** (SaaS à l'usage, data platforms en crédits ou DBU, IA en tokens).
- **Just-in-time** : acheter la capacité quand on en a besoin, pas pour le pic de l'année.
- **Agile iterative planning** plutôt que budget statique annuel.
- **Ajustements continus** plutôt que grands nettoyages ponctuels et réactifs.
- Acheter des engagements reste compatible : c'est une décision fondée sur le modèle de coût.

### Exemple chiffré : capacité fixe vs just-in-time
Un service a besoin de 100 serveurs pendant 1 mois de pic et de 40 le reste de l'année ; coût identique de 1 unité par serveur-mois.
1. Capacité figée sur le pic : 100 × 12 = **1 200** serveurs-mois payés.
2. Just-in-time : 100 × 1 + 40 × 11 = 100 + 440 = **540** serveurs-mois.
3. Gaspillage évité : 1 200 − 540 = **660** serveurs-mois, soit 55 %.

Exemple illustratif : en pratique, le tarif à la demande est plus élevé que le tarif engagé, d'où l'intérêt de combiner base engagée et pic variable.

### Symptômes de violation
- Capacité achetée pour le Black Friday et figée 12 mois.
- Budget annuel jamais révisé alors que la demande triple.
- Grand « ménage » une fois par an au lieu d'ajustements continus.

## Historique des principes

| Avant 2025 (depuis 2019) | Framework 2025 (actuel) | Raison officielle |
|---|---|---|
| Teams need to collaborate | **inchangé** | — |
| Decisions are driven by business value of cloud | **Business value drives technology decisions** | Vision plus large que le cloud |
| Everyone takes ownership for their cloud usage | **Everyone takes ownership for their technology usage** | Vision plus large que le cloud |
| FinOps data should be accessible and timely | **FinOps data should be accessible, timely, and accurate** | *"data has always needed to be accurate"* |
| A centralized team drives FinOps | **FinOps should be enabled centrally** | Approche *bottoms-up* |
| Take advantage of the variable cost model of the cloud | **inchangé** | — |

- La 1re édition du livre *Cloud FinOps* (O'Reilly) employait *"Reports should be accessible and timely"* (source secondaire).
- Mnémo : **« Le cloud de 2025 a perdu son nuage »**, sauf dans le principe 6.

## Tableaux de comparaison / de décision

### Quel principe est en jeu ?

| Mot-clé dans l'énoncé | Principe |
|---|---|
| silos, coordination, travailler ensemble, *each technology category at its speed* | 1 · Collaborate |
| unit economics, cost vs quality vs speed, trade-off, scopes | 2 · Business value |
| first-class metric, SDLC, *pushed to the edge*, décentraliser, budgets they help control | 3 · Ownership |
| feedback loop, temps réel, benchmark interne, variance, FOCUS, normalisation | 4 · Data |
| économies d'échelle, remises, engagements, évangéliser, communication exécutive | 5 · Centrally |
| just-in-time, agile planning, modèle de coût fixe vs variable, continuous adjustments | 6 · Variable cost model |

### Central ou local ?

| Décision | Qui | Principe |
|---|---|---|
| Rightsizing, extinction, choix d'architecture | Équipes (Engineering) | 3 |
| Achat de réservations, savings plans, remises | Le FinOps central (l'équipe FinOps) mène, avec Procurement et Leadership | 5 |
| Bonnes pratiques, formation, reporting commun | Fonction centrale | 5 (et 4) |
| Budget de l'équipe | Co-construit (*budgets they help control*) | 3 |

## Pièges d'examen
- « Les principes sont classés par importance » : faux, *in no particular order*.
- « Enabled centrally = l'équipe centrale prend toutes les décisions » : faux ; seuls les taux et les bonnes pratiques sont centralisés, l'usage est décentralisé.
- « Le principe 6 impose de tout passer en à la demande » : faux ; il demande de décider **selon le modèle de coût**, y compris le modèle fixe du data center.
- Confondre principe 3 et principe 4 quand l'énoncé parle d'ingénieurs qui découvrent le coût tard : si le problème est le **moment du cycle de vie** et la **responsabilité**, c'est le 3 ; si c'est le **délai des données**, c'est le 4.
- Confondre principe 2 et principe 3 dans un scénario « plus petite VM partout » : l'arbitrage contre la valeur relève du **2**.
- Benchmarking interne pour punir les équipes : le texte dit *"celebrates wins"*.
- Réciter un ancien libellé (*A centralized team drives FinOps*) : l'examen actuel utilise les libellés 2025.
- Croire que FOCUS est un principe : c'est un **moyen** cité dans le principe 4.
- Oublier *accurate* dans le principe 4 : il fait partie du libellé depuis 2025.

## Questions flash
1. Citez les six principes dans l'ordre d'affichage.
<details><summary>Réponse</summary>

Teams need to collaborate · Business value drives technology decisions · Everyone takes ownership for their technology usage · FinOps data should be accessible, timely, and accurate · FinOps should be enabled centrally · Take advantage of the variable cost model of the cloud.
</details>

2. Les principes sont-ils hiérarchisés ?
<details><summary>Réponse</summary>

Non : *"in no particular order"* ; tous sont importants.
</details>

3. Quel principe parle de *first-class metric* ?
<details><summary>Réponse</summary>

Le principe 3, **Everyone takes ownership for their technology usage**.
</details>

4. Quelles optimisations le principe 5 centralise-t-il ?
<details><summary>Réponse</summary>

***Rate, commitment, and discount optimization***, pour les économies d'échelle.
</details>

5. Quel principe cite FOCUS ?
<details><summary>Réponse</summary>

Le principe 4, **FinOps data should be accessible, timely, and accurate**.
</details>

6. Quels principes n'ont pas changé en 2025 ?
<details><summary>Réponse</summary>

**Teams need to collaborate** et **Take advantage of the variable cost model of the cloud**.
</details>

7. Ancien libellé de *FinOps should be enabled centrally* ?
<details><summary>Réponse</summary>

***A centralized team drives FinOps***.
</details>

8. Quel principe cite les FinOps Scopes ?
<details><summary>Réponse</summary>

Le principe 2 : *"Differentiate with FinOps Scopes to target the business value of specific organizational goals."*
</details>

9. Pic de 100 serveurs 1 mois, 40 les 11 autres : capacité figée vs just-in-time ?
<details><summary>Réponse</summary>

1 200 vs 540 serveurs-mois : 660 évités (55 %). Principe 6.
</details>

10. Que doit faire le benchmarking interne selon le principe 4 ?
<details><summary>Réponse</summary>

Diffuser les bonnes pratiques et ***celebrate wins***.
</details>

## Sources
- https://www.finops.org/framework/principles/ — texte intégral des six principes et de leurs puces, *north star*, *in no particular order*
- https://www.finops.org/framework/ — libellés officiels affichés sur la page d'accueil
- https://www.finops.org/insights/2025-finops-framework/ — quatre principes reformulés en 2025, premier changement depuis 2019, raisons (*accurate*, *bottoms-up*)
- https://www.finops.org/insights/2026-finops-framework/ — Executive Strategy Alignment comme structure opérationnelle du principe 2
- https://www.finops.org/framework/capabilities/rate-optimization/ — achats de remises pilotés par le FinOps central, avec Procurement et Leadership
- https://www.finops.org/wg/what-is-a-finops-champions-program/ — piège *Communication Silos* rattaché à *Teams need to collaborate*
- Livre *Cloud FinOps*, 1re éd. (O'Reilly) — ancien libellé *Reports should be accessible and timely* (source secondaire)
- Contenu FinOps Foundation sous licence CC BY 4.0, cité et paraphrasé.
