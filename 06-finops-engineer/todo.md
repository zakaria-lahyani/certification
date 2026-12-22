# To-do — FinOps Certified Engineer (18 oct. → 12 nov. 2027)

~30 h sur 4 semaines (~7,5 h par semaine : 1 h en semaine + un bloc de 3 h le week-end). 7e et dernière certification du plan, juste après l'AZ-305 (15 oct.). Règle 70/30 : 70 % de pratique (labs, questions, calculs), 30 % de lecture.

> **Ce que tu sais déjà** : le Framework (FOCP, passé le 19 févr., soit **8 mois plus tôt** : un rappel est prévu en S1) ; Cost Management, budgets, Azure Policy et tags (AZ-104) ; la gouvernance et les choix d'architecture à l'échelle (AZ-305) ; le modèle de coût Databricks et les tables système (DE Pro, DP-750). On révise et on traduit en concepts neutres, on ne réapprend pas.
> **Jours fériés** : lun. 1er nov. (S3 : profiter du jour libre pour le bloc long de la semaine) et jeu. 11 nov. (S4 : veille de l'examen, journée légère).
> L'[examen blanc](examen-blanc.md) (50 Q) est gardé **intact** pour le lun. 8 nov. : ne pas le lire avant.

**Répétition espacée des questions flash** : chaque série de questions flash d'une fiche détaillée se refait à **J+1, J+3 et J+7** (seulement les questions ratées à J+3 et J+7) ; noter les erreurs persistantes dans la fiche d'erreurs de [suivi.md](suivi.md). En révision de dernière minute, sauter les sections « (approfondissement) ».

## S1 — 18 → 24 oct. : rappel FOCP, cadrage et diagnostic
- [ ] Lun. 18 : acheter l'examen sur learn.finops.org (noter la date : 12 mois pour réussir) ; **confirmer le prix et le nombre de tentatives** et les reporter dans le [README](README.md#fiche-examen)
- [ ] **Copier la description officielle de chaque thème** du cours dans le [README](README.md#thèmes-officiels-du-cours) ; noter tout écart avec les fiches
- [ ] Vérifier dans le cours **la version de FOCUS** enseignée (1.0 à 1.5) et corriger la fiche 01 si besoin
- [ ] Lun. 18 → mar. 19 : **rappel FOCP** (~2 h, le FOCP date de février) :
  - relire la [fiche de synthèse FOCP](../03-finops-practitioner/fiche-synthese.md) (principes, personas, phases, maturité, domaines, capabilities) et les [stickers FOCP](../03-finops-practitioner/stickers.md) ;
  - réciter de tête les principes et les 4 domaines ;
  - relire la fiche d'erreurs du [suivi FOCP](../03-finops-practitioner/suivi.md) ;
  - vérifier sur finops.org si le Framework a changé depuis février (domaines, capabilities) et noter les écarts.
- [ ] Mer. 20 : **diagnostic à froid** = les Questions d'entraînement des 6 fiches, sans lire les fiches → scores dans [suivi.md](suivi.md)
- [ ] Fiche [01 — Coûts, données, FOCUS, allocation](topics/01-comprendre-couts-allocation.md) + son **Lab guidé** (DuckDB sur un jeu FOCUS)
- [ ] Fiches détaillées du topic 01 (7, dossier `topics/01-comprendre-couts-allocation/`) en priorité celles ratées au diagnostic + leurs **questions flash** (J+1, J+3, J+7)

## S2 — 25 → 31 oct. : optimisations
- [ ] Fiche [02 — Usage, Iron Triangle, Sustainability](topics/02-optimisation-usage.md) + Lab guidé
- [ ] Fiche [03 — Tarif et Partnerships](topics/03-optimisation-tarif.md) + **Exercice pratique** (niveaux d'engagement, laddering) : refaire les calculs à la main
- [ ] Fiches détaillées des topics 02 (10) et 03 (6), dont [Métriques de tarif](topics/03-optimisation-tarif/03-metriques.md), + leurs **questions flash** (J+1, J+3, J+7) ; questions flash du topic 01 à J+7
- [ ] Refaire de tête les formules : coverage, utilization, ESR officiel (base `ContractedCost`) vs taux d'économie total (base `ListCost`), break-even, point de bascule
- [ ] Fiche d'erreurs à jour dans [suivi.md](suivi.md)

## S3 — 1er → 7 nov. : décision et automatisation
- [ ] Lun. 1er (férié) : bloc long pour la fiche [04 — Valeur, estimation, prévision](topics/04-valeur-prevision.md) + Lab guidé (SQL unit economics)
- [ ] Fiche [05 — Automatisation et gouvernance](topics/05-automatisation-gouvernance.md) + Lab guidé (policy de tag, budget avec action group : Azure Policy et budgets sont déjà pratiqués en AZ-104)
- [ ] Fiche [06 — Azure et Databricks](topics/06-azure-databricks-finops.md) : lire les **pièges de transposition** (hors examen, mais utile pour ne pas répondre avec un nom de produit) ; tu connais déjà les produits (AZ-104, AZ-305, DE Pro, DP-750), l'enjeu est de les ramener au concept neutre
- [ ] Fiches détaillées des topics 04 (6), 05 (8) et, en lecture rapide, 06 (8) + leurs **questions flash** (J+1, J+3, J+7) ; questions flash ratées des topics 02 et 03 à J+7
- [ ] Repasser les questions des fiches ratées au diagnostic

## S4 — 8 → 12 nov. : finition
- [ ] **Lun. 8 (J-4) : [examen blanc](examen-blanc.md)** en conditions réelles (50 Q, 60 min, sans notes) → score par thème dans [suivi.md](suivi.md) ; visé ≥ 43/50
- [ ] Mar. 9 : revoir chaque erreur de l'examen blanc dans la fiche concernée (et sa fiche détaillée) ; compléter la fiche d'erreurs ; questions flash ratées des topics 04 et 05 à J+7
- [ ] **Mer. 10 (J-2)** : [fiche de synthèse](fiche-synthese.md) (principes en une page, carte des chiffres) + fiche d'erreurs uniquement → [checklist-examen.md](checklist-examen.md)
- [ ] Jeu. 11 (J-1, férié) : repos, [révision express](revision-express.md) et relecture légère du [glossaire](glossaire.md)
- [ ] **Ven. 12 : examen** 🎯 dernière certification du plan
