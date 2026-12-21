# Décider avec les données — FinOps Certified Engineer
> Fiche détaillée du sujet « Décider » de la mind map de [04 — Valeur, estimation et prévision](../04-valeur-prevision.md). Domaine officiel : **Data-Driven Decision Making** et **The Iron Triangle** (thèmes du cours FCE) ; capabilities *Unit Economics* et *KPIs & Benchmarking* du domaine Framework *Quantify Business Value*.

## L'essentiel en 5 lignes
- **Seuil de valeur** : une cible de coût unitaire par scope (sortie officielle de *Unit Economics* : fourchettes et seuils par scope) ; au-delà, revue ou arbitrage ; tant que le **revenu marginal > coût marginal**, croître est rentable.
- **Expériences coût vs performance** : faire varier **une seule** variable, mesurer coût par unité **et** métrique de service, choisir la configuration **la moins chère qui respecte le SLA/SLO** (*Iron Triangle* : coût, vitesse, qualité) ; ne jamais sacrifier un SLA pour une économie.
- **Reporter séparément** : *run rate reduction* (baisse de la dépense existante après une action directe, souvent appelée *savings* dans le cours), *savings* au sens strict du glossaire (dépense sous le budget de la Finance), *cost avoidance* (dépense future évitée, pas une baisse du run rate) ; ne jamais les additionner sans le dire.
- **Avoidance crédible** : baseline contrefactuelle documentée **avant** l'action (Walk), puis **validée** contre le résultat après coup (Run) ; Crawl = avoidance revendiquée sans baseline.
- **Benchmark interne** : comparer des **unit metrics normalisées et des tendances**, pas des totaux ; gamification ou incitations possibles, avec KPIs clairement définis, données exactes, objectifs transparents, leadership qui soutient ; garder un **decision record** chiffré pour comparer au réel.

## Seuil de valeur

### Fixer des seuils
- Sortie de la capability *Unit Economics* : des **cibles** (fourchettes, seuils) **par FinOps Scope** ; la même métrique peut avoir des cibles différentes selon le scope.
- Exemples : coût par To ≤ **35 €** pour l'ingestion ; coût de service par client ≤ **20 %** du revenu par client ; coût par résultat IA ≤ coût de l'alternative humaine.
- Au-dessus du seuil : revue de l'équipe, puis arbitrage (optimiser, accepter avec justification, revoir le prix ou le périmètre).
- Bases : [Unit economics](01-unit-economics.md) ; FOCP : [Savings vs avoidance](../../../03-finops-practitioner/topics/04-quantify-business-value/06-savings-vs-avoidance.md).

### Calcul : seuil relatif au revenu
Revenu mensuel par client **100 €** ; seuil = 20 % → coût de service ≤ **20 €/client**.
| Mois | Coût plateforme | Clients actifs | Coût par client | Statut |
|---|---|---|---|---|
| Octobre | 72 000 € | 4 000 | 18,00 € | OK |
| Novembre | 81 000 € | 4 200 | 19,29 € | Proche du seuil |
| Décembre | 92 000 € | 4 400 | **20,91 €** | Revue déclenchée |

Le coût total monte de 28 % sur la période, les clients de 10 % : la tendance unitaire, pas le total, déclenche la revue.

### Analyse marginale
- Un nouveau client apporte **300 €/mois** de revenu ; son coût **marginal** (volume supplémentaire × coût variable, sans la part fixe déjà payée) est de **120 €/mois** → marge marginale +180 € : l'accepter est rentable même si le coût **moyen** par client est de 140 €.
- Règle : décision d'**ajout** = marginal ; pilotage d'**efficacité** = moyen et tendance.
- Les unit economics doivent influencer tôt les décisions de **build vs buy**, d'architecture, de placement, de migration, de sourcing et de prix (niveau Run).

## Expériences coût perf

### Protocole
1. Fixer l'exigence de service : SLA/SLO (durée maximale, latence p95, fraîcheur).
2. Faire varier **une seule variable** : taille de cluster, SKU, Photon, tier de stockage, niveau de parallélisme.
3. Mesurer **coût par unité** (par To, par run réussi) **et** la métrique de service, sur des runs répétés (au moins 3).
4. Choisir la config **la moins chère qui respecte l'exigence**.
5. Consigner le résultat dans un decision record ; refaire le test quand le volume change fortement.
- *Iron Triangle* : coût, vitesse, qualité s'arbitrent ; la bonne réponse maximise la **valeur**, pas la baisse brute ([Iron Triangle](../02-optimisation-usage/01-iron-triangle.md)).

### Calcul 1 : job nocturne (SLA 90 min)
| Config | Durée | Coût par run | Respecte le SLA ? |
|---|---|---|---|
| X | 120 min | 40 $ | Non |
| Y | 60 min | 50 $ | Oui |
| Z | 30 min | 90 $ | Oui |

Choix : **Y** (la moins chère qui respecte 90 min). X viole l'exigence ; Z paie **40 $ par run** une vitesse que personne n'a demandée, soit 40 × 30 = **1 200 $/mois** pour un run quotidien.

### Calcul 2 : taille de cluster (2 To par run, SLO 60 min)
| Workers | Durée | Coût par run | Coût par To | SLO |
|---|---|---|---|---|
| 4 | 80 min | 32 € | 16,00 € | Non |
| 8 | 45 min | 36 € | 18,00 € | Oui |
| 16 | 28 min | 45 € | 22,50 € | Oui |

- Choix : **8 workers**. Le passage de 8 à 16 coûte +25 % pour un gain que le SLO ne valorise pas.
- Si le SLO passait à 30 min, la décision changerait : ce n'est pas le prix seul qui décide.

### Coût d'une feature (A/B)
- Feature flag + **tag dédié** (ou compteur d'usage par variante) pour isoler le coût de la variante.
- Exemple : la variante B (recommandations temps réel) coûte **+0,04 €** par utilisateur sur 100 000 utilisateurs = **+4 000 €/mois** ; la conversion passe de 2,0 % à 2,5 % → +500 conversions × 20 € de marge = **+10 000 €/mois**.
- Résultat net **+6 000 €/mois** : la feature qui coûte plus est la bonne décision. Elle ferait monter le coût par utilisateur : à documenter pour ne pas la confondre avec une dérive.

## Savings contre avoidance

### Définitions
| Terme | Définition (Framework / terminologie) | Exemple ingénieur |
|---|---|---|
| **Run rate reduction** (souvent appelée *savings*) | Montant réduit suite à une **action directe** (rightsizing, décommissionnement, extinction, achat de remises) | Rightsizing d'un cluster : 20 k€ → 14 k€/mois = **6 k€/mois** |
| **Savings** (sens strict de la terminologie) | Dépense **inférieure au budget** fixé par la Finance | Fin de trimestre 8 % sous budget |
| **Cost avoidance** | Action prise pour **éviter une dépense future** ; ne baisse pas la dépense par rapport au point de départ | Diff de PR corrigé de +2 000 € à +500 €/mois avant merge → **1 500 €/mois** évités |
| **Anomaly-Detected Cost Avoidance** (KPI) | Dépense imprévue et corrigible × jours projetés si rien n'avait été fait | 250 €/jour × 20 jours = **5 000 €** |

- Le cours FCE retient une définition stricte : **savings = réduction d'un coût existant**, distincte de l'avoidance ; la terminologie FinOps réserve même *savings* à l'écart sous budget et parle de *run rate reduction* pour la baisse après action.
- *KPIs & Benchmarking* : l'avoidance est une *« future expenditure prevented, not a reduction from the existing run rate »*.
- Le Practitioner doit **séparer avoidance, savings et cost reduction** (Unit Economics).

### Calcul : rapport du trimestre de l'équipe data
| Action | Catégorie | Montant mensuel |
|---|---|---|
| Rightsizing de 3 clusters existants | Run rate reduction | 6 000 € |
| Auto-termination 120 → 10 min sur un cluster existant | Run rate reduction | 2 200 € |
| Diff de PR corrigé avant merge | Cost avoidance | 1 500 € |
| Anomalie corrigée en 2 jours (projection 20 jours à 250 €) | Anomaly-detected avoidance | 5 000 € (ponctuel) |

- Réduction du run rate : **8 200 €/mois**, visible sur la facture.
- Avoidance : **1 500 €/mois** + **5 000 €** ponctuels, invisibles sur la facture, à justifier par leur baseline.
- Additionner « 14 700 € d'économies » mélange trois natures : erreur classique.

### Rendre une avoidance crédible
| Exigence | Concrètement |
|---|---|
| Baseline contrefactuelle **avant** l'action | Capture du diff de PR initial, du coût projeté de l'anomalie |
| Hypothèses de demande stables | Le volume prévu ne change pas entre baseline et réel |
| Preuve de l'intervention | Lien vers la PR, le ticket, le commit |
| Horizon de temps | Avoidance sur 12 mois, pas « à vie » |
| Validation après coup (Run) | À M+3 : le coût réel correspond-il à l'option choisie ? |

Maturité (*KPIs & Benchmarking*) : Crawl = avoidance sans baseline documentée ; Walk = baseline et contrefactuel documentés **avant** de créditer ; Run = baselines **validées** contre les résultats.

## Benchmark normalisé

### Interne
- Comparer des **unit metrics normalisées** et des **tendances**, pas des totaux : une équipe qui sert plus de clients dépense plus.
- Exemple : équipe A 120 000 € pour 4 000 clients = **30 €/client** ; équipe B 40 000 € pour 1 000 clients = **40 €/client**. Classée au total, A paraît la plus dépensière ; normalisée, elle est la plus efficace.
- Comparer aussi la **tendance** : A passe de 32 à 30 € (−6 %), B de 44 à 40 € (−9 %) ; B progresse plus vite.
- Walk : mécanismes cohérents de comparaison entre équipes et scopes, données en self-service ; Run : programmes d'**incitation et de reconnaissance** qui récompensent les comportements d'optimisation.
- **Gamification** : le Framework indique que l'efficacité du benchmarking interne peut être renforcée par la gamification ou des programmes d'incitation ; *leaderboard* et *scorecard* sont des termes de pratique.
- Conditions : KPIs **clairement définis**, objectifs **transparents**, données **exactes**, leadership **qui soutient**.
- Risques : métrique truquée (loi de Goodhart), comparaison de scopes non comparables, humiliation publique.

### Exemple de scorecard d'équipe (pratique)
| Équipe | Coût par unité (tendance 3 mois) | % conforme tags | Pipeline Jobs Waste | COIN | Reconnaissance |
|---|---|---|---|---|---|
| data-ingest | 28,1 €/To (−11 %) | 97 % | 2,2 % | 93 | « Waste hunter du trimestre » |
| data-gold | 74,4 €/To (+49 %) | 91 % | 12,5 % | 81 | Plan d'action accompagné |
| api-orders | 0,004 €/requête (−5 %) | 95 % | n/a | 90 | — |

- Les colonnes sont des **ratios** ou des **tendances** : comparables entre équipes de tailles différentes.
- Chaque KPI a une définition publiée (formule, source, période) : sans elle, les équipes contestent le classement au lieu d'optimiser.
- Effet Goodhart à surveiller : si le coût par To devient l'objectif, une équipe peut compter des To **relus** plusieurs fois ; garder un dénominateur difficile à truquer (To **utiles** traités avec succès).
- On reconnaît aussi la **progression** (data-gold qui redescend), pas seulement le meilleur score absolu.

### Externe
- Comparer à des pairs avec prudence pour **protéger les prix et l'usage** ; données agrégées, canaux encadrés (communauté FinOps Foundation, State of FinOps, analystes).
- Run : l'organisation **contribue** aux programmes de benchmarking de l'industrie.

### Engineering et benchmarking
- Créer des systèmes qui **émettent automatiquement une télémétrie de benchmarking exacte**.
- Fournir des données d'utilisation, de performance, d'efficacité, de durabilité comparables ; signaler les problèmes de qualité de données ; utiliser les benchmarks pour prioriser.

## Decision record

### Pourquoi
Garder la trace de **pourquoi** une option a été choisie, avec ses chiffres, ses hypothèses et ses métriques de suivi, pour pouvoir comparer au réel (feedback estimé vs réel, [Shift left](03-shift-left.md)) et revendiquer une avoidance crédible.

### Modèle (ADR enrichi)
```markdown
# DR-042 — Ingestion orders : streaming vs batch horaire
- Statut : accepté · Date : 2026-12-20 · Propriétaire : équipe data-ingest
- Contexte : volume prévu 160 To/mois (+15 %/trim.), SLO fraîcheur < 2 h
- Options :
  | Option | Coût estimé €/mois (fourchette, confiance) | Coût unitaire | Perf / risque |
  |---|---|---|---|
  | A. Streaming continu | 9 000–11 000 (moyenne) | ~62 €/To | fraîcheur 5 min |
  | B. Batch horaire job compute | 4 500–5 500 (haute) | ~31 €/To | fraîcheur 1 h |
- Décision : B, respecte le SLO au coût unitaire le plus bas
- Hypothèses : prix publics − remise 15 %, 24 runs/jour, auto-termination 10 min
- Avoidance revendiquée : baseline A (10 000 €) − B (5 000 €), à valider à M+3
- Métriques de suivi : coût par To, Pipeline Jobs Waste, fraîcheur p95
- Revue : M+3 (estimé vs réel, CPI) ; réouvrir si fraîcheur < 15 min exigée
```

### Les chiffres du modèle
- Coût unitaire A = 10 000 ÷ 160 = **62,5 €/To** ; B = 5 000 ÷ 160 = **31,25 €/To**.
- Avoidance revendiquée = 10 000 − 5 000 = **5 000 €/mois** (baseline documentée avant la décision).
- Revue à M+3 : volume réel 175 To, coût 5 600 € → 32 €/To ; écart au centre (5 000 − 5 600) ÷ 5 000 = −12 %, CPI ≈ 0,87 ; avoidance recalculée contre une baseline A ajustée au volume réel (62,5 × 175 = 10 937,5 €) → 10 937,5 − 5 600 ≈ **5 338 €/mois**.
- Si le métier exige une fraîcheur < 15 min, B ne respecte plus l'exigence : la décision est **rouverte**, pas défendue au nom du coût.

## Tableaux de comparaison / de décision
| Situation | Bonne décision |
|---|---|
| Config la moins chère viole le SLA | La rejeter ; prendre la moins chère qui respecte le SLA |
| Feature plus chère qui rapporte plus | La garder, documenter la hausse du coût unitaire |
| Coût par client au-dessus du seuil | Revue, puis arbitrage (optimiser, accepter, revoir le prix) |
| Nouveau client à marge marginale positive | L'accepter, même si le coût moyen est élevé |
| Classement des équipes demandé | Unit metrics normalisées + tendance, pas total |
| Avoidance à reporter | Baseline avant action, validation après coup, ligne séparée |

| Facture qui baisse ? | Catégorie |
|---|---|
| Oui, après une action directe | Run rate reduction |
| Non, dépense future évitée | Cost avoidance |
| Fin de période sous budget | Savings (sens strict) |

## Pièges d'examen
- Pas de sacrifice d'un **SLA** pour une économie ; la bonne réponse maximise la valeur, pas la baisse brute.
- La config la plus rapide n'est pas la bonne si personne n'a demandé cette vitesse.
- Un diff de PR corrigé avant merge est de l'**avoidance**, pas une réduction du run rate.
- Additionner savings et avoidance dans un seul chiffre sans le dire.
- Créditer une avoidance sans baseline documentée **avant** l'action = Crawl.
- Leaderboard sur la dépense totale = mauvaise idée ; comparer des unit metrics et des tendances.
- Attendre des données parfaites avant toute comparaison interne : on commence avec des KPIs définis et on améliore la couverture et la qualité des données dans le temps (mesure de succès de *KPIs & Benchmarking*).
- Décider d'ajouter un client sur le coût moyen au lieu du coût marginal.
- Expérience coût/perf qui change plusieurs variables à la fois : conclusion impossible.

## Questions flash
1. Règle de choix d'une expérience coût vs performance ?
<details><summary>Réponse</summary>

La configuration la moins chère qui respecte le SLA/SLO.
</details>

2. X 120 min/40 $, Y 60 min/50 $, Z 30 min/90 $, exigence 90 min : choix ?
<details><summary>Réponse</summary>

Y.
</details>

3. Définition de la cost avoidance ?
<details><summary>Réponse</summary>

Une dépense future évitée ; elle ne réduit pas le run rate existant.
</details>

4. Rightsizing d'un cluster de 20 k€ à 14 k€/mois : catégorie et montant ?
<details><summary>Réponse</summary>

Run rate reduction (souvent appelée savings) de 6 k€/mois.
</details>

5. Sens strict de *savings* dans la terminologie FinOps ?
<details><summary>Réponse</summary>

Dépense inférieure au budget fixé par la Finance.
</details>

6. Ce qui distingue Walk et Run pour l'avoidance ?
<details><summary>Réponse</summary>

Walk : baseline et contrefactuel documentés avant de créditer ; Run : baselines validées contre les résultats après l'action.
</details>

7. Équipe A 120 k€ pour 4 000 clients, B 40 k€ pour 1 000 : laquelle est la plus efficace ?
<details><summary>Réponse</summary>

A : 30 €/client contre 40 €/client.
</details>

8. Quatre conditions d'un benchmarking interne réussi ?
<details><summary>Réponse</summary>

KPIs clairement définis, objectifs transparents, données exactes, leadership qui soutient.
</details>

9. Revenu marginal 300 €, coût marginal 120 €, coût moyen 140 € : accepter le client ?
<details><summary>Réponse</summary>

Oui : la marge marginale est positive (+180 €).
</details>

10. Que doit contenir un decision record coût ?
<details><summary>Réponse</summary>

Contexte, options avec fourchette et confiance, coût unitaire, perf et risques, décision, hypothèses, avoidance et sa baseline, métriques de suivi, date de revue et conditions de réouverture.
</details>

## Sources
- https://www.finops.org/framework/capabilities/unit-economics/ — cibles par scope, séparer avoidance, savings et cost reduction, décisions build vs buy, anomaly-detected avoidance
- https://www.finops.org/framework/capabilities/kpis-benchmarking/ — avoidance « not a reduction from the existing run rate », maturité des baselines, gamification et incitations, conditions, benchmarking externe
- https://www.finops.org/assets/terminology/ — savings (sous le budget), run rate reduction, avoidance
- https://www.finops.org/framework/capabilities/planning-estimating/ — CPI, estimé vs réel
- https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/cost-model — scénarios, SLO et coût

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
