# To-do — DP-750 Azure Databricks Data Engineer Associate (19 juil. → 13 août 2027)

4 semaines, environ 25 h (6 à 7 h par semaine : 1 h en semaine et un bloc de 3 h le week-end). Le bloc tombe en **été** : si tu pars en vacances, garde au moins les 1 h de semaine et déplace le bloc de 3 h, mais ne touche ni à l'examen blanc du lundi 9 août ni à l'examen du vendredi 13.

## L'idée directrice : ne pas réapprendre ce que tu sais déjà
Tu sors du DE Pro (examen le 16 juillet). Une grande partie du programme DP-750 est **déjà vue** dans le DE Associate et le DE Pro, et l'identité et le monitoring Azure dans l'AZ-104. Chaque fiche de topic a une section « **Déjà vu dans DE Associate, DE Pro ou AZ-104** » qui liste les fiches détaillées concernées. Pour elles, travaille en **rappel actif** :
1. faire d'abord leurs **questions flash**, sans rien relire ;
2. relire **uniquement** la section de la fiche liée à une question ratée ;
3. reporter la question ratée dans [suivi.md](suivi.md) et la refaire à J+1, J+3 et J+7.

Ne relis jamais une fiche « Déjà vu » en entier : le temps va à l'écart propre au DP-750 (intégration Azure et vocabulaire Microsoft).

## La méthode par fiche de topic
1. lire « Le principe », « Ce qu'il faut maîtriser » et la mind map ;
2. passer la section « Déjà vu » en rappel actif (voir plus haut) ;
3. faire le lab ;
4. faire les questions d'entraînement **avant** de relire, et reporter les erreurs dans la fiche d'erreurs de [suivi.md](suivi.md) ;
5. lire les **fiches détaillées** listées dans la fiche de topic (en priorité celles des sujets ratés) et faire leurs **questions flash** ;
6. **répétition espacée** : refaire les questions flash ratées à **J+1, J+3 et J+7** (noter les dates dans [suivi.md](suivi.md)).

Les labs utilisent le **workspace Azure Databricks Premium** du DE Pro, plus quelques ressources Azure (Key Vault, Event Hubs, Data Factory, Log Analytics). Supprime-les à la fin de chaque lab.

## S1 — 19 → 25 juil. : diagnostic, topics 01 et 02 (~7 h)
- [ ] **Réserver l'examen le ven. 13 août** chez Pearson VUE, avec ton compte Microsoft **personnel** → [checklist-examen.md](checklist-examen.md)
- [ ] Lire le [guide d'étude](https://aka.ms/DP750-StudyGuide) : la liste des compétences est-elle toujours celle du 14 janv. 2027 ?
- [ ] **Practice assessment Microsoft à froid** (http://aka.ms/DP750-PA), sans rien relire → score par domaine dans [suivi.md](suivi.md)
- [ ] **Diagnostic** : les questions d'entraînement des 6 fiches de topic, sans rien lire → score par topic dans [suivi.md](suivi.md)
- [ ] Classer les topics du plus faible au plus fort ; si un topic est déjà au-dessus de 80 %, réduis-le à ses questions ratées
- [ ] Vérifier l'alerte de budget Azure sur l'abonnement des labs
- [ ] [Fiche 01 — Environnement, compute et objets UC](topics/01-environnement-compute-uc.md) : « Déjà vu » en rappel actif, lab, questions d'entraînement, fiches détaillées + questions flash
- [ ] [Fiche 02 — Sécurité et gouvernance](topics/02-securite-gouvernance.md) : « Déjà vu » en rappel actif, lab (Key Vault, service principal, managed identity), questions d'entraînement, fiches détaillées + questions flash

## S2 — 26 juil. → 1er août : topics 03 et 04 (~6 h)
- [ ] [Fiche 03 — Modélisation et ingestion](topics/03-modelisation-ingestion.md) : « Déjà vu » en rappel actif, lab (Event Hubs, Azure Data Factory), questions d'entraînement, fiches détaillées + questions flash
- [ ] [Fiche 04 — Transformation et qualité](topics/04-transformation-qualite.md) : « Déjà vu » en rappel actif, lab, questions d'entraînement, fiches détaillées + questions flash
- [ ] Répétition J+1 / J+3 / J+7 des questions flash ratées en S1

## S3 — 2 → 8 août : topics 05 et 06 (~7 h)
- [ ] [Fiche 05 — Pipelines, jobs et CI/CD](topics/05-pipelines-jobs-cicd.md) : « Déjà vu » en rappel actif, lab, questions d'entraînement, fiches détaillées + questions flash
- [ ] [Fiche 06 — Supervision et optimisation](topics/06-supervision-optimisation.md) : « Déjà vu » en rappel actif, questions d'entraînement, fiches détaillées + questions flash
- [ ] **Lab Azure Monitor / Log Analytics** : envoyer les logs du workspace vers Log Analytics, écrire une requête KQL, créer une alerte Azure Monitor avec un groupe d'actions, puis tout supprimer
- [ ] Refaire les questions ratées au diagnostic de S1
- [ ] Répétition J+1 / J+3 / J+7 des questions flash ratées en S2

## S4 — 9 → 13 août : examen blanc et finition (~5 h)
- [ ] **Lun. 9 : [examen blanc](examen-blanc.md) en conditions réelles** (120 min, sans aide) → score par domaine dans [suivi.md](suivi.md)
- [ ] Relire les explications des questions ratées ; reporter chaque erreur dans la fiche d'erreurs
- [ ] Refaire les questions flash ratées depuis le début (répétition espacée)
- [ ] Mer. 11 : relire **uniquement** la [fiche de synthèse](fiche-synthese.md) et la fiche d'erreurs de [suivi.md](suivi.md)
- [ ] Jeu. 12 : relire la [révision express](revision-express.md) (10 min), puis rien de nouveau
- [ ] Si l'examen blanc est sous 80 % : envisager de décaler la date (report gratuit jusqu'à 24 h avant)
- [ ] **Ven. 13 : examen**

## À tout moment
- [Glossaire](glossaire.md) pour un terme Microsoft ou Databricks, et la table « Vocabulaire Microsoft ↔ Databricks » du [README](README.md)
- [Stickers](stickers.md) : un post-it par topic, à relire dans les temps morts
- Les marqueurs « (à vérifier) » dans les fiches sont des points non confirmés par la doc : à tester en lab
