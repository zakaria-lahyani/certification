# To-do — Databricks DE Professional (1 févr. → 23 avr. 2027)

12 semaines, environ 6 h par semaine. Chaque fiche topic contient un **lab guidé** (60 à 90 min), **8 à 12 questions d'entraînement** (en anglais, comme l'examen) et un auto-test. La méthode par fiche :
1. lire « Le principe », « Ce qu'il faut maîtriser » et la mind map ;
2. faire le lab ;
3. faire les questions **avant** de relire, et reporter les erreurs dans [suivi.md](suivi.md) ;
4. lire les **fiches détaillées** du topic (en priorité celles des sujets ratés) et faire leurs **questions flash** ;
5. **répétition espacée** : refaire les questions flash ratées à **J+1, J+3 et J+7** (noter les dates dans [suivi.md](suivi.md)).

La fiche de topic commence par « Le principe » et ses « Chiffres à connaître » ; dans les fiches détaillées, les sections « (approfondissement) » se sautent en révision de dernière minute.

Un **workspace payant** (Azure Databricks Premium) est nécessaire pour une partie des labs : ABAC, Clean Rooms, Lakeflow Connect, Federation, tables système, cache disque. Free Edition suffit pour le reste.

## S1 — 1 → 7 févr. : diagnostic
- [ ] **Réserver l'examen le 23 avr.** (Webassessor)
- [ ] Workspace Azure Databricks Premium + alerte de budget Azure
- [ ] Lire le [guide officiel](guide-officiel-oct-2026.pdf) et faire ses 10 questions types
- [ ] **Diagnostic à froid** : les questions d'entraînement des 9 fiches sans rien lire (~90 questions, 2 à 3 sessions) → scores par section dans [suivi.md](suivi.md)
- [ ] Classer les sections de la plus faible à la plus forte et ajuster l'ordre des semaines suivantes

## S2 — 8 → 14 févr. : code et projet (S1 — 23 %, partie 1)
- [ ] [Fiche 01 — Code Python & SQL](topics/01-code-python-sql.md) : lecture complète
- [ ] Lab étapes 1 à 3 (pipeline Auto Loader + AUTO CDC SCD2 + MV, évolution du schéma, événements hors ordre)
- [ ] [Fiches détaillées 01](topics/01-code-python-sql/) 1 à 5 (bundles, dépendances, UDF, pipelines, choix moteur) + leurs questions flash

## S3 — 15 → 21 févr. : streaming et tests (S1 — partie 2)
- [ ] Lab étapes 4 à 7 (foreachBatch + MERGE, test local, bundle avec un job If/else + For each lancé par la CLI)
- [ ] Questions d'entraînement de la fiche 01 → erreurs dans `suivi.md`
- [ ] [Fiches détaillées 01](topics/01-code-python-sql/) 6 à 9 (jobs, compute, tests, streaming avec état) + leurs questions flash ; répétition J+1 / J+3 / J+7 des flash ratées en S2

## S4 — 22 → 28 févr. : coût et performance (S5 — 15 %)
- [ ] [Fiche 05 — Cost & Performance](topics/05-cost-performance.md) : lecture + lab (partitionné vs ZORDER vs liquid, deletion vectors, CDF, query profile)
- [ ] Questions d'entraînement
- [ ] [Fiches détaillées 05](topics/05-cost-performance/) (7) + questions flash ; répétition J+1 / J+3 / J+7

## S5 — 1 → 7 mars : ingestion et partage (S2 — 12 %)
- [ ] [Fiche 02 — Ingestion & Acquisition](topics/02-ingestion-acquisition.md) : lecture + lab (Free Edition, puis étapes payantes : OpenSharing, Federation, Lakeflow Connect, Clean Rooms)
- [ ] Questions d'entraînement
- [ ] [Fiches détaillées 02](topics/02-ingestion-acquisition/) (7) + questions flash ; répétition J+1 / J+3 / J+7

## S6 — 8 → 14 mars : manipulation (S3 — 12 %)
- [ ] [Fiche 03 — Data Manipulation](topics/03-data-manipulation.md) : lecture + lab (fenêtres, VARIANT, fonctions IA, quarantaine)
- [ ] Questions d'entraînement
- [ ] [Fiches détaillées 03](topics/03-data-manipulation/) (6) + questions flash ; répétition J+1 / J+3 / J+7
- [ ] Refaire les questions ratées au diagnostic pour S1, S2, S3 et S5

## S7 — 15 → 21 mars : monitoring (S4 — 10 %)
- [ ] [Fiche 04 — Monitoring & Alerting](topics/04-monitoring-alerting.md) : lecture + lab (event log, alerte + If/else, health rule, CLI/SDK, tables système)
- [ ] Questions d'entraînement
- [ ] [Fiches détaillées 04](topics/04-monitoring-alerting/) (5) + questions flash, plus la partie « qualité d'un agent » de [03 — Fonctions IA](topics/03-data-manipulation/05-fonctions-ia.md) (objectif S4.4) ; répétition J+1 / J+3 / J+7

## S8 — 22 → 28 mars : sécurité et conformité (S6 — 8 %)
- [ ] [Fiche 06 — Security & Compliance](topics/06-security-compliance.md) : lecture + lab (ACL, ABAC, pseudonymisation, purge RGPD)
- [ ] Questions d'entraînement
- [ ] [Fiches détaillées 06](topics/06-security-compliance/) (6) + questions flash ; répétition J+1 / J+3 / J+7

## S9 — 29 mars → 4 avr. : debug et déploiement (S8 — 10 %)
- [ ] [Fiche 08 — Debugging & Deploying](topics/08-debugging-deploying.md) : lecture + lab (bundle avec wheel, repair avec surcharge, generate + bind, `repos update`)
- [ ] Questions d'entraînement
- [ ] [Fiches détaillées 08](topics/08-debugging-deploying/) (5) + questions flash ; répétition J+1 / J+3 / J+7

## S10 — 5 → 11 avr. : gouvernance (S7 — 5 %) + modélisation (S9 — 5 %)
- [ ] [Fiche 07 — Governance](topics/07-governance.md) : lecture + lab (tags, commentaires, héritage)
- [ ] [Fiche 09 — Data Modeling](topics/09-data-modeling.md) : lecture + lab (étoile, IDENTITY, RELY, MV, metric view)
- [ ] Questions d'entraînement des deux fiches
- [ ] [Fiches détaillées 07](topics/07-governance/) (6) et [09](topics/09-data-modeling/) (7) + questions flash ; répétition J+1 / J+3 / J+7

## S11 — 12 → 18 avr. : examen blanc
- [ ] **Lun. 12 : [examen blanc](examen-blanc.md) en conditions réelles** (60 questions, 120 min, sans aide) → barème par section dans `suivi.md`
- [ ] Relire les explications des questions ratées
- [ ] Refaire le lab des 2 sections les plus faibles

## S12 — 19 → 23 avr. : finition
- [ ] Refaire toutes les questions d'entraînement et les questions flash ratées depuis le début (fiche d'erreurs)
- [ ] Mer. 21 : relire **uniquement** la [fiche de synthèse](fiche-synthese.md) (principes, carte des chiffres, retraits et renommages) + la fiche d'erreurs → [checklist-examen.md](checklist-examen.md)
- [ ] Si l'examen blanc est sous 80 % (objectif de l'[examen blanc](examen-blanc.md) et de la [checklist](checklist-examen.md)) : décaler la date (chaque tentative coûte 200 USD)
- [ ] **Ven. 23 : examen**

## À tout moment
- [Glossaire](glossaire.md) pour un terme propre au Pro (et le [glossaire Associate](../01-databricks-de-associate/glossaire.md) pour les bases)
- Les marqueurs « (à vérifier) » dans les fiches sont des points non confirmés par la doc : à tester en lab
