# Plan certifications 2027 — 7 certifs en 11 mois

Profil visé : **data engineer Azure senior**, capable de concevoir une plateforme data et IA sur Azure Databricks et d'en maîtriser les coûts (Data × Cloud × FinOps).
Rythme : 7–8 h/semaine (45–75 min du lundi au vendredi + un bloc de 3 h le samedi), environ 340 h de préparation + 16 h de tampon.
**Planning jour par jour : [calendrier.md](calendrier.md)** (version agenda à importer : [calendrier.ics](calendrier.ics)).
Démarrage : lundi 4 janvier 2027. Réserve chaque examen **le jour 1** de son bloc.

## Calendrier

Les dossiers gardent leur numéro ; c'est l'ordre de passage (colonne #) qui compte.

| # | Certification | Dossier | Préparation | Examen cible | Heures | Statut |
|---|---|---|---|---|---|---|
| 1 | Databricks Data Engineer Associate | [01-databricks-de-associate](01-databricks-de-associate/) | 4 → 29 janv. (4 sem.) | **ven. 29 janv.** | ~34 h | ☐ |
| 2 | FinOps Certified Practitioner (FOCP) | [03-finops-practitioner](03-finops-practitioner/) | 1er → 19 févr. (3 sem.) | **ven. 19 févr.** | ~23 h | ☐ |
| 3 | AZ-104 Azure Administrator | [04-az-104](04-az-104/) | 22 févr. → 23 avr. (9 sem.) | **ven. 23 avr.** | ~68 h | ☐ |
| 4 | Databricks Data Engineer Professional | [02-databricks-de-professional](02-databricks-de-professional/) | 26 avr. → 16 juil. (12 sem.) | **ven. 16 juil.** | ~92 h | ☐ |
| 5 | DP-750 Azure Databricks Data Engineer Associate | [07-dp-750](07-dp-750/) | 19 juil. → 13 août (4 sem.) | **ven. 13 août** | ~31 h | ☐ |
| 6 | AZ-305 Solutions Architect Expert | [05-az-305](05-az-305/) | 16 août → 15 oct. (9 sem.) | **ven. 15 oct.** | ~61 h | ☐ |
| 7 | FinOps Certified Engineer (FCE) | [06-finops-engineer](06-finops-engineer/) | 18 oct. → 12 nov. (4 sem.) | **ven. 12 nov.** | ~30 h | ☐ |
| — | Tampon (repassage, retard) | — | 15 nov. → 31 déc. | — | — | — |

## Pourquoi cet ordre

| Certification | Ce qu'elle prouve | Pourquoi à cette place |
|---|---|---|
| DE Associate | Les bases de Databricks | Rapide, socle de DE Pro, DP-750 et FCE |
| FOCP | Le langage FinOps | L'équipe en a besoin tout de suite ; victoire rapide |
| AZ-104 | Le socle Azure (identité, réseau, stockage, supervision) | Sert ensuite à DE Pro (sécurité, déploiement), DP-750, AZ-305 et FCE |
| DE Pro | Le niveau senior sur Databricks | Placée après 4 mois de pratique Databricks et avec Azure acquis |
| DP-750 | Un badge **Microsoft** sur Azure Databricks | Juste après DE Pro : fort recoupement, seul le delta Azure reste à travailler |
| AZ-305 | Le titre d'architecte *Expert* | S'appuie sur AZ-104 et DP-750 |
| FCE | Le FinOps appliqué à Azure et Databricks | Réunit tout le reste |

Option 2028 : une certification IA générative (ex. Databricks Generative AI Engineer Associate, programme à vérifier).

## Contenu de chaque dossier

| Fichier | Rôle |
|---|---|
| `README.md` | Fiche de l'examen (format, prix, validité) et **programme officiel** en cases à cocher, avec les pièges et les ressources |
| `todo.md` | Plan semaine par semaine : théorie ciblée, labs, examens blancs |
| `checklist-examen.md` | Logistique : réservation, J-7, J-2, jour J, après l'examen |
| `suivi.md` | Scores des examens blancs par domaine et fiche d'erreurs à relire 48 h avant |
| `topics/` | Une fiche par domaine d'examen : principe, ce qu'il faut maîtriser, mind map, cheat codes, pièges, lab, auto-test ; un sous-dossier de fiches détaillées par sujet |
| `examen-blanc.md` | Examen blanc complet, à garder intact pour le lundi de la semaine d'examen |
| `fiche-synthese.md` / `glossaire.md` | Les principes en une page, la carte des chiffres, les renommages ; les termes |
| `stickers.md` | Un post-it par topic : ce qu'il faut apprendre et ne pas oublier |
| `revision-express.md` | Une page à relire la veille de l'examen |

> Les mind maps sont en Mermaid. Pour les voir dans l'aperçu Markdown de VS Code, installe l'extension **Markdown Preview Mermaid Support** (`bierner.markdown-mermaid`). GitHub les affiche directement.

## La boucle (identique pour les 7)

1. **J1** : réserver la date d'examen.
2. **J2** : examen blanc à froid, scores notés par domaine dans `suivi.md`.
3. **Ensuite, règle du 70/30** : 70 % examens blancs, avec un lab sur chaque erreur ; 30 % théorie, uniquement sur les 2 domaines les plus faibles.
4. **J-2** : relire uniquement la fiche d'erreurs de `suivi.md`.

## Validité et renouvellements

| Certif | Validité | Renouvellement |
|---|---|---|
| Databricks Associate | 2 ans | Examen de renouvellement (Renewal Exam) ou examen complet en vigueur → ~janv. 2029 |
| Databricks Professional | 2 ans | Repasser l'examen en vigueur → ~juil. 2029 |
| FOCP / FCE | 2 ans | Examen de recertification à prix réduit (learn.finops.org) → ~févr. 2029 / ~nov. 2029 |
| AZ-104 / DP-750 / AZ-305 | 1 an | Évaluation en ligne **gratuite** sur Microsoft Learn, ouverte 6 mois avant l'expiration → ~avr., ~août et ~oct. 2028 |

⚠️ Le titre *Azure Solutions Architect Expert* exige une AZ-104 **active**. AZ-104 expire la première (~avr. 2028, évaluation ouverte dès ~oct. 2027) : renouvelle-la à temps, sinon le titre Expert tombe aussi.
