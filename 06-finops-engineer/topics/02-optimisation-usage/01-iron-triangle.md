# The Iron Triangle — FinOps Certified Engineer
> Fiche détaillée du sujet « Iron Triangle » de la mind map de [02 — Optimiser l'usage](../02-optimisation-usage.md). Domaine officiel : **The Iron Triangle** (thème officiel du cours FCE ; aucune pondération publiée).

## L'essentiel en 5 lignes
- Principe FinOps n° 2 (*Business value drives technology decisions*) : **« Make conscious trade-off decisions among cost, quality, and speed. »** L'Iron Triangle est l'outil qui rend cet arbitrage explicite.
- Persona **Engineering** (finops.org), objectif principal : **« Deliver technology solutions that balance cost, speed, and quality to achieve organizational objectives. »**
- « Good, fast, cheap : pick two » : en général on optimise **deux coins**, le troisième en pâtit. Le FinOps ne vise pas le coût minimal : il exige un arbitrage **conscient, documenté et revu** après livraison.
- La capability **Usage Optimization** élargit le triangle : arbitrer entre **coût, qualité, performance et impact environnemental** ; une utilisation au-dessus ou en dessous de l'optimum peut être justifiée par la **valeur métier**.
- **Value thresholds** : seuils **valeur / risque par workload** pour prioriser et ne pas perdre de temps sur des gains triviaux ; on juge le résultat sur le **coût unitaire**, pas sur la facture brute.

## Cost Speed Quality
### D'où vient le triangle
- Le « triangle de projet » (périmètre/qualité, délai, coût) vient de la gestion de projet. Le cours FCE l'applique aux décisions d'ingénierie cloud : chaque choix d'architecture déplace le point d'équilibre entre les trois coins.
- Côté FinOps Framework, la formulation officielle est le principe n° 2 : *« Make conscious trade-off decisions among cost, quality, and speed. »* (voir la fiche FOCP [Six principes](../../../03-finops-practitioner/topics/01-principes-scopes-personas/02-six-principes.md)).
- Le principe n° 3 complète : *« Technical teams must consider cost as a first-class metric from the beginning of the software development lifecycle. »* Le coût devient une **exigence non fonctionnelle**, au même titre que la latence ou la disponibilité.
- La page « What is FinOps » présente le FinOps comme ce qui permet aux équipes d'ingénierie et métier de faire des arbitrages entre **speed, cost et quality** dans leurs décisions d'architecture et d'investissement.

### Les trois coins, version ingénieur
| Coin | Ce qu'il recouvre | Comment l'ingénieur le mesure |
|---|---|---|
| **Cost** | Dépense et efficacité de consommation | Coût effectif (après remises), **coût unitaire** (par transaction, par To traité, par client), taux d'utilisation |
| **Speed** | Time-to-market, vitesse de livraison, vitesse de reprise | Lead time, fréquence de déploiement, délai de mise à disposition d'un environnement, RTO |
| **Quality** | Performance, fiabilité, sécurité, résilience | SLO / SLA, latence p95/p99, taux d'erreur, RPO, posture de sécurité |

- La page **Usage Optimization** sépare **performance** de la qualité et ajoute l'**environmental impact** : en pratique, l'ingénieur arbitre sur **quatre axes** (coût, qualité, performance, carbone). Le carbone est traité dans [10 — Sustainability](10-sustainability.md).
- Le Framework admet qu'une **utilisation plus haute** que l'optimum soit justifiée par la valeur (on accepte un risque de performance pour économiser), et inversement qu'on **sur-dimensionne** volontairement (marge pour un pic, VM de DR, préchauffe).
- KPIs cités pour le persona Engineering : *Revenue per unit of infrastructure costs*, *Cost per deployed service*, *Service utilization rates*, showback/chargeback.
- Pain point officiel du persona : *« Mismatch of incentives to develop quickly, add features, and optimize at once »*. C'est exactement le triangle : l'équipe est poussée sur la vitesse et les fonctions ; sans arbitrage explicite, le coût passe en dernier.

### Exemple chiffré : le prix d'un « 9 » de disponibilité
Une API interne coûte **1 500 €/mois** sur une seule zone. La version multi-zone (2 zones, répartiteur, réplication) coûte **3 000 €/mois** (prix fictifs).
1. Indisponibilité tolérée par mois (730 h) :
   - SLO 99,9 % → 0,1 % × 730 h = 0,73 h = **43,8 min** ;
   - SLO 99,99 % → 0,01 % × 730 h = **4,38 min**.
2. Indisponibilité évitée : 43,8 − 4,38 = **39,4 min/mois**.
3. Surcoût : 3 000 − 1 500 = **1 500 €/mois**.
4. Seuil de rentabilité : 1 500 ÷ 39,4 ≈ **38 €/minute** d'indisponibilité.
5. Décision : si une minute d'arrêt coûte plus de 38 € (revenu perdu, pénalités, image), la **qualité** justifie le coût ; sinon, rester à 99,9 % et le documenter.

Leçon : le triangle se tranche avec des **chiffres** (coût de l'arrêt, coût du retard, coût de la capacité), pas avec des préférences. Les SLA réels des services Azure (VM seule, availability set, zones) sont rappelés dans la fiche AZ-104 [Machines virtuelles](../../../04-az-104/topics/03-compute/02-vm.md).

## Pick two
### La règle
- Sur une décision donnée, on peut en général **maximiser deux coins** ; le troisième est le **compromis accepté**.
- Ce compromis n'est pas une faute s'il est **conscient** (décidé), **documenté** (qui, pourquoi, combien, jusqu'à quand) et **revu** (date de réexamen).
- Le triangle n'est **pas figé dans le temps** : un produit commence souvent en Speed + Quality, puis bascule vers Cost + Quality quand la demande se stabilise. L'arbitrage a une **date d'expiration**.

### Les six profils types
| Exigence métier | Coins prioritaires | Compromis acceptable | Choix techniques typiques |
|---|---|---|---|
| Lancement dans 2 semaines pour un événement | Speed + Quality | **Coût** élevé temporairement, à revoir après | Services managés, on-demand, marge de capacité, rightsizing planifié après l'événement |
| Paiement en prod, SLA 99,99 % | Quality (+ Speed de reprise) | **Coût** : redondance, réplicas | Multi-zone, réplicas, autoscaling avec marge ; engagement sur la base stable |
| Batch analytique nocturne, deadline 6 h | Cost + Quality (résultat exact) | **Vitesse** : le job peut être plus lent | Spot avec checkpoint, ARM, scale-to-zero, décalage horaire |
| PoC ou sandbox | Speed + Cost | **Qualité** : pas de HA, interruptions acceptées | Spot, burstable, une seule zone, TTL / suppression auto |
| Archive réglementaire, lue sur demande d'audit | Cost + Quality (intégrité, rétention) | **Vitesse** de restitution (heures) | Tier Archive, lifecycle, LRS si le RPO l'autorise |
| Produit en hypercroissance | Speed | **Coût unitaire** élevé au début, sous surveillance | On-demand, serverless ; optimiser quand la demande se stabilise |

### Ce que l'ingénieur documente
Un arbitrage se trace comme une décision d'architecture (ADR) avec une section coût :

| Champ | Exemple |
|---|---|
| Contexte | Lancement campagne le 15 mars, trafic ×5 attendu |
| Coins retenus | Speed + Quality |
| Coût accepté | +5 000 €/mois pendant 2 mois (on-demand, marge 2× sur le pic) |
| Valeur attendue | 80 000 € de chiffre d'affaires de campagne |
| Garde-fous | Budget et alerte à 110 %, tags `campaign=spring` |
| Date de revue | 30 avril : rightsizing, retour à 1,3× le pic, engagement sur la base |
| Propriétaire | Tech lead de l'équipe produit |

### Exemple chiffré : la prime de vitesse
Lancement d'une fonctionnalité pour un événement :
- Option A (optimisée) : 3 semaines de travail d'optimisation à 600 €/jour = 15 jours × 600 = **9 000 €**, puis 7 000 €/mois → **le lancement rate l'événement**.
- Option B (vitesse) : services managés en on-demand avec marge, **12 000 €/mois** pendant 2 mois, puis rightsizing (3 jours = 1 800 €) pour revenir à 7 000 €/mois.
- Surcoût de B sur la période : 2 × (12 000 − 7 000) + 1 800 = **11 800 €**.
- Valeur de l'événement : 80 000 € de marge. B est rationnel : on **achète de la vitesse**. L'erreur serait de **ne pas planifier** la revue du 3e mois : le surcoût deviendrait permanent (+60 000 €/an).

### Exemple chiffré : sacrifier la vitesse d'un batch
Batch ETL nocturne : 20 nœuds pendant 4 h, fenêtre disponible de 6 h (deadline 6 h du matin), on-demand à **0,50 €/h** par nœud ; spot à **−70 %** (0,15 €/h) mais interruptions et reprises sur checkpoint allongent le run de **30 %** (prix et taux fictifs).
1. On-demand : 20 × 4 × 0,50 = **40 €/run** ; 30 runs → **1 200 €/mois**.
2. Spot : durée 4 × 1,3 = 5,2 h (< 6 h : la deadline tient) ; 20 × 5,2 × 0,15 = **15,60 €/run** ; 30 runs → **468 €/mois**.
3. Économie : 1 200 − 468 = **732 €/mois** ; coin sacrifié : la **vitesse** (5,2 h au lieu de 4 h), qualité intacte (résultat exact, deadline respectée).
4. Garde-fou : si la durée projetée dépasse la fenêtre (ex. interruptions massives), basculer automatiquement en on-demand ; c'est la qualité qui reprend la main.

### Quels leviers servent quelle paire
| Paire visée | Leviers typiques | Ce qu'on paie |
|---|---|---|
| Speed + Quality | Services managés, on-demand, marge de capacité, multi-zone | Coût |
| Cost + Quality | Spot avec checkpoint, scheduling, tiers froids, engagements sur la base stable | Vitesse (durée, délai de restitution) |
| Speed + Cost | Serverless, burstable, une seule zone, environnements éphémères | Qualité (HA, résilience) |
| Les trois à la fois | Supprimer l'inactif, génération récente, automatisation | Effort d'ingénierie initial |

### Nuances à connaître
- Le triangle n'est pas une loi physique : certains leviers améliorent **deux coins sans dégrader le troisième** (supprimer l'inactif, scheduling du hors prod, génération récente plus performante et moins chère, automatisation). C'est pourquoi ils sont prioritaires (voir [09 — Priorisation](09-priorisation.md)).
- « Le moins cher » n'est **jamais** la bonne réponse s'il viole une exigence (SLA, conformité, performance). La bonne réponse est **le coût le plus bas qui respecte les exigences**.
- Le shift-left (estimer le coût dès la conception) permet de trancher le triangle **avant** le déploiement, quand changer coûte peu (voir [Shift left](../04-valeur-prevision/03-shift-left.md)).

## Value thresholds
### Définition officielle
- Page Usage Optimization : *« Determine value versus risk thresholds for each workload to prioritize optimization efforts effectively. »* Les seuils servent aussi à éviter de passer du temps sur des **améliorations triviales**.
- On fixe des seuils **par workload** (critique vs non critique) et des **cibles** de coût, de performance et de durabilité.
- À maturité **Run**, les recommandations sont **triées par valeur et effort** et suivies jusqu'à résolution ; seules celles au-dessus des seuils remontent aux équipes.

### Construire un seuil
| Composant | Exemple de règle |
|---|---|
| Gain minimal | Économie ≥ 200 €/mois par action |
| Payback maximal | Coût de mise en œuvre ÷ économie mensuelle ≤ 6 mois |
| Facteur de risque | Faible 1 · moyen 0,7 · élevé 0,4 (pondère l'économie) |
| Exclusions | Workloads en gel (clôture, période de soldes), DR, préchauffe |
| Cibles | Prod user-facing : CPU p95 cible ≤ 40 % ; hors prod : ≤ 80 % ; CO2e par transaction en baisse |

### Exemple chiffré : sous le seuil
Gain de **15 €/mois** pour **2 jours** d'ingénierie à 600 €/jour :
- coût de mise en œuvre = 2 × 600 = **1 200 €** ;
- payback = 1 200 ÷ 15 = **80 mois** ;
- seuil = 6 mois → **ne rien faire** (*money pit*), sauf autre valeur (sécurité, dette technique).

### Exemple chiffré : au-dessus du seuil, mais risqué
Rightsizing d'une base de production : **600 €/mois**, 3 jours, risque moyen (0,7).
- Payback = 1 800 ÷ 600 = **3 mois** (≤ 6) ;
- score pondéré = 600 × 0,7 ÷ 3 = **140** ;
- décision : **faire**, avec fenêtre de maintenance et retour arrière prévu. Les méthodes de score et la matrice gain × effort sont détaillées dans [09 — Priorisation](09-priorisation.md).

### Juger par la valeur : le coût unitaire
Un coût total qui monte n'est pas un problème si le **coût unitaire** baisse.

| Mois | Coût total | Transactions | Coût par 1 000 transactions |
|---|---|---|---|
| Janvier | 10 000 € | 1,0 M | 10 000 ÷ 1 000 = **10,00 €** |
| Février | 12 000 € (+20 %) | 1,5 M (+50 %) | 12 000 ÷ 1 500 = **8,00 €** (−20 %) |

- Lecture : la facture a pris 20 %, mais chaque transaction coûte 20 % de moins. L'arbitrage Speed (croissance) est **sain**.
- Signal d'alerte inverse : facture stable, volume en baisse → coût unitaire en hausse → capacité inactive à chercher (voir [04 — Gaspillage](04-gaspillage.md)).
- Les unit economics sont développés dans [Unit economics](../04-valeur-prevision/01-unit-economics.md) et, côté FOCP, dans [Unit Economics](../../../03-finops-practitioner/topics/04-quantify-business-value/05-unit-economics.md).

### Qui fixe quoi
| Persona | Rôle dans l'arbitrage |
|---|---|
| **Product** | Porte la valeur métier, le délai et le niveau de qualité attendu |
| **Engineering** | Traduit en options techniques chiffrées ; s'engage sur des délais réalistes ; met en œuvre |
| **FinOps** | Fournit données, seuils, priorisation et suivi réel vs estimé |
| **Finance** | Valide l'impact budgétaire et la prévision |
| **Leadership** | Tranche les conflits de priorité entre coins |

## Maturité de l'arbitrage (Usage Optimization)
| Niveau | Ce qu'on observe |
|---|---|
| **Crawl** | Stratégie et priorités de base ; revues manuelles et périodiques ; recommandations partagées de façon informelle ; durabilité émergente |
| **Walk** | Stratégie par type d'usage ; économies, effort et valeur durabilité **estimés** ; recommandations suivies ; contrôles de consommation définis à l'approbation d'un type de ressource |
| **Run** | Contrôles appliqués **automatiquement** au point d'usage ; données coût + utilisation + durabilité intégrées qui pilotent l'automatisation ; tri par valeur et effort, suivi jusqu'à résolution |

## Tableaux de comparaison / de décision
### Quel coin sacrifier ?
| Si l'exigence dominante est… | On sacrifie plutôt… | Signal qu'on a mal arbitré |
|---|---|---|
| Une date fixe (événement, réglementation) | Le coût (temporairement) | Surcoût toujours présent 6 mois après |
| Un SLA strict | Le coût | Redondance active sur un service non critique |
| Un budget plafonné | La vitesse ou la qualité non essentielle | SLA client violé |
| Une expérimentation | La qualité (HA, durabilité des données) | PoC devenu prod sans revue |
| Une rétention longue | La vitesse de restitution | Données d'audit en tier chaud |

### Arbitrage ponctuel ou permanent ?
| Arbitrage | Bon réflexe |
|---|---|
| Ponctuel (lancement, migration) | Date de revue + budget dédié + tag de campagne |
| Structurel (SLA, conformité) | Inscrit dans l'architecture de référence ; revu au renouvellement des contrats |
| Implicite (personne n'a décidé) | À rendre explicite : c'est la cible du FinOps |

## Pièges d'examen
- « La meilleure réponse est la moins chère » → faux : il faut **respecter les exigences** au moindre coût.
- Retarder un lancement à date fixe pour « optimiser d'abord » → sacrifie la vitesse exigée ; on accepte le surcoût et on planifie la revue.
- Mettre du **spot** sur un workload qui exige la haute disponibilité → sacrifie la qualité exigée.
- Supprimer la redondance pour tenir un budget alors qu'un SLA est exigé → mauvais coin sacrifié.
- Arbitrage « conscient » ne veut pas dire « oral » : il doit être **documenté** et **revu**.
- Juger une équipe sur la hausse de sa facture sans regarder le **coût unitaire**.
- Les **value thresholds** ne sont pas un plafond de dépense : ce sont des seuils **valeur / risque** pour décider quelles optimisations valent l'effort.
- Le triangle n'oppose pas Engineering et FinOps : c'est Engineering qui arbitre, avec Product et FinOps.
- Oublier le 4e axe de la page Usage Optimization : l'**impact environnemental**.
- Croire qu'un arbitrage est définitif : un surcoût accepté pour la vitesse a une **date de revue** ; sans elle, il devient permanent.

## Questions flash
1. Citez la phrase exacte du principe FinOps sur l'arbitrage.
<details><summary>Réponse</summary>

« Make conscious trade-off decisions among cost, quality, and speed. » (principe n° 2, *Business value drives technology decisions*).
</details>

2. Quel est l'objectif principal du persona Engineering selon finops.org ?
<details><summary>Réponse</summary>

« Deliver technology solutions that balance cost, speed, and quality to achieve organizational objectives. »
</details>

3. Un PoC doit être livré vite et coûter peu. Quel coin est sacrifié et avec quels choix techniques ?
<details><summary>Réponse</summary>

La **qualité** (pas de HA, interruptions acceptées) : spot, burstable, une seule zone, TTL / suppression automatique.
</details>

4. Quels axes la page Usage Optimization ajoute-t-elle au triangle ?
<details><summary>Réponse</summary>

La **performance** (distinguée de la qualité) et l'**impact environnemental** : arbitrage entre coût, qualité, performance et carbone.
</details>

5. Définition des value thresholds ?
<details><summary>Réponse</summary>

Des seuils **valeur / risque par workload** pour prioriser les optimisations et éviter de perdre du temps sur des gains triviaux.
</details>

6. Gain de 15 €/mois pour 2 jours à 600 €/jour, seuil de payback 6 mois : on fait ?
<details><summary>Réponse</summary>

Non : 1 200 ÷ 15 = **80 mois** de payback, très au-delà de 6 mois.
</details>

7. La facture passe de 10 000 € à 12 000 € et le volume de 1 M à 1,5 M transactions. Bonne ou mauvaise nouvelle ?
<details><summary>Réponse</summary>

Bonne : le coût par 1 000 transactions passe de **10 €** à **8 €** (−20 %).
</details>

8. SLO 99,9 % contre 99,99 % sur 730 h : combien de minutes d'indisponibilité tolérées chaque fois ?
<details><summary>Réponse</summary>

**43,8 min** contre **4,38 min** par mois.
</details>

9. Que doit contenir la trace d'un arbitrage « Speed + Quality, coût accepté » ?
<details><summary>Réponse</summary>

Contexte, coins retenus, surcoût chiffré et sa durée, valeur attendue, garde-fous (budget, alerte, tags), **date de revue**, propriétaire.
</details>

10. Citez deux leviers qui améliorent le coût sans dégrader la qualité ni la vitesse.
<details><summary>Réponse</summary>

Supprimer les ressources inactives ou orphelines ; arrêter le hors prod hors heures ouvrées (aussi : génération de VM plus récente, automatisation).
</details>

## Sources
- https://www.finops.org/framework/principles/ — principe 2 « Make conscious trade-off decisions among cost, quality, and speed » ; principe 3 « cost as a first-class metric »
- https://www.finops.org/framework/persona/engineering/ — objectif « balance cost, speed, and quality », KPIs et pain points du persona Engineering
- https://www.finops.org/framework/capabilities/usage-optimization/ — arbitrage coût / qualité / performance / impact environnemental, value thresholds, maturité Crawl / Walk / Run, responsabilités Engineering
- https://www.finops.org/introduction/what-is-finops/ — arbitrage speed, cost, quality par les équipes distribuées
- https://learn.finops.org/path/finops-certified-engineer — thème « The Iron Triangle » du cours FCE

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0).
