# To-do — Databricks DE Associate (4 → 29 janv. 2027)

Environ 6 h par semaine. Chaque fiche topic contient un **lab guidé** (45–60 min), **10 à 12 questions d'entraînement** et un auto-test. La méthode par fiche :
1. lire « Ce qu'il faut maîtriser » et la mind map ;
2. faire le lab ;
3. faire les questions d'entraînement **avant** de relire, et reporter les erreurs dans [suivi.md](suivi.md).

Les poids entre parenthèses indiquent la part de l'examen. Adapte l'ordre des semaines 2 et 3 à ton examen blanc à froid.

## Semaine 1 — 4 → 10 janv. : diagnostic + plateforme (6 %) + ingestion (21 %)
- [ ] Créer un compte Webassessor et **réserver l'examen le 29 janv.**
- [ ] Créer l'espace de lab : Free Edition (suffit pour presque tous les labs) ou Azure Databricks Premium (external locations, ABAC, Lakeflow Connect) avec une alerte de budget
- [ ] Lire le guide officiel ([PDF](guide-officiel-aout-2026.pdf)) et faire ses 10 questions types
- [ ] **Diagnostic à froid** : les questions d'entraînement des 7 fiches sans rien lire (~70 questions, 2 sessions) → scores par section dans [suivi.md](suivi.md)
- [ ] [Fiche 01 — Plateforme](topics/01-platform.md) : lecture + lab (parties A à C)
- [ ] [Fiche 02 — Ingestion](topics/02-ingestion-loading.md) : lecture + lab (étapes 1 à 9)
- [ ] Fiche d'erreurs à jour

## Semaine 2 — 11 → 17 janv. : transformation (22 %) + Lakeflow Jobs (16 %)
- [ ] [Fiche 03 — Transformation](topics/03-transformation-modeling.md) : lecture + lab (10 étapes)
- [ ] [Fiche 04 — Lakeflow Jobs](topics/04-lakeflow-jobs.md) : lecture + lab (If/else, For each, retry, repair, triggers)
- [ ] Refaire les questions ratées au diagnostic de ces deux sections
- [ ] Fiche d'erreurs à jour

## Semaine 3 — 18 → 24 janv. : gouvernance (15 %) + CI/CD (10 %) + troubleshooting (10 %)
- [ ] [Fiche 07 — Gouvernance](topics/07-governance-security.md) : lecture + lab (GRANT/REVOKE, SET/UNSET MANAGED, filtre, masque, ABAC)
- [ ] [Fiche 05 — CI/CD](topics/05-cicd.md) : lecture + lab (bundle dev/prod, `BUNDLE_VAR_`, Git folder)
- [ ] [Fiche 06 — Troubleshooting](topics/06-troubleshooting-optimization.md) : lecture + lab (skew + salting, liquid clustering, conflit `%pip`, statuts de job)
- [ ] Fiche d'erreurs à jour

## Semaine 4 — 25 → 29 janv. : examen blanc et finition
- [ ] **Lun. 25 : [examen blanc](examen-blanc.md) en conditions réelles** (45 questions, 90 min, sans aide) → barème par section dans `suivi.md`
- [ ] Mar. 26 : relire les explications des questions ratées et refaire le lab de la section la plus faible
- [ ] Mer. 27 : relire **uniquement** la [fiche de synthèse](fiche-synthese.md) + la fiche d'erreurs → [checklist-examen.md](checklist-examen.md)
- [ ] Si l'examen blanc est sous 75 % : envisager de décaler la date (report possible sur Webassessor)
- [ ] **Ven. 29 : examen**

## À tout moment
- [Glossaire](glossaire.md) pour un terme ou un ancien nom
- Les marqueurs « (à vérifier) » dans les fiches sont des points non confirmés par la doc : à tester en lab
