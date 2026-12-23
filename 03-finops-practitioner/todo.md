# To-do — FinOps Certified Practitioner (1er → 19 févr. 2027)

> 3 semaines, ~23 h (volume planifié dans le [calendrier](../calendrier.md)) : ~8 h en S1 et en S2 (1 h en semaine + un bloc de 3 h le week-end), ~5 h en S3 (pas de week-end avant l'examen du vendredi). Aucun jour férié dans ce bloc. Chaque [fiche topic](README.md#fiches-par-topic) se travaille dans cet ordre : **Ce qu'il faut maîtriser → Exercice pratique → Questions d'entraînement → Auto-test**.
> **Ce que tu sais déjà** : tu sors de Databricks DE Associate (clusters, jobs, SQL warehouses) et tu travailles sur Azure au quotidien. Ça aide pour les exemples (Azure, Databricks) des exercices, mais l'examen est **agnostique** : réponds avec le vocabulaire du framework, pas avec celui d'Azure. Aucun prérequis AZ-104 ni DE Pro.
> L'[examen blanc](examen-blanc.md) (50 Q) est gardé **intact** pour le lun. 15 févr. : ne pas le lire avant.
> **Répétition espacée** des questions flash des fiches détaillées : refaire les questions ratées à **J+1, J+3 et J+7** après la première lecture de la fiche (noter les dates dans la fiche d'erreurs de [suivi.md](suivi.md)). Sections « (approfondissement) » à sauter en cas de manque de temps.

## S1 — 1er → 7 févr. : le framework (fiches 01 et 02)
- [ ] **Lun. 1er** : acheter l'examen (ou cours + examen) sur learn.finops.org, noter la date d'achat → [checklist](checklist-examen.md)
- [ ] **Lun. 1er** : **copier la liste officielle des objectifs** dans le [README](README.md) et la comparer au programme (ajuster si un thème manque)
- [ ] **Mar. 2 : diagnostic à froid** : faire les **Questions d'entraînement** des 6 fiches sans rien lire (~70 Q, 75 min). Score par fiche → [suivi.md](suivi.md)
- [ ] [Fiche 01 · Principes, scopes, personas](topics/01-principes-scopes-personas.md) : 6 principes **mot pour mot**, définition, table « qui possède quoi », exercice ShopNova
- [ ] [Fiche 02 · Phases et maturité](topics/02-phases-maturite.md) : tableau « quelle phase ? », chiffres Crawl/Walk/Run, exercice DataNova
- [ ] Recopier de mémoire les **22 capabilities** par domaine (4-5-5-8) jusqu'à zéro erreur
- [ ] Fiches détaillées des topics 01 (7) et 02 (7), liens en tête de chaque topic : lire « L'essentiel en 5 lignes » puis faire les **questions flash** de chaque fiche ; répétition J+1, J+3, J+7 des questions ratées
- [ ] Lire la table [Retraits et renommages](fiche-synthese.md#retraits-et-renommages) de la fiche de synthèse (anciens → nouveaux noms, capabilities retirées)

## S2 — 8 → 14 févr. : les domaines (fiches 03 à 06)
> Commencer par les 2 fiches les plus faibles au diagnostic.
- [ ] [Fiche 03 · Understand Usage & Cost](topics/03-understand-usage-cost.md) : billed vs amorti, répartition des coûts partagés, exercice de la facture (45 min)
- [ ] [Fiche 04 · Quantify Business Value](topics/04-quantify-business-value.md) : formules d'écart, savings vs avoidance, exercice unit cost (45 min)
- [ ] [Fiche 05 · Optimize Usage & Cost](topics/05-optimize-usage-cost.md) : coverage, utilization, ESR, break-even, exercice de la flotte (45 min)
- [ ] [Fiche 06 · Manage the FinOps Practice](topics/06-manage-finops-practice.md) : meilleure première étape, showback/chargeback, exercice de la pratique à construire (45 min)
- [ ] Lire l'introduction de FOCUS (focus.finops.org) et les colonnes de coût (ListCost, ContractedCost, BilledCost, EffectiveCost)
- [ ] Refaire les Questions d'entraînement ratées au diagnostic → erreurs dans la fiche d'erreurs ([suivi.md](suivi.md))
- [ ] Fiches détaillées des topics 03 à 06 (21 fiches) : d'abord celles des sujets ratés au diagnostic, chacune avec ses **questions flash** ; répétition J+1, J+3, J+7 des questions ratées (et J+7 des fiches 01-02 vues en S1)

## S3 — 15 → 19 févr. : examen blanc et révision
- [ ] **Lun. 15 : [examen blanc](examen-blanc.md)** en conditions réelles (50 Q, 60 min). Score par thème → [suivi.md](suivi.md). Visé : ≥ 85 % (barre à 75 %)
- [ ] Mar. 16 : relire les explications de **toutes** les questions ratées ou hésitantes, et la section « Pièges d'examen » des fiches concernées
- [ ] Mar. 16 : fiches détaillées des sujets ratés à l'examen blanc + leurs **questions flash** ; dernières répétitions J+1 / J+3 des questions flash ratées (avant J-2)
- [ ] Mar. 16 (optionnel) : un 2e examen blanc externe, par exemple les questions du cours officiel s'il a été acheté
- [ ] **Mer. 17 : J-2** : [fiche de synthèse](fiche-synthese.md) + fiche d'erreurs + [glossaire](glossaire.md). Aucun nouveau sujet
- [ ] Jeu. 18 : repos, relecture des cheat codes seulement
- [ ] **Ven. 19 : examen** → [checklist-examen.md](checklist-examen.md)

## En parallèle léger (optionnel)
- [ ] Créer l'abonnement Azure de lab pour AZ-104 et poser les alertes de budget (gain de temps pour le lun. 22 févr., démarrage d'AZ-104)
