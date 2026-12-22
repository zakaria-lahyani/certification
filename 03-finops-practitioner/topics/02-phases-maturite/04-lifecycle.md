# Le cycle itératif (FinOps Lifecycle) — FinOps Certified Practitioner
> Fiche détaillée du sujet « Lifecycle » de la mind map de [02 — Phases et modèle de maturité](../02-phases-maturite.md). Domaine officiel : **FinOps Phases** (Inform, Optimize, Operate) ; pondération non publiée par la FinOps Foundation (voir le [programme](../../README.md)).

## L'essentiel en 5 lignes
- **Principe** : les 3 phases forment une **boucle** qu'on parcourt **vite et souvent**, sur quelques capabilities à la fois, sans ordre imposé ni fin.
- Des **actions rapides à cadence régulière** évitent la **paralysie par l'analyse** (*analysis paralysis*) : trop d'analyse, aucune action.
- On **commence petit**, puis on fait grandir la **taille et le périmètre** des actions ; chaque cycle devient plus court.
- Des équipes peuvent travailler **sur des phases différentes, ou à une cadence différente** : c'est le fonctionnement normal.
- **FinOps Lifecycle** est l'ancien nom des **FinOps Phases** ; l'URL /framework/lifecycle/ affiche aujourd'hui la page *FinOps Phases*.

## Une boucle rapide, pas une séquence
### Ce que dit la page Phases
- On pratique le FinOps en **itérant** sur les capabilities à travers les 3 phases.
- But de l'itération : **affiner** les stratégies et les workflows, **mesurer les résultats**, faire des **améliorations incrémentales**.
- Avec la répétition, on crée des **routines** qui **raccourcissent chaque cycle** ; les praticiens parcourent les phases **rapidement** (*cycle through quickly*).
- Pas d'ordre imposé, pas de « fin » : Microsoft Learn précise que les phases *« don't need to follow a strict sequence »*.

### La boucle en pratique

| Étape | Ce qui se passe | Sortie vers |
|---|---|---|
| Inform | Données, allocation, KPIs, prévisions ; validation de l'impact du cycle précédent | Optimize |
| Optimize | Options identifiées, priorisées ; backlog | Operate |
| Operate | Mise en œuvre ; maturation des capabilities ; évolution de l'organisation | Inform (mesurer) et Optimize (nouvelles options) |

- Operate **reboucle** sur Inform **et** Optimize : la flèche n'est pas seulement circulaire, elle peut revenir en arrière dès qu'une donnée change.
- La boucle tourne **sur une capability** (ou un groupe de capabilities) pour un **périmètre donné** (scope, équipe, catégorie technologique).

### Exemple : trois cycles sur la capability Usage Optimization

| Cycle | Inform | Optimize | Operate |
|---|---|---|---|
| 1 (mois 1) | Rapport d'utilisation des VM d'une seule BU | 10 VM à réduire, classées par gain | Rightsizing manuel des 5 premières |
| 2 (mois 2) | Gain réel mesuré : 2 300 €/mois ; extension à 3 BU | 45 VM candidates ; arrêt nocturne des dev | Rightsizing + script d'arrêt nocturne |
| 3 (mois 3) | Gain cumulé ; KPI « % de VM sous 20 % de CPU » publié | Proposition d'automatiser les recommandations | Workflow automatisé avec validation par le propriétaire |

Chaque cycle est **plus court** et **plus large** : c'est exactement l'objectif décrit par la page Phases.

## Commencer petit, puis grandir
### Le principe
- La page Phases : **commencer petit** et **faire grandir la taille et le périmètre des actions** de l'équipe à mesure que la pratique mûrit.
- Le modèle Crawl/Walk/Run dit la même chose : *« start small, and grow in scale, scope, and complexity as business value warrants »* (voir [05 — Maturity Model](05-maturity-model.md)).

### Trois axes de croissance

| Axe | Commencer par… | Puis… |
|---|---|---|
| Périmètre (scope) | Une BU, un produit, un compte | Plusieurs BU, toute l'organisation |
| Catégorie technologique | Le cloud public | SaaS, IA, data platform, licences, data center |
| Capabilities | Allocation + Reporting | Forecasting, Unit Economics, Rate Optimization… |
| Automatisation | Manuel, ad hoc | Processus réguliers, puis automatisation |

### Où commencer ?
- La page Framework : *« The Framework is flexible and non-prescriptive »* ; on peut *« start where the greatest need is »*.
- Exemple : une organisation qui subit des pics de dépense IA non expliqués commence par **Anomaly Management** et **Allocation** sur la catégorie AI, sans attendre d'avoir couvert tout le cloud public.
- Autre exemple : une organisation qui doit renouveler un gros contrat SaaS dans 2 mois peut ouvrir son premier cycle par une option de **rate** (Optimize) sur ce contrat, en s'appuyant sur les données de consommation disponibles.
- Dans tous les cas, le point d'entrée se choisit selon le **besoin** et la **valeur**, pas selon un ordre théorique.
- La page Phases ne dit pas mot pour mot « entrez par n'importe quelle phase », mais le caractère non prescriptif du framework et l'absence d'ordre strict (Microsoft Learn) vont dans ce sens.

## Éviter la paralysie par l'analyse : agir vite
### Le principe
- La page Phases : *« Quick action on a regular cadence can help teams avoid analysis paralysis »*.
- L'*analysis paralysis* = rester en Inform à perfectionner les données sans jamais agir.

### Exemples de paralysie et d'alternative

| Paralysie | Alternative FinOps |
|---|---|
| « On attend 100 % de tags avant tout rapport » | Publier un showback à 70 % alloué et améliorer à chaque cycle |
| « On attend l'outil parfait » | Commencer avec les outils natifs et un tableur |
| « On analyse toutes les options avant d'en appliquer une » | Appliquer les quick wins (*low hanging fruit*) et mettre le reste au backlog |
| « On couvre tout le framework d'un coup » | Choisir 2-3 capabilities à forte valeur |

### Exemple chiffré : le coût de l'attente
- Option identifiée : arrêt nocturne des dev, gain potentiel 14 000 €/mois.
- Scénario A : on attend une analyse complète de 4 mois avant d'agir → 4 × 14 000 = **56 000 €** de gain non réalisé.
- Scénario B : on applique d'abord à 30 % des environnements le mois 1 (4 200 €/mois), puis à 100 % le mois 2 → gain non réalisé sur la même période ≈ (14 000 − 4 200) + 0 = **9 800 €**.
- Conclusion : une action partielle rapide vaut mieux qu'une action complète tardive, c'est le sens de « vite et souvent ».

## Des équipes dans des phases différentes
### Le principe
- La page Phases : les membres d'une équipe FinOps peuvent travailler **sur des phases différentes, ou à une cadence différente**.
- Microsoft Learn : différentes équipes peuvent être à des **étapes différentes** selon leurs facteurs et objectifs.

### Exemple d'organisation à un instant donné

| Équipe / périmètre | Catégorie | Phase en cours |
|---|---|---|
| Plateforme data | Data Platform | **Operate** (déploiement de cluster policies) |
| Équipe IA | AI | **Inform** (premières données de coût des modèles) |
| Achats | SaaS | **Optimize** (préparation d'un renouvellement de contrat) |
| BU e-commerce | Public Cloud | **Inform** (validation de l'impact d'un rightsizing) |

Aucune incohérence : c'est le fonctionnement normal.

### Phases ↔ domaines et capabilities
- Page Framework : *« Domains are the outcomes of a FinOps practice & Capabilities describe how to achieve them »*.
- Les phases ne sont **pas** des domaines : **chaque capability peut passer par les 3 phases**.
- Le framework **ne publie pas** de correspondance officielle phases ↔ domaines. Lecture pédagogique utile pour les scénarios :

| Domaine | Affinité de phase | Pourquoi |
|---|---|---|
| Understand Usage & Cost | surtout **Inform** | Data Ingestion, Allocation, Reporting & Analytics sont cités en Inform |
| Quantify Business Value | **Inform** (puis Operate) | Forecasting et Unit Economics sont cités en Inform |
| Optimize Usage & Cost | **Optimize** (identifier), **Operate** (exécuter) | usage et rate optimization |
| Manage the FinOps Practice | surtout **Operate** | culture, gouvernance, faire mûrir la pratique |

## Le cycle et la maturité : comment l'un nourrit l'autre
- Le **cycle** (Inform → Optimize → Operate) est le **moteur** ; la **maturité** (Crawl → Walk → Run) est le **résultat** de cycles répétés sur une capability.
- Faire mûrir une capability est **une action d'Operate** ; mesurer qu'elle a mûri passe par **Inform** et par un **FinOps Assessment** (voir [07 — Assessment](07-assessment.md)).
- Plus une capability mûrit, plus son cycle est **court et automatisé** : en Run, *« automation is the preferred approach »*.

| Capability Allocation | Cycle typique | Durée du cycle (exemple) |
|---|---|---|
| Crawl | Rapport manuel, relance des propriétaires inconnus chaque mois | Mensuelle, plusieurs jours de travail |
| Walk | Rapport de conformité régulier, champs requis dans les templates | Mensuelle, quelques heures |
| Run | Métadonnées imposées au provisioning, correction automatique | Quasi temps réel, presque sans effort manuel |

## Scénario : démarrer une pratique en 90 jours (approfondissement)
Exemple de démarrage « petit et rapide » (illustratif, non prescrit par le framework) :

| Période | Inform | Optimize | Operate |
|---|---|---|---|
| Jours 1-30 | Ingestion de la facture d'un fournisseur cloud ; allocation par compte pour 2 BU | Liste des 10 plus gros gaspillages évidents | Arrêt des ressources orphelines validées |
| Jours 31-60 | Premier showback mensuel ; mesure des gains du mois 1 | Options de rightsizing ; analyse de couverture | Rightsizing des quick wins ; nomination de 2 Champions |
| Jours 61-90 | Extension à 5 BU ; premier KPI « % alloué » | Proposition d'achat d'engagements ; backlog | Achat validé ; premier FinOps Assessment de référence |

Trois cycles complets en 90 jours, avec un périmètre qui s'élargit : **vite, souvent, petit puis grand**.

## Lifecycle → Phases : le vocabulaire

| Ancien terme | Terme actuel | Statut |
|---|---|---|
| *FinOps Lifecycle* | *FinOps Phases* | confirmé : le livre *Cloud FinOps* (2e éd., 2023) a un chapitre « The FinOps Lifecycle » ; l'URL /framework/lifecycle/ affiche aujourd'hui la page *FinOps Phases* |
| « cloud cost, usage and efficiency data » | « **technology** cost, usage and efficiency data » | confirmé |

Microsoft Learn illustre encore les phases par un schéma intitulé *FinOps lifecycle* : les deux termes coexistent dans les supports.

## Exercice de classement (12 activités)

| # | Activité | Phase | Indice |
|---|---|---|---|
| 1 | Rapport mensuel des coûts Databricks par workspace et par équipe | Inform | reporting |
| 2 | Constater que 30 % des clusters tournent la nuit sans job et recommander l'auto-termination | Optimize | identifier et recommander |
| 3 | Déployer la cluster policy d'auto-termination | Operate | mise en œuvre |
| 4 | Calculer le coût par pipeline exécuté | Inform | unit metrics |
| 5 | Comparer le coût par To traité entre deux BU | Inform | benchmarking interne |
| 6 | Lister 3 options de réduction du stockage et les classer par gain et effort | Optimize | liste priorisée |
| 7 | Signer l'achat de commit units validé par Finance | Operate | exécuter une décision de rate |
| 8 | Lancer des « FinOps office hours » pour les data engineers | Operate | enablement |
| 9 | Vérifier un mois après que l'auto-termination a réduit la dépense | Inform | valider l'impact |
| 10 | Mettre au backlog la migration serverless | Optimize | backlog |
| 11 | Intégrer les alertes d'anomalie dans ServiceNow | Operate | faire mûrir une capability |
| 12 | Construire la prévision budgétaire de l'exercice suivant | Inform | forecasting |

## Tableaux de comparaison / de décision
### Vrai ou faux sur le cycle

| Affirmation | Verdict |
|---|---|
| Les phases se font une fois, dans l'ordre | **Faux** : boucle itérative |
| Il faut finir Inform avant d'optimiser | **Faux** : commencer petit |
| Plusieurs équipes peuvent être dans des phases différentes | **Vrai** |
| Operate est la phase finale | **Faux** : rebouclage continu |
| On parcourt le cycle une fois par exercice fiscal | **Faux** : vite et souvent |
| Chaque cycle doit devenir plus court | **Vrai** : routines qui raccourcissent le cycle |
| Le framework impose un point d'entrée | **Faux** : flexible et non prescriptif |

### Cadence indicative
Le framework **n'impose aucune durée** de cycle. Les cadences suivantes sont des pratiques courantes, pas des règles officielles :

| Activité | Cadence fréquente |
|---|---|
| Revue d'anomalies | quotidienne à hebdomadaire |
| Showback, revue des KPIs | mensuelle |
| Revue des engagements | mensuelle à trimestrielle |
| FinOps Assessment | annuelle (Crawl) à trimestrielle (Run), selon la page FinOps Assessment |

## Pièges d'examen
- « Les phases sont séquentielles et uniques » → faux : itératives, en boucle.
- « Toute l'organisation doit être dans la même phase » → faux : équipes à des phases et cadences différentes.
- « Il faut des données parfaites avant d'agir » → faux : c'est l'**analysis paralysis** que le framework veut éviter.
- « Le cycle dure un an » → faux : on le parcourt **vite et souvent** ; aucune durée n'est imposée.
- « Operate clôt la démarche » → faux : on reboucle.
- « Les phases sont des domaines » → faux : domaines = résultats ; capabilities = comment ; phases = cycle de travail sur les capabilities.
- « Lifecycle et Phases sont deux concepts différents » → faux : Lifecycle est l'ancien nom des Phases.
- « On commence forcément par Inform sur tout le cloud » → faux : on commence petit, là où le besoin est le plus fort.
- « Un cycle doit couvrir toutes les capabilities » → faux : on itère sur **quelques capabilities** à la fois.
- « Une équipe qui revient en Inform régresse » → faux : revenir en Inform (valider l'impact, données à jour) fait partie de la boucle.
- « Analysis paralysis = trop d'actions » → faux : c'est **trop d'analyse sans action**.

## Questions flash
1. Pourquoi parcourir les phases vite et souvent ?
<details><summary>Réponse</summary>

Pour éviter la **paralysie par l'analyse** et créer des routines qui **raccourcissent chaque cycle**.
</details>

2. Une équipe peut-elle être en Operate pendant qu'une autre est en Inform ?
<details><summary>Réponse</summary>

**Oui** : les membres d'une équipe FinOps peuvent travailler sur des phases différentes, ou à une cadence différente.
</details>

3. Ancien nom des FinOps Phases ?
<details><summary>Réponse</summary>

**FinOps Lifecycle** (l'URL /framework/lifecycle/ existe encore et affiche la page *FinOps Phases*).
</details>

4. Que dit Microsoft Learn de l'ordre des phases ?
<details><summary>Réponse</summary>

Elles *« don't need to follow a strict sequence »*.
</details>

5. Que dit la page Framework sur le point de départ ?
<details><summary>Réponse</summary>

Le framework est *« flexible and non-prescriptive »* ; on peut *« start where the greatest need is »*.
</details>

6. Domaines vs capabilities ?
<details><summary>Réponse</summary>

Les domaines sont les **résultats** d'une pratique FinOps ; les capabilities décrivent **comment** les atteindre.
</details>

7. Les phases sont-elles rattachées officiellement à des domaines ?
<details><summary>Réponse</summary>

**Non** : chaque capability peut passer par les 3 phases ; aucune correspondance officielle n'est publiée.
</details>

8. Comment grandit une pratique FinOps selon la page Phases ?
<details><summary>Réponse</summary>

On commence petit et on fait grandir la **taille et le périmètre** des actions à mesure que la pratique mûrit.
</details>

9. « Vérifier un mois après que l'auto-termination a réduit la dépense » : quelle phase ?
<details><summary>Réponse</summary>

**Inform** (valider l'impact, retour dans la boucle).
</details>

10. Quel est le lien entre le cycle des phases et le modèle de maturité ?
<details><summary>Réponse</summary>

La maturité d'une capability **s'améliore par la répétition** du cycle ; faire mûrir une capability est une action d'Operate, et les cycles deviennent plus courts et plus automatisés.
</details>

## Points non confirmés
- Un ancien sous-titre d'Operate, *Continuous Improvement & Operations*, circulerait dans d'anciens supports de cours ; aucune source en ligne ne le confirme. Le sous-titre actuel confirmé est *Continuous Improvement & Usage*.

## Sources
- https://www.finops.org/framework/phases/ — itération, cycle rapide, analysis paralysis, start small, équipes dans des phases différentes
- https://www.finops.org/framework/lifecycle/ — l'ancienne URL affiche la page *FinOps Phases*
- https://www.finops.org/framework/ — *flexible and non-prescriptive*, *start where the greatest need is*, domaines vs capabilities
- https://learn.microsoft.com/en-us/training/modules/get-started-with-finops/5-finops-phases — boucle itérative, pas de séquence stricte, équipes à des étapes différentes
- https://www.oreilly.com/library/view/cloud-finops-2nd/9781492098348/ — livre *Cloud FinOps* 2e éd., chapitre « The FinOps Lifecycle »
- https://www.finops.org/framework/capabilities/finops-assessment/ — cadence annuelle à trimestrielle des assessments
