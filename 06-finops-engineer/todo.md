# To-do — FinOps Certified Engineer (11 oct. → 5 nov. 2027)

~20 h sur 4 semaines. Règle 70/30 : 70 % de pratique (labs, questions, calculs), 30 % de lecture. Les bases du Framework sont acquises au FOCP : on les révise, on ne les réapprend pas.

**Répétition espacée des questions flash** : chaque série de questions flash d'une fiche détaillée se refait à **J+1, J+3 et J+7** (seulement les questions ratées à J+3 et J+7) ; noter les erreurs persistantes dans la fiche d'erreurs de [suivi.md](suivi.md). En révision de dernière minute, sauter les sections « (approfondissement) ».

## S1 — 11 → 17 oct. : cadrage et diagnostic
- [ ] Lun. 11 : acheter l'examen sur learn.finops.org (noter la date : 12 mois pour réussir) ; **confirmer le prix et le nombre de tentatives** et les reporter dans le [README](README.md#fiche-examen)
- [ ] **Copier la description officielle de chaque thème** du cours dans le [README](README.md#thèmes-officiels-du-cours) ; noter tout écart avec les fiches
- [ ] Vérifier dans le cours **la version de FOCUS** enseignée (1.0 à 1.5) et corriger la fiche 01 si besoin
- [ ] Mar. 12 : **diagnostic à froid** = les Questions d'entraînement des 6 fiches, sans lire les fiches → scores dans [suivi.md](suivi.md)
- [ ] Relire la [fiche de synthèse FOCP](../03-finops-practitioner/fiche-synthese.md) (principes, domaines, capabilities, maturité)
- [ ] Fiche [01 — Coûts, données, FOCUS, allocation](topics/01-comprendre-couts-allocation.md) + son **Lab guidé** (DuckDB sur un jeu FOCUS)
- [ ] Fiches détaillées du topic 01 (7, dossier `topics/01-comprendre-couts-allocation/`) en priorité celles ratées au diagnostic + leurs **questions flash** (J+1, J+3, J+7)

## S2 — 18 → 24 oct. : optimisations
- [ ] Fiche [02 — Usage, Iron Triangle, Sustainability](topics/02-optimisation-usage.md) + Lab guidé
- [ ] Fiche [03 — Tarif et Partnerships](topics/03-optimisation-tarif.md) + **Exercice pratique** (niveaux d'engagement, laddering) : refaire les calculs à la main
- [ ] Fiches détaillées des topics 02 (10) et 03 (6), dont [Métriques de tarif](topics/03-optimisation-tarif/03-metriques.md), + leurs **questions flash** (J+1, J+3, J+7) ; questions flash du topic 01 à J+7
- [ ] Refaire de tête les formules : coverage, utilization, ESR officiel (base `ContractedCost`) vs taux d'économie total (base `ListCost`), break-even, point de bascule
- [ ] Fiche d'erreurs à jour dans [suivi.md](suivi.md)

## S3 — 25 → 31 oct. : décision et automatisation
- [ ] Fiche [04 — Valeur, estimation, prévision](topics/04-valeur-prevision.md) + Lab guidé (SQL unit economics)
- [ ] Fiche [05 — Automatisation et gouvernance](topics/05-automatisation-gouvernance.md) + Lab guidé (policy de tag, budget avec action group)
- [ ] Fiche [06 — Azure et Databricks](topics/06-azure-databricks-finops.md) : lire les **pièges de transposition** (hors examen, mais utile pour ne pas répondre avec un nom de produit)
- [ ] Fiches détaillées des topics 04 (6), 05 (8) et, en lecture rapide, 06 (8) + leurs **questions flash** (J+1, J+3, J+7) ; questions flash ratées des topics 02 et 03 à J+7
- [ ] Repasser les questions des fiches ratées au diagnostic

## S4 — 1 → 5 nov. : finition
- [ ] **Lun. 1 (J-4) : [examen blanc](examen-blanc.md)** en conditions réelles (50 Q, 60 min, sans notes) → score par thème dans [suivi.md](suivi.md) ; visé ≥ 43/50
- [ ] Mar. 2 : revoir chaque erreur de l'examen blanc dans la fiche concernée (et sa fiche détaillée) ; compléter la fiche d'erreurs ; questions flash ratées des topics 04 et 05 à J+7
- [ ] **Mer. 3 (J-2)** : [fiche de synthèse](fiche-synthese.md) (principes en une page, carte des chiffres) + fiche d'erreurs uniquement → [checklist-examen.md](checklist-examen.md)
- [ ] Jeu. 4 : repos, relecture légère du [glossaire](glossaire.md)
- [ ] **Ven. 5 : examen** 🎯 dernière certification du plan
