# Plan certifications 2027 — 6 certifs en 12 mois

Rythme : 5–7 h/semaine (1 h en semaine + un bloc de 2–3 h le week-end).
Démarrage : lundi 4 janvier 2027. Réserve chaque examen **le jour 1** de son bloc.

## Calendrier

| # | Certification | Dossier | Préparation | Examen cible | Statut |
|---|---|---|---|---|---|
| 1 | Databricks Data Engineer Associate | [01-databricks-de-associate](01-databricks-de-associate/) | 4 → 29 janv. | **ven. 29 janv.** | ☐ |
| 2 | Databricks Data Engineer Professional | [02-databricks-de-professional](02-databricks-de-professional/) | 1 févr. → 23 avr. | **ven. 23 avr.** | ☐ |
| 3 | FinOps Certified Practitioner (FOCP) | [03-finops-practitioner](03-finops-practitioner/) | 26 avr. → 14 mai | **ven. 14 mai** | ☐ |
| 4 | AZ-104 Azure Administrator | [04-az-104](04-az-104/) | 17 mai → 30 juil. | **ven. 30 juil.** | ☐ |
| 5 | AZ-305 Solutions Architect Expert | [05-az-305](05-az-305/) | 2 août → 8 oct. | **ven. 8 oct.** | ☐ |
| 6 | FinOps Certified Engineer (FCE) | [06-finops-engineer](06-finops-engineer/) | 11 oct. → 5 nov. | **ven. 5 nov.** | ☐ |
| — | Tampon (repassage, retard, option DP-750) | — | 8 nov. → 31 déc. | — | — |

## Contenu de chaque dossier

| Fichier | Rôle |
|---|---|
| `README.md` | Fiche de l'examen (format, prix, validité) et **programme officiel** en cases à cocher, avec les pièges et les ressources |
| `todo.md` | Plan semaine par semaine : théorie ciblée, labs, examens blancs |
| `checklist-examen.md` | Logistique : réservation, J-7, J-2, jour J, après l'examen |
| `suivi.md` | Scores des examens blancs par domaine et fiche d'erreurs à relire 48 h avant |
| `topics/` | Une fiche par domaine d'examen : ce qu'il faut maîtriser, mind map, cheat codes, pièges, auto-test |

> Les mind maps sont en Mermaid. Pour les voir dans l'aperçu Markdown de VS Code, installe l'extension **Markdown Preview Mermaid Support** (`bierner.markdown-mermaid`). GitHub les affiche directement.

## La boucle (identique pour les 6)

1. **J1** : réserver la date d'examen.
2. **J2** : examen blanc à froid, scores notés par domaine dans `suivi.md`.
3. **Ensuite, règle du 70/30** : 70 % examens blancs, avec un lab sur chaque erreur ; 30 % théorie, uniquement sur les 2 domaines les plus faibles.
4. **J-2** : relire uniquement la fiche d'erreurs de `suivi.md`.

## Validité et renouvellements

| Certif | Validité | Renouvellement |
|---|---|---|
| Databricks Associate | 2 ans | Examen de renouvellement (Renewal Exam) ou examen complet en vigueur → ~janv. 2029 |
| Databricks Professional | 2 ans | Repasser l'examen en vigueur → ~avr. 2029 |
| FOCP / FCE | 2 ans | Examen de recertification à prix réduit (learn.finops.org) |
| AZ-104 / AZ-305 | 1 an | Évaluation en ligne **gratuite** sur Microsoft Learn, ouverte 6 mois avant l'expiration → ~juil. et ~oct. 2028 |

⚠️ Le titre *Azure Solutions Architect Expert* exige une AZ-104 **active**. Si AZ-104 expire, le titre Expert tombe aussi : renouvelle-la à temps.

## Option : DP-750 (dans le tampon de fin d'année)
*Microsoft Certified: Azure Databricks Data Engineer Associate*. Elle recoupe fortement Databricks Associate et Pro, et colle à un profil « Data Engineer Azure ». Le statut et le prix sont à vérifier sur Microsoft Learn avant de réserver.
