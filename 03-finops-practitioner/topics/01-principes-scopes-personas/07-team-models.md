# Modèles d'équipe FinOps — FinOps Certified Practitioner
> Fiche détaillée du sujet « Team Models » de la mind map de [01 — Définition, principes, scopes et personas](../01-principes-scopes-personas.md). Domaine officiel : **Personas** et **Manage the FinOps Practice** (capability *FinOps Practice Operations*) (programme du [README](../../README.md) ; l'examen blanc l'estime dans « Personas et collaboration » et « Manage the FinOps Practice », environ 6 questions sur 50 chacun, car la FinOps Foundation ne publie pas de pondération officielle).

## L'essentiel en 5 lignes
- Principe : la structure de l'équipe suit la **taille, la maturité et la complexité** ; le tableau officiel est une *guidance*, pas une progression imposée.
- Trois structures : **Centralized** (toute taille, toute maturité), **Distributed** (grandes organisations complexes), **Hub and spoke** (maturité *medium to high*).
- « FinOps team » est **inclusif** : équipe centrale, comité **virtuel** (souvent Finance + Engineering), hub and spoke, CCoE ou Technology Business Office.
- **FinOps Champions** : personnes de rôles voisins **sélectionnées** dans un **programme formel** ; elles étendent la portée de l'équipe centrale (spokes informels).
- State of FinOps 2026 : **60 %** centralized, **21 %** hub and spoke ; **78 %** rattachées au CTO/CIO, **8 %** au CFO.

## Qu'est-ce qu'une « FinOps team » ?

### Définition officielle (FinOps Practice Operations)
- *"The FinOps team is the group of people who enable FinOps in an organization."*
- Formes citées : *"a single central team"*, *"a fully virtual team (like a FinOps committee made of members from different core persona groups, often Finance and Engineering)"*, *"a hub and spoke model (with a central FinOps team with members distributed across the organization, often embedded into Engineering teams)"*, ou d'autres.
- Noms possibles : FinOps team, **Technology Business Office**, pratique logée dans une équipe **Platform Engineering** ou un **Cloud Center of Excellence**.
- Les équipes sont menées par des **FinOps leaders**, parfois appelés ***FinOps Drivers***.
- Construire l'équipe est **incrémental** ; sa taille dépend de deux facteurs : **complexité de l'organisation** et **complexité du paysage technologique**.
- Le FinOps reste une responsabilité partagée : l'équipe est le groupe dont c'est le **métier principal**, pas le seul à pratiquer.

### Les rôles d'une équipe (paper *Building FinOps Teams*)

| Rôle | Mission officielle (paraphrase) | Rapporte à |
|---|---|---|
| **FinOps Lead** | Dirige la pratique, sa direction et sa culture ; mène la collaboration | Variable, souvent un directeur ou VP ingénierie/cloud |
| **FinOps Analyst** | Exécute au quotidien : forecasting, anomalies, optimisation des taux et de l'usage | FinOps Lead ou analyste senior |
| **FinOps Engineer/Architect** | Fondation technique : automatisation (budgets, alertes, forecast, optimisation, facturation) | FinOps Lead ou analyste senior |
| **FinOps Data Analyst** | Collecte et traite les données, rapports et dashboards ; pilote souvent les achats d'engagements | FinOps Lead |
| **FinOps Financial Analyst** | Budget, forecast, réel ; aligne la dépense sur les priorités | FinOps Lead |
| **FinOps Educator** | Formation et enablement dans toute l'organisation | FinOps Lead ou analyste senior |

- Rôles moins fréquents : **FinOps Technical Writer**, **FinOps Program Manager**.
- Selon la taille : petite pratique = **un** analyste qui couvre tout ; pratique moyenne = lead + analystes + engineer + data analyst ; grand environnement = lead dédié + tous les rôles.

### Own, Contribute, Observe
- **Own** : pilote et réalise le travail **dans l'équipe FinOps** (Finance peut posséder le budget au global, le Financial Analyst le possède dans l'équipe).
- **Contribute** : participe sans piloter. **Observe** : reste informé.
- Le **FinOps Lead** possède 5 capabilities sur 22, toutes dans *Manage the FinOps Practice* : **Executive Strategy Alignment, FinOps Practice Operations, FinOps Assessment, Automation, Tools & Services, Intersecting Disciplines** ; il contribue aux 17 autres.

## Modèle centralisé (centralized enablement)

### Définition et usage
- *"The whole team sits in one functional area."*
- Convient à l'**adoption initiale** et aux organisations qui ont besoin de **gouvernance**, de processus et de reporting standards.
- Limite : une équipe centrale peut *"take longer to build relationships with the stakeholders they need to influence"*.
- Tableau officiel : taille **Any**, maturité **Any**, complexité **Any** ; *best for* : organisations qui construisent une pratique ou ont besoin d'une gouvernance forte.
- C'est le modèle le plus répandu (**60 %** des répondants du State of FinOps 2026 décrivent une *centralized enablement team*).

### « Enablement » et le principe 5
- Le principe *FinOps should be enabled centrally* : la fonction centrale *"encourages, evangelizes, and enables best practices in a shared accountability model"* et centralise **rate, commitment, and discount optimization**.
- Exemple de grande entreprise (paper) : l'équipe centrale gère **l'outillage, les engagements et les données de coût et d'usage**, et aligne budgets et métriques ; les business units optimisent leurs applications et gèrent leur risque.

## Modèle distribué (distributed)

### Définition et usage
- *"Practitioners are embedded in and report to other teams, such as finance, product, and engineering."*
- Convient aux organisations dont les équipes **se tiennent déjà responsables** de leur dépense et n'ont pas besoin de processus standards.
- Atouts : expertise locale, **décisions rapides**.
- Limites : **visibilité consolidée plus difficile** ; il faut formation et communication pour garder des pratiques cohérentes et **éviter les outils dupliqués**.
- Tableau officiel : taille **Large**, maturité **Any**, complexité **Complex** ; *best for* : équipes qui ont besoin de décisions rapides et de processus FinOps flexibles.

## Modèle hub and spoke

### Définition et usage
- *"A central team works alongside practitioners embedded in other teams, who often have a dotted line back to the hub."*
- Convient aux organisations qui **passent à l'échelle** et veulent **standards + vitesse locale**.
- Limite : il faut des **frontières claires** entre hub et spokes.
- Tableau officiel : taille **Medium to large**, maturité **Medium to high**, complexité **Complex or growing** ; *best for* : équilibrer contrôle central et vitesse locale.
- **21 %** des répondants du State of FinOps 2026, *"more common in large enterprises"*.
- Framework 2025 : dans un hub and spoke, **chaque spoke peut gérer des scopes différents** selon la stratégie de son business unit ([03 — Scopes](03-scopes.md)).
- Variante : *"Some centralized teams get a similar effect by using FinOps Champions as informal spokes."*

### Exemples réels publiés par la Foundation

| Organisation | Modèle | Composition |
|---|---|---|
| Compagnie aérienne (maturité Walk, AWS) | Hub and spoke | 1 lead, 2 analystes, 1 engineer, 1 architect, **42 champions** en ligne pointillée (1 ou 2 par domaine de développement) |
| Fabricant de dispositifs médicaux | Non précisé (équipe + champions) | 1 manager, 1 analyste, 1 engineer, 1 data analyst, **60+ champions** (1 par équipe de dev) |
| Nubank | Non précisé | 1 lead, 2 vendor management, 1 financial analyst, 4 analystes par ligne métier, 2 engineers/architects, 1 data analyst |
| HSBC | Croissance | De **3** practitioners à temps plein en 2019 à **44** en 2025 |

## Dimensionner, compléter et placer l'équipe

### Dimensionnement
- Taille selon le **scope, la complexité et la maturité**, pas seulement un ratio de dépense.
- State of FinOps 2026 : les organisations gérant **100 M$ ou plus** ont en moyenne **8 à 10 practitioners** et **3 à 10 prestataires**.
- Avec plusieurs analystes, on répartit par **business**, **géographie**, **fournisseur** ou **technology category**.
- Un **FinOps Assessment** fixe la maturité actuelle et cible, et guide la taille de l'équipe ([Assessment](../02-phases-maturite/07-assessment.md)).

### Compléter l'équipe
- Prestataires, consultants, **champions**, personnel prêté ou à temps partiel, outils (automatisation et **IA**).
- L'IA convient aux capabilities fondées sur l'historique et la surveillance continue (**Forecasting**, **Anomaly Management**) ; elle *"does not remove the need for FinOps roles"*.
- Aide extérieure utile : au démarrage, pour des compétences rares, ou sous contrainte d'effectifs.

### Rattachement
- *"FinOps teams tend to report to the executive responsible for technology investment."*
- State of FinOps 2026 : **78 %** des pratiques rattachées à l'organisation du **CTO ou CIO** (+18 % depuis 2023), **8 %** au **CFO**.
- Transformation numérique → plutôt **CTO/CIO** ; organisation axée contrôle financier → le **CFO** peut piloter le FinOps.
- Trop **bas** dans la hiérarchie : perte d'influence. Trop **proche d'un seul exécutif** : difficulté à travailler en transverse.
- Trop proche de la finance = perçu comme du **contrôle des coûts** ; trop proche de la technologie = **rigueur financière** affaiblie.
- Quel que soit le rattachement : *"a strong relationship with all of the Persona leaders in the organization is paramount"*.

### Sponsor exécutif
- *"An executive sponsor gives FinOps credibility and momentum, especially early."* À l'inverse, *"a disengaged sponsor produces poor results"*.
- Assez senior pour influencer **finance et technologie** ; engagé.
- Leadership (FinOps Practice Operations) : fournit **financement et ressources**, revoit **régulièrement l'efficacité** de l'équipe (effectifs, périmètre, taille, structure).

### Exemple chiffré : choisir un modèle selon le contexte
Une organisation de 30 équipes produit, dépense 40 M$/an, maturité Crawl, pas de processus standard.
1. Besoin prioritaire : **gouvernance** et standards → **Centralized** (taille, maturité, complexité : *Any*).
2. Portée : 3 practitioners pour 30 équipes = 1 pour 10 équipes → insuffisant pour la culture.
3. Ajout d'un programme **Champions** : 1 champion pour 2 équipes = 15 champions en ligne pointillée.
4. Plus tard, **si** la maturité atteint *medium to high* et que la complexité grandit, un **Hub and spoke** devient possible (practitioners intégrés dans les gros domaines). Rester centralisé avec des champions reste tout aussi valable.

(Exemple illustratif ; le ratio de champions est un choix de l'organisation, non une règle du Framework. Le Framework ne fixe aucune progression d'un modèle à l'autre.)

## Les FinOps Champions

### Définition formelle (référence pour toute la certification)
- **Un FinOps Champion est une personne de l'organisation qui occupe un rôle voisin du FinOps (Finance, Engineering, ITAM ou autre équipe) et qui a été sélectionnée pour participer à un programme formel de champions FinOps.**
- Texte officiel : *"FinOps champions are individuals within your organization who have FinOps-adjacent roles (people working within the Finance, Engineering, ITAM, or other teams) and have been selected to participate in a formal FinOps champion program."*
- Trois critères à retenir : **rôle voisin** (ce n'est pas un practitioner à temps plein), **sélection** (pas un simple volontariat), **programme formel** (objectifs, périmètre, ressources).
- Le rôle *"should be a logical extension or addition to their current duties"* et ne doit pas être vu comme une distraction de leur poste principal.
- Dans les exemples publiés par la Foundation, les champions sont en **ligne pointillée** (*dotted-line report*) vers l'équipe FinOps, un ou deux par équipe ou domaine de développement.
- Ils **amplifient l'influence d'une équipe FinOps centrale**, surtout dans les organisations grandes ou complexes.
- Le **FinOps lead et l'équipe centrale** sont eux-mêmes des champions et **coachent** les champions.
- *"Having a champion program is beneficial no matter the FinOps maturity of an organization."*
- Au niveau **Run** de FinOps Practice Operations, l'équipe emploie *"FinOps champions and others to extend the reach of the FinOps team"*.

### Bénéfices officiels

| Bénéfice | Idée |
|---|---|
| Cultural Shift Driver | Porter le changement culturel au-delà d'une petite équipe |
| Enhanced Collaboration | Liaison **bidirectionnelle** entre équipes distribuées et hub central |
| Improved Cost Optimization | Responsabilité d'optimisation répartie |
| Financial Transparency | Visibilité locale, self-service |
| Localized Expertise | Connaissance fine du domaine |
| Increased Accountability | Sentiment de propriété des coûts |
| Informed Decision-Making | Participation au budget et aux achats d'engagements |

### Le bon champion
- Mélange de **compétences techniques, sens financier et qualités relationnelles**.
- Qualités citées : Willingness to Collaborate, Communication, Analytical Skills, Proactive, Problem-Solving, Relevant Knowledge & Certifications.
- Le rôle doit être une **extension logique** de son poste, pas une distraction.

### Activités typiques
- Évangéliser et accompagner le changement en **traitant la résistance**.
- Animer ateliers et formations ; partager recommandations et retours d'expérience.
- ***"Advocate for engineers to negotiate recommendations against technical restraints (e.g. vendor requirements, SLAs, DR, etc.)"***.
- Revoir les objectifs avec l'équipe FinOps et les décliner ; rendre compte ; créer une **communauté de pratique** ; évaluer des outils.

### Réussir le programme
- **Organizational Alignment** : supervisé par l'équipe centrale ; périmètre clair pour chaque champion.
- **Executive Buy-In** : ressources et légitimité.
- **Measurable Goals** (exemples officiels) : KPIs de coût sur 10 services en 6 mois ; +20 % de pratiques FinOps en 6 mois ; 5 nouveaux FinOps Practitioners et 30 personnes formées dans l'année ; passer de **Crawl à Walk en 6 mois** sur une capability.
- Ressources : temps, formation, outils, événements ; incitations alignées sur les motivations (sponsoriser une certification…).
- **Pièges** : stagnation du programme, manque de clarté, **silos de communication** (contraire à *Teams need to collaborate*), feedback ignoré.

## Culture et maturité de l'équipe

### Culture FinOps
- *Accountability* partagée, pas de chasse aux coupables.
- Données ouvertes à tous (principe 4) ; benchmarking interne qui **célèbre les réussites**.
- Éducation continue (capability *FinOps Education & Enablement*).
- Le coût est une métrique d'ingénierie comme la performance (principe 3).

### Adoption (FinOps Practice Operations)
- Étapes : **Stage 1 Plan for FinOps** → **Stage 2 Socialize FinOps** → **Stage 3 Prepare the organization** → *Drive cultural adoption*.
- Processus répété (version abrégée) lors d'une réorganisation, d'une acquisition, d'un nouveau leader ou d'une nouvelle catégorie technologique.

### Maturité de la capability FinOps Practice Operations

| Niveau | Signes officiels |
|---|---|
| **Crawl** | **Lead(s) identifié(s)** ; plan d'effectifs, ressources et budget initiaux ; **appui virtuel** plutôt que recrutements à temps plein ; premier périmètre de travail |
| **Walk** | Équipe bien établie, rôle compris par la majorité des personas ; stratégie FinOps et KPIs convenus ; la majorité de l'organisation a adopté le FinOps ; **modèle de décision plus formel** |
| **Run** | Équipe plus grande, comprise de toutes les personas ; **champions** pour étendre la portée ; **financement régulier** ; **toute l'organisation** a adopté le FinOps comme modèle opérationnel ; modèle de décision complet et documenté |

Ces niveaux décrivent la **capability** (l'état de la pratique), pas un modèle d'équipe : un appui virtuel au Crawl ne fait pas du « modèle virtuel » un niveau de maturité.

Détails : [Team](../06-manage-finops-practice/02-team.md) et [Lead](../06-manage-finops-practice/01-lead.md).

## Tableaux de comparaison / de décision

### Les trois structures

| Critère | Centralized | Distributed | Hub and Spoke |
|---|---|---|---|
| Où sont les practitioners ? | Une seule fonction | Dans les équipes hôtes, à qui ils rapportent | Hub central + spokes intégrés (ligne pointillée) |
| Taille d'organisation | Any | Large | Medium to large |
| Maturité | Any | Any | Medium to high |
| Complexité | Any | Complex | Complex or growing |
| *Best for* | Construire une pratique, gouvernance forte | Décisions rapides, processus flexibles | Équilibrer contrôle central et vitesse locale |
| Atout | Gouvernance, standards | Vitesse, expertise locale | Standards + vitesse |
| Limite | Relations plus lentes à construire | Visibilité consolidée, outils dupliqués | Frontières hub/spokes à clarifier |
| Part (State of FinOps 2026) | 60 % | — | 21 % |

- La page officielle présente ce tableau comme *"guidance rather than a prescriptive model"*. Elle ne relie aucun modèle à un niveau Crawl, Walk ou Run : il n'existe **aucune progression officielle** « virtuel = Crawl, central = Walk, hub = Run ».

### Quel modèle pour quelle situation ?

| Situation | Modèle |
|---|---|
| Démarrage, aucune gouvernance | Centralized (+ champions) |
| Grande organisation, équipes déjà responsables, besoin de vitesse | Distributed |
| Organisation qui grandit, veut standards et vitesse, maturité moyenne à élevée | Hub and spoke |
| Petite équipe centrale, 40 équipes de dev réticentes | Programme **FinOps Champions** |
| Pas de budget pour une équipe dédiée | Équipe **virtuelle** (comité Finance + Engineering) |

## Pièges d'examen
- « Le FinOps doit être rattaché au CFO » : faux ; à l'exécutif responsable de l'**investissement technologique**, le plus souvent CTO/CIO (78 %).
- « Distributed = hub and spoke » : faux ; en distribué, **pas de hub** ; les practitioners rapportent aux équipes hôtes.
- « Un comité virtuel n'est pas une FinOps team » : faux, le terme est **inclusif**.
- « Les champions sont des volontaires informels » : faux ; ils sont **sélectionnés** dans un **programme formel**.
- « Équipe virtuelle = Crawl, centralisée = Walk, hub and spoke = Run » : faux ; aucune progression officielle. Centralized convient à **toute** maturité, Hub and spoke à une maturité **medium to high**.
- Confondre la maturité de la capability *FinOps Practice Operations* (l'appui virtuel au Crawl) avec un modèle d'équipe : ce sont deux grilles différentes.
- « Le programme Champions n'a de sens qu'à maturité Run » : faux ; utile *"no matter the FinOps maturity"*.
- « La taille de l'équipe se fixe par un ratio de dépense » : réducteur ; scope, complexité et maturité comptent autant.
- « Un sponsor suffit sur le papier » : un sponsor **désengagé** donne de mauvais résultats.
- Pour une petite équipe face à beaucoup d'équipes réticentes, la bonne réponse n'est ni l'approbation centrale de chaque déploiement, ni un chargeback punitif, mais les **champions**.

## Questions flash
1. Trois structures d'équipe courantes ?
<details><summary>Réponse</summary>

**Centralized**, **Distributed**, **Hub and Spoke**.
</details>

2. Part des centralized enablement teams et des hub and spoke (State of FinOps 2026) ?
<details><summary>Réponse</summary>

**60 %** et **21 %**.
</details>

3. À qui rapportent 78 % des pratiques FinOps ?
<details><summary>Réponse</summary>

À l'organisation du **CTO ou CIO** (8 % au CFO).
</details>

4. Qu'est-ce qu'une équipe FinOps « fully virtual » ?
<details><summary>Réponse</summary>

Un comité de membres de plusieurs core personas, souvent **Finance et Engineering**.
</details>

5. Lien des spokes avec le hub ?
<details><summary>Réponse</summary>

Une **ligne pointillée** (*dotted line*) vers le hub.
</details>

6. Qui peut devenir FinOps Champion ?
<details><summary>Réponse</summary>

Des personnes de rôles voisins (Finance, Engineering, ITAM…) **sélectionnées** dans un programme formel.
</details>

7. Quelle activité de champion protège les ingénieurs ?
<details><summary>Réponse</summary>

Défendre les ingénieurs pour négocier une recommandation face aux contraintes techniques (SLA, DR, exigences fournisseurs).
</details>

8. Quelles capabilities le FinOps Lead possède-t-il (Own) ?
<details><summary>Réponse</summary>

Executive Strategy Alignment, FinOps Practice Operations, FinOps Assessment, Automation, Tools & Services, Intersecting Disciplines.
</details>

9. Signe du niveau Crawl de FinOps Practice Operations ?
<details><summary>Réponse</summary>

Lead(s) identifié(s) et **appui virtuel** plutôt qu'une équipe à temps plein.
</details>

10. Effectif moyen pour 100 M$ ou plus de dépense gérée ?
<details><summary>Réponse</summary>

**8 à 10 practitioners** et **3 à 10 prestataires** (State of FinOps 2026).
</details>

## Sources
- https://www.finops.org/framework/capabilities/finops-practice-operations/ — définition de la FinOps team, formes et noms, FinOps Drivers, rattachement, étapes d'adoption, maturité Crawl/Walk/Run, rôle de Leadership
- https://www.finops.org/wg/building-finops-teams-roles-structures-career-paths/ — rôles, structures et tableau d'usage (*guidance rather than a prescriptive model*, aucun lien avec Crawl/Walk/Run), champions en ligne pointillée, statistiques State of FinOps 2026 (60 %, 21 %, 78 %, 8 %, 8-10 practitioners), Own/Contribute/Observe, exemples réels, sponsor exécutif (mis à jour le 4 déc. 2026)
- https://www.finops.org/wg/what-is-a-finops-champions-program/ — définition formelle (page mise à jour le 10 oct. 2025), extension logique du poste, bénéfices, qualités, activités, objectifs mesurables, pièges
- https://www.finops.org/framework/principles/ — principe 5, *enabled centrally*
- https://www.finops.org/framework/persona/leadership/ — équipes FinOps rattachées au CIO ou CTO dans la plupart des organisations
- https://www.finops.org/insights/2025-finops-framework/ — spokes gérant des scopes différents
- Contenu FinOps Foundation sous licence CC BY 4.0, cité et paraphrasé.
