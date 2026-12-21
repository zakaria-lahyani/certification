# Priorisation — FinOps Certified Engineer
> Fiche détaillée du sujet « Priorisation » de la mind map de [02 — Optimiser l'usage](../02-optimisation-usage.md). Domaine officiel : **Optimizations** et **Data-Driven Decision Making** (thèmes du cours FCE) ; capability **Usage Optimization** (domaine *Optimize Usage & Cost* du Framework), avec le reporting des économies de *KPIs & Benchmarking* (domaine *Quantify Business Value*).

## L'essentiel en 5 lignes
- Le Framework demande de *« Determine value versus risk thresholds for each workload to prioritize optimization efforts effectively »* et de classer les opportunités avec une **méthode constante**, en estimant l'**effort** (main-d'œuvre, impact opérationnel, outillage).
- **Matrice gain × effort** pondérée par le risque : **quick wins** (gain élevé, effort faible) maintenant, **big bets** en roadmap avec business case, **fill-ins** automatisés en masse, **money pits** abandonnés (sous le value threshold).
- Calculs à connaître : **score = économie mensuelle × facteur de risque ÷ jours d'effort** ; **payback = coût de mise en œuvre ÷ économie mensuelle** ; **COIN = [1 − (opportunités d'économie ÷ coût total)] × 100**.
- **Savings** = baisse **visible sur la facture** par rapport à une baseline (run rate reduction) ; **cost avoidance** = dépense future évitée, **invisible** sur la facture : réelle, mais **reportée séparément**.
- Économies calculées sur le **coût effectif** (après remises), pas sur le prix public ; **pas de double comptabilisation** usage + tarif ; **usage avant tarif, avec nuance** : on engage tout de suite la **base stable** post-optimisation.

## Ce que dit le Framework (Usage Optimization)
### Responsabilités et activités
| Élément du Framework | Ce que l'ingénieur en fait |
|---|---|
| *« Prioritize optimization activities across both production and pre-production environments »* | Un seul backlog, hors prod compris (souvent les quick wins) |
| Seuils **valeur vs risque** par workload ; seuils *« so that time is not wasted on trivial improvements »* | Fixer un **value threshold** (ex. payback ≤ 6 mois, gain ≥ 100 €/mois) |
| Cibles d'optimisation sur **coût, performance et durabilité** | Une cible d'utilisation par classe de workload |
| Estimer le coût de l'effort : **labor, operational impact, tooling** | Jours × taux journalier + risque de régression |
| Walk : *« Able to estimate the potential savings »* ; *« Measure the actual impact of completed optimization activities against initial estimates »* | Suivi **réel vs estimé** de chaque ticket |
| Engineering : *« evaluate the cost, effort, and business impact of optimization opportunities »* avec FinOps et Product | Estimation conjointe, arbitrage par Product |

### Maturité
| Niveau | Citation | Concrètement |
|---|---|---|
| **Crawl** | *« Optimization happens through periodic manual review of resources already running »* | Revue mensuelle, tableur |
| **Walk** | *« Basic automation of simple and repeatable optimization processes is in place »* | Fill-ins automatisés, économies estimées avant action |
| **Run** | *« Automation is broadly in place to alert on, action, or clean up idle and wasteful resources »* | Backlog alimenté automatiquement, remédiation ([fiche 05](../05-automatisation-gouvernance/06-remediation.md)) |

### KPIs de la page
| KPI | Formule | Lecture |
|---|---|---|
| **Cost Optimization Index (COIN)** | [1 − (Total Savings Opportunity ÷ Total Cost)] × 100 | 0 à 100, inverse du gaspillage ; 100 = aucune opportunité ouverte |
| **Auto-scaling Efficiency Rate** | Coût à capacité statique maximale ÷ coût avec autoscaling, pour la même demande | Plus haut = mieux |
| **Efficiency & Performance ROI** | (Cost Savings + Performance Gains) ÷ Implementation Cost | Intègre la valeur de performance, pas seulement l'économie |
| **Data Center PUE** | Énergie totale du site ÷ énergie IT | Proche de 1,0 = efficace |

Calcul COIN : coût mensuel 100 000 €, opportunités identifiées 9 292 €/mois → [1 − 9 292 ÷ 100 000] × 100 = **90,7**. Après réalisation des quick wins (3 036 €), opportunités restantes 6 256 € → COIN **93,7** (si le coût total ne change pas, à recalculer en pratique).

## Quick wins
### La matrice gain × effort
| | Effort faible | Effort élevé |
|---|---|---|
| **Gain élevé** | **Quick wins** → maintenant (orphelins, scheduling, lifecycle) | **Big bets** → roadmap, business case (ré-architecture, ARM, Kubernetes) |
| **Gain faible** | **Fill-ins** → automatiser en masse (IP libres, policies) | **Money pits** → ne pas faire (sous le value threshold) |

Le **risque** module la matrice : un gain élevé sur une base de prod critique n'est pas un quick win si l'intervention exige un redémarrage risqué.

### Les formules
- **Score** = économie mensuelle × facteur de risque ÷ effort (jours). Facteurs de la fiche parente : faible **1**, moyen **0,7**, élevé **0,4**.
- **Coût de mise en œuvre** = jours × taux journalier (600 €/jour dans l'exercice), plus outillage et impact opérationnel si connus.
- **Payback** (mois) = coût de mise en œuvre ÷ économie mensuelle.
- **Value threshold** : ex. payback ≤ 6 mois ; au-delà, on ne lance pas **pour le coût seul**.

### Exercice résolu : prioriser 10 opportunités
Données de la fiche parente (§ Lab, partie 5). Coût de main-d'œuvre 600 €/jour.

| # | Opportunité | Calcul de l'économie (€/mois) | Jours | Risque | Score | Payback |
|---|---|---|---|---|---|---|
| 4 | 100 To de logs hot à 0,020 €/Go, 80 % → cold à 0,004 €/Go | 80 000 Go × 0,016 = **1 280** | 1 | 1 | 1 280 | 600 ÷ 1 280 ≈ 0,5 |
| 1 | 12 VMs de dev à 0,20 €/h, 24/7 → 12 h × 5 j | 12 × 0,20 × 730 = 1 752 ; × (1 − 60/168) = **1 126** | 2 | 1 | 563 | 1 200 ÷ 1 126 ≈ 1,1 |
| 2 | 40 disques non attachés (600 €), garder des snapshots (60 €) | 600 − 60 = **540** | 1 | 1 | 540 | 600 ÷ 540 ≈ 1,1 |
| 8 | 25 IP publiques libres à 3,60 € | 25 × 3,60 = **90** | 0,5 | 1 | 180 | 300 ÷ 90 ≈ 3,3 |
| 5 | AKS 20 nœuds à 0,40 €/h → 12 après rightsizing des requests | 8 × 0,40 × 730 = **2 336** | 10 | 0,7 | 163,5 | 6 000 ÷ 2 336 ≈ 2,6 |
| 3 | VM SQL 1 200 € → demi-taille | **600** | 3 | 0,7 | 140 | 1 800 ÷ 600 = 3 |
| 9 | 50 To/mois cross-région à 0,02 €/Go → co-localiser | 50 000 × 0,02 = **1 000** | 5 | 0,7 | 140 | 3 000 ÷ 1 000 = 3 |
| 6 | Batch 2 000 € on-demand → spot −70 % | 2 000 × 0,70 = **1 400** | 8 | 0,7 | 122,5 | 4 800 ÷ 1 400 ≈ 3,4 |
| 7 | Monolithe → serverless | **900** | 40 | 0,4 | 9 | 24 000 ÷ 900 ≈ 26,7 |
| 10 | Réécrire un job Python | **20** | 3 | 1 | 6,7 | 1 800 ÷ 20 = 90 |

Décisions :
- **Quick wins** (4, 1, 2, 8) : **3 036 €/mois** pour 4,5 jours.
- **À planifier** (5, 3, 9, 6) : rentables sous le seuil de 6 mois ; le 3 et le 6 demandent de vérifier les engagements et le checkpointing.
- **Hors seuil** : 7 (26,7 mois, sauf autre valeur : performance, time-to-market → **Efficiency & Performance ROI**) et 10 (**money pit**).
- Total retenu : 1 126 + 540 + 600 + 1 280 + 2 336 + 1 400 + 90 + 1 000 = **8 372 €/mois** (≈ 100 k€/an).

### Estimer l'effort et le risque
| Critère | Risque faible (× 1) | Risque moyen (× 0,7) | Risque élevé (× 0,4) |
|---|---|---|---|
| Interruption | Aucune (suppression d'un orphelin notifié) | Redémarrage planifié | Migration, changement d'architecture |
| Réversibilité | Immédiate (redémarrer, re-tierer) | Quelques heures | Difficile (données migrées, code réécrit) |
| Environnement | Hors prod | Prod non critique | Prod critique, user-facing |
| Dépendances | Aucune | Une équipe | Plusieurs équipes, fournisseur |

L'effort inclut le temps d'ingénierie, les tests, la coordination, l'outillage et l'impact opérationnel (fenêtre de maintenance), comme le demande la page Usage Optimization.

### Calcul : justifier un big bet par la valeur, pas par le coût seul
Ré-architecture du monolithe (n° 7) : 24 000 € d'effort, 900 €/mois d'économie, et une latence p95 réduite de 40 % que Product valorise à 12 000 €/an de conversion supplémentaire (chiffre fictif, à faire valider par Product).
1. Économie annuelle : 900 × 12 = 10 800 €.
2. **Efficiency & Performance ROI** sur 1 an = (10 800 + 12 000) ÷ 24 000 ≈ **0,95** ; sur 2 ans = (21 600 + 24 000) ÷ 24 000 = **1,9**.
3. Lecture : non rentable pour le coût seul (payback 26,7 mois), défendable sur 2 ans **si** le gain de performance est confirmé. La décision revient à Product, avec un arbitrage documenté ([01 — Iron Triangle](01-iron-triangle.md)).

### Calcul : Auto-scaling Efficiency Rate
Service dimensionné au pic : 20 instances à 0,20 €/h en permanence = 20 × 0,20 × 730 = **2 920 €/mois**. Avec autoscaling, 9 instances en moyenne pour la même demande = **1 314 €/mois**.
- Rate = 2 920 ÷ 1 314 ≈ **2,22** (plus haut = mieux) ; économie 1 606 €/mois.
- Un minimum d'instances trop haut (ex. 15) fait chuter le ratio : c'est un signal à mettre dans le backlog.

### Le backlog d'optimisation
- Tenu **dans l'outil des équipes** (tickets), pas dans un tableur FinOps à part.
- Chaque ticket : ressource, **propriétaire ingénieur**, économie estimée (au coût effectif), effort, risque, date, **économie réalisée** après coup.
- Le **rightsizing est mené par l'ingénierie** ; FinOps fournit données, priorités, suivi et reporting.
- Mesure **réel vs estimé** : ex. scheduling estimé 1 126 €/mois, réalisé 950 € (des VMs relancées le week-end) → 84 % de l'estimation, cause documentée, estimation suivante corrigée.

Exemple de ticket (champs minimaux) :
```yaml
id: OPT-042
titre: Scheduling des 12 VMs de dev (12 h x 5 j)
proprietaire: equipe-data-platform      # ingénieur responsable
quadrant: quick-win
economie_estimee_eur_mois: 1126         # au coût effectif
effort_jours: 2
risque: faible                          # facteur 1
score: 563
payback_mois: 1.1
categorie_reporting: savings            # ou cost-avoidance
economie_realisee_eur_mois: 950         # mesurée sur la facture du mois suivant
```

## Usage avant tarif, avec nuance
- On ne réserve pas une ressource **surdimensionnée** : le gaspillage serait verrouillé 1 à 3 ans au tarif réduit.
- Mais **attendre la fin de toute l'optimisation** coûte aussi : chaque mois sans engagement sur la base stable est une économie de tarif perdue.
- Méthode : estimer le **plancher post-optimisation**, engager **en dessous** de ce plancher, itérer (achats échelonnés). Détail du portefeuille : [fiche 03](../03-optimisation-tarif/04-portefeuille.md).

Calcul : base stable actuelle 20 000 €/mois on-demand ; l'optimisation prévue (6 mois de travail) doit la réduire de 20 % → plancher attendu 16 000 €. Un engagement remise 30 %.
1. Attendre 6 mois : économie de tarif perdue ≈ 16 000 × 0,30 × 6 = **28 800 €** (sur le seul plancher).
2. Engager tout de suite **14 000 €** d'usage équivalent on-demand (sous le plancher, marge de sécurité) : **4 200 €/mois** de remise dès le premier mois.
3. Compléter l'engagement quand l'usage optimisé est stabilisé.

## Savings vs avoidance
Définitions et règles du Framework : fiche FOCP [Savings vs Avoidance](../../../03-finops-practitioner/topics/04-quantify-business-value/06-savings-vs-avoidance.md). Ici, l'application aux actions d'ingénierie.

| Action d'ingénierie | Catégorie | Pourquoi |
|---|---|---|
| Rightsizing d'une base existante (10 k€ → 6 k€) | **Savings** (run rate reduction) : 4 k€/mois | La facture baisse par rapport à la baseline |
| Suppression de disques orphelins | **Savings** | Ligne de facture qui disparaît |
| Policy qui bloque un déploiement surdimensionné (+3 k€/mois évités) | **Cost avoidance** | Jamais facturé |
| Choix d'une architecture serverless à la conception, moins chère que l'alternative chiffrée | **Cost avoidance** | Comparaison à un contrefactuel, pas à une facture |
| Remise négociée sur un usage **existant** | Savings (de tarif) | Le taux payé baisse |
| Anomalie détectée et corrigée en 2 jours au lieu de 30 | Cost avoidance (dépense imprévue évitée) | Projection de ce qui aurait été dépensé |

### Calcul : reporter un trimestre
- Rightsizing appliqué au début du mois 2 : 4 000 €/mois → effet sur le trimestre = 4 000 × 2 = **8 000 € de savings** ; « annualisé » 48 000 € (ne pas le présenter comme l'effet de l'exercice).
- Policy de blocage : **3 000 €/mois de cost avoidance** sur la base d'une **baseline contrefactuelle documentée** (le déploiement demandé, chiffré avant blocage), reporté dans une colonne distincte.
- Question type examen : réponse = **4 000 $ de savings et 3 000 $ de cost avoidance** (Q8 de la fiche parente), jamais 7 000 $ de savings.

### Coût effectif et double comptabilisation
**Toujours calculer sur le coût effectif** (`EffectiveCost` en FOCUS), pas sur le prix public (`ListCost`) : voir [01 — FOCUS](../01-comprendre-couts-allocation/04-focus.md).

Calcul 1 : usage et tarif sur la même ressource. Workload 10 000 €/mois on-demand ; rightsizing −30 %, puis engagement −25 % sur le reste.
| Méthode | Calcul | Économie |
|---|---|---|
| Correcte (séquentielle) | 10 000 → 7 000 → 7 000 × 0,75 = 5 250 | 3 000 (usage) + 1 750 (tarif) = **4 750 €** |
| Fausse (additionnée) | 30 % × 10 000 + 25 % × 10 000 | 5 500 € : **750 € comptés deux fois** |

Calcul 2 : rightsizing d'une VM couverte par une réservation. VM à 1 200 €/mois au prix public, coût effectif 720 € grâce à une réservation (−40 %). On la passe en demi-taille.
- Économie « Advisor » au prix public : 600 €/mois.
- Si la capacité réservée libérée (réservation flexible en taille) couvre **une autre ressource qui payait l'on-demand** : c'est cette autre ligne qui baisse, d'au plus 600 €/mois au prix public.
- Si la capacité libérée **ne sert à rien** : la réservation est payée quand même → économie **0 €** jusqu'à son terme ; au renouvellement, on n'achète que la moitié → **360 €/mois** (720 × 0,5).
- D'où : coordonner rightsizing et portefeuille d'engagements, et reporter au coût effectif constaté sur la facture.

### Reporter proprement
| Colonne du rapport | Contenu |
|---|---|
| Savings (run rate reduction) | Baisse vs baseline, au coût effectif, sur la période réelle |
| Cost avoidance | Dépense évitée vs contrefactuel documenté, horizon défini |
| Économie estimée vs réalisée | Précision des estimations |
| Opportunités ouvertes | Alimentent le COIN |
Voir aussi [04 — Décider](../04-valeur-prevision/06-decider.md) pour le reporting et les arbitrages.

## Tableaux de comparaison / de décision
| Opportunité typique | Quadrant | Action |
|---|---|---|
| Orphelins, scheduling hors prod, lifecycle de logs | Quick win | Faire cette semaine, après notification |
| IP libres, tags manquants, petits disques | Fill-in | Automatiser (policy, script) |
| Kubernetes, ARM, co-localisation de données | Big bet rentable | Planifier, business case court |
| Ré-architecture complète pour 900 €/mois | Big bet hors seuil | Seulement si autre valeur |
| Réécriture pour 20 €/mois | Money pit | Ne pas faire |

| Question | Réponse |
|---|---|
| Rightsizer ou réserver d'abord ? | Rightsizer d'abord, mais engager **la base stable** sans attendre |
| Prix public ou coût effectif ? | **Coût effectif** |
| Policy qui empêche une dépense : savings ? | Non, **cost avoidance** |
| Prod ou hors prod d'abord ? | Les deux dans le même backlog ; hors prod souvent moins risqué |
| Qui exécute ? | L'**ingénierie** (propriétaire) ; FinOps priorise et suit |

## Pièges d'examen
- Reporter le cost avoidance comme une baisse de facture → faux, colonne séparée.
- Additionner savings d'usage et de tarif en pourcentages du coût initial → double comptabilisation.
- Utiliser l'économie Advisor (prix publics, sans réservations) comme économie réalisée.
- Commencer par le big bet le plus spectaculaire plutôt que par les quick wins.
- Lancer un money pit « parce que toute économie est bonne » : le value threshold existe pour l'éviter.
- Attendre que tout soit optimisé avant d'acheter le moindre engagement.
- Présenter l'économie annualisée comme l'effet de l'exercice en cours.
- Laisser FinOps exécuter le rightsizing à la place des équipes : l'ingénierie possède l'action.
- Oublier le **risque** dans le score : un gain élevé sur une prod critique n'est pas un quick win.

## Questions flash
1. Formule du score de priorisation de la fiche ?
<details><summary>Réponse</summary>

Économie mensuelle × facteur de risque ÷ effort en jours.
</details>

2. Payback d'une action à 24 000 € qui économise 900 €/mois ?
<details><summary>Réponse</summary>

24 000 ÷ 900 ≈ **26,7 mois** : hors d'un seuil de 6 mois.
</details>

3. Formule du COIN ?
<details><summary>Réponse</summary>

[1 − (opportunités d'économie ÷ coût total)] × 100 ; de 0 à 100, inverse du gaspillage.
</details>

4. Rightsizing de 10 k$ à 6 k$ et policy qui évite 3 k$ : comment reporter ?
<details><summary>Réponse</summary>

**4 000 $ de savings** et **3 000 $ de cost avoidance**, séparément.
</details>

5. Rightsizing −30 % puis engagement −25 % sur 10 000 € : économie totale ?
<details><summary>Réponse</summary>

10 000 → 7 000 → 5 250 : **4 750 €** (pas 5 500 €).
</details>

6. Que met-on dans le quadrant « fill-ins » ?
<details><summary>Réponse</summary>

Gain faible, effort faible : à **automatiser en masse** (IP libres, policies).
</details>

7. Selon le Framework, que mesure-t-on au niveau Walk sur les économies ?
<details><summary>Réponse</summary>

On estime l'économie potentielle **avant** l'action et on mesure l'impact réel des optimisations **face aux estimations initiales**.
</details>

8. Pourquoi l'économie d'un rightsizing peut-elle être nulle malgré une recommandation de 600 €/mois ?
<details><summary>Réponse</summary>

La ressource était couverte par une réservation : si la capacité réservée libérée n'est pas réutilisée, l'engagement est payé quand même ; l'économie se calcule au coût effectif.
</details>

9. Que dit la page Usage Optimization sur les value thresholds ?
<details><summary>Réponse</summary>

Fixer des seuils **valeur vs risque par workload** pour prioriser, *« so that time is not wasted on trivial improvements »*.
</details>

10. Formule de l'Efficiency & Performance ROI ?
<details><summary>Réponse</summary>

(Cost Savings + Performance Gains) ÷ Implementation Cost.
</details>

## Sources
- https://www.finops.org/framework/capabilities/usage-optimization/ — value thresholds, priorisation, estimation de l'effort, réel vs estimé, maturité, COIN, Auto-scaling Efficiency Rate, Efficiency & Performance ROI
- https://www.finops.org/framework/capabilities/rate-optimization/ — engagements, ordre usage / tarif (voir fiche 03)
- https://focus.finops.org — `EffectiveCost` vs `ListCost`
- Fiche FOCP [Savings vs Avoidance](../../../03-finops-practitioner/topics/04-quantify-business-value/06-savings-vs-avoidance.md) — définitions du glossaire, baseline contrefactuelle
- Fiche parente [02 — Optimiser l'usage](../02-optimisation-usage.md) §12, Lab partie 5, question Q8
