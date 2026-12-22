# FinOps Certified Engineer (FCE)

**Examen cible : vendredi 12 novembre 2027** · Préparation : 4 semaines (18 oct. → 12 nov.) · ~30 h (~7,5 h par semaine)

7e et dernière certification du plan, juste après l'AZ-305 (15 oct.) : elle réutilise le FOCP (février), l'AZ-104, l'AZ-305 et Databricks (DE Associate, DE Pro, DP-750).

## Fiche examen

| | |
|---|---|
| Questions | 50 QCM |
| Durée | ~60 min |
| Score de réussite | 75 % |
| Surveillance | **Non surveillé**, en ligne |
| Tentatives | 12 mois pour réussir à partir de l'achat ; nombre de tentatives **à confirmer à l'inscription** (le « 3 tentatives » figure sur la page FOCP, pas sur celle du FCE) |
| Prix | **À confirmer à l'inscription** : 325 USD l'examen seul et ~500 USD cours + examen selon des sources secondaires (Flexera, DevOpsCube), non confirmés sur learn.finops.org |
| Prérequis | Aucun formel ; FOCP non obligatoire mais acquis dans ce plan (19 févr. 2027) |
| Niveau | Intermédiaire, technique ; **neutre vis-à-vis des fournisseurs** (multi-cloud) |
| Validité | 24 mois (extrait de la page learn.finops.org), soit une échéance vers nov. 2029 ; examen de recertification séparé (source secondaire) |

Sources (vérifiées le 22 déc. 2026) : la page officielle de l'[examen FCE](https://learn.finops.org/finops-certified-engineer-certification-exam) (12 mois pour réussir, non surveillé, validité 24 mois) et la page [contenu du cours](https://learn.finops.org/finops-certified-engineer-course-materials) pour les thèmes. learn.finops.org bloque les accès automatisés et finops.org n'a pas de page FCE avec prix ou tentatives : ces informations viennent des extraits de recherche. Le prix vient de sources secondaires ([Flexera](https://www.flexera.com/blog/finops/finops-certifications/)) ; le nombre de questions et la durée aussi (à confirmer à l'inscription). Guide tiers : [FinOps Weekly](https://finopsweekly.com/blog/finops-certified-engineer-fce-complete-certification-guide/).

### Thèmes officiels du cours
Introduction · **Cloud Journey for Organizations** · **Data** · **FOCUS** · **Sustainability** · **Partnerships** · **The Iron Triangle** · **Optimizations** · **Automation** · **Data-Driven Decision Making** · Conclusion (+ préparation à l'examen, optionnelle).
Aucune pondération n'est publiée. **Première tâche après l'achat : copier ici la description de chaque thème** depuis le cours.

| Thème officiel | Fiche |
|---|---|
| Cloud Journey for Organizations, Data, FOCUS | [01](topics/01-comprendre-couts-allocation.md) |
| The Iron Triangle, Optimizations (usage), Sustainability | [02](topics/02-optimisation-usage.md) |
| Optimizations (tarif), Partnerships | [03](topics/03-optimisation-tarif.md) |
| Data-Driven Decision Making | [04](topics/04-valeur-prevision.md) |
| Automation | [05](topics/05-automatisation-gouvernance.md) |
| Tous, appliqués à Azure et Databricks (hors examen) | [06](topics/06-azure-databricks-finops.md) |

## Programme de travail — ce que je dois préparer

> Base de travail construite à partir du Framework et des thèmes officiels ci-dessus (le FinOps vu par l'ingénieur qui conçoit et opère l'infrastructure).

### Rappel FOCP (à revalider, pas à réapprendre)
- [ ] Principes, personas, phases, maturité, 4 domaines : relire la fiche du [FOCP](../03-finops-practitioner/README.md). Le FOCP date de février, 8 mois plus tôt : rappel planifié en S1 du [todo](todo.md)

### Comprendre les coûts (vue ingénieur)
- [ ] Les leviers de coût du cloud : compute, stockage, **transfert de données et egress**, licences, services managés
- [ ] Lire une facture et un export de coûts ; colonnes **FOCUS** (BilledCost, EffectiveCost, ListCost, ChargeCategory…)
- [ ] Allocation : stratégie de tags, tags obligatoires appliqués par la politique (Azure Policy *deny / modify*), coûts partagés
- [ ] Détection d'anomalies : seuils, budgets, alertes automatiques

### Optimiser l'usage
- [ ] Redimensionnement (VM, bases, clusters) à partir des métriques réelles
- [ ] Planification (éteindre le dev la nuit), autoscaling, scale-to-zero
- [ ] Ressources orphelines : disques, IP publiques, snapshots
- [ ] Stockage : tiers, cycle de vie, compression, formats (Parquet / Delta)
- [ ] Architecture : serverless vs provisionné ; managé vs IaaS ; placement des charges ; limiter l'egress

### Optimiser le tarif
- [ ] Réservations vs savings plans vs spot : engagement, flexibilité, risque
- [ ] Couverture vs utilisation ; ESR (engagements seuls, base `ContractedCost`) vs taux d'économie total (base `ListCost`) ; amortissement
- [ ] Hybrid Benefit et licences BYOL

### Thèmes officiels ajoutés (absents de la première version)
- [ ] **The Iron Triangle** : arbitrer coût, vitesse et qualité ; seuils de valeur pour décider
- [ ] **Sustainability** : empreinte carbone du cloud, outils des fournisseurs, déplacement dans le temps ou entre régions, lien entre gaspillage et émissions
- [ ] **Partnerships** : travailler avec les fournisseurs cloud (équipes de compte, support, programmes), les éditeurs d'outils, les MSP, et en interne avec Procurement et Finance

### Valeur et pilotage
- [ ] Unit economics (coût par pipeline, par To traité, par client) et KPIs d'ingénierie
- [ ] Estimation de coût **avant** le déploiement (shift-left, calculateur, revue d'architecture)
- [ ] Prévision basée sur l'usage

### Automatisation
- [ ] FinOps as code : politiques (Azure Policy, cluster policies Databricks), budgets en IaC (Bicep), garde-fous en CI/CD
- [ ] Remédiation automatique (arrêt, redimensionnement, nettoyage)

### Tes acquis à réinvestir (Azure + Databricks : AZ-104, AZ-305, DE Pro, DP-750)
- [ ] Azure : Cost Management (exports, budgets, vues), Advisor, réservations et savings plans, Hybrid Benefit
- [ ] Databricks : `system.billing.usage` + `list_prices`, cluster policies, serverless vs classique, auto-termination, Photon, job vs all-purpose compute

## Pièges
- Comme au FOCP : la réponse attendue maximise la **valeur**, pas la baisse de coût brute.
- Engagement tarifaire **après** l'optimisation de l'usage : on ne réserve pas une ressource surdimensionnée… mais on n'attend pas une optimisation parfaite pour engager la base stable.
- Examen **neutre** : répondre avec le concept (*commitment-based discount*, *policy as code*), pas avec un nom de produit Azure ou Databricks.
- FOCUS : `EffectiveCost` pour comparer et calculer des coûts unitaires, `BilledCost` pour rapprocher la facture ; seul un achat d'engagement a un `EffectiveCost` nul.
- Automatisation : progressive (audit → deny, dry-run, délai de grâce) ; un budget alerte mais n'arrête rien.
- Savings (baisse de la facture) et cost avoidance (dépense évitée) se reportent séparément.
- Non surveillé ne veut pas dire facile : 75 % de barre, 1 min par question.

## Ressources
- https://learn.finops.org (page de l'examen FCE + cours)
- https://www.finops.org/framework/capabilities/ (Usage Optimization, Rate Optimization, Architecting & Workload Placement, Allocation, Unit Economics)
- https://focus.finops.org (spécification FOCUS)
- Azure Well-Architected Framework, pilier *Cost Optimization*
- Doc Databricks : *Best practices for cost optimization*, tables système de facturation

## Fiches par topic

Chaque fiche a été vérifiée en décembre 2026 sur le FinOps Framework (finops.org), la spécification FOCUS v1.5 et les docs des fournisseurs. Le contenu du cours officiel n'étant pas accessible, les points non confirmés sont marqués « (à vérifier) ». Chaque fiche contient : ce qu'il faut maîtriser, une mind map, des cheat codes, les pièges d'examen, un **Lab guidé** (ou un **Exercice pratique** chiffré pour la fiche 03), 10 à 15 questions d’entraînement en anglais corrigées en français, un auto-test et les sources.

**Fiches détaillées par sujet** : chaque branche de mind map a sa propre fiche, dans le sous-dossier du même nom (ex. `topics/03-optimisation-tarif/03-metriques.md`). Elle contient l'essentiel en 5 lignes, une section détaillée par sous-nœud (mise en œuvre : colonnes FOCUS, requêtes, policy as code, CI/CD, calculs chiffrés pas à pas), des tableaux de décision, les pièges, 9 à 10 questions flash et les sources. 45 fiches au total. Les liens sont en tête de chaque fiche de topic, section « Fiches détaillées par sujet ». Usage conseillé : lire la fiche de topic, puis la fiche détaillée de chaque sujet raté au diagnostic ou à l'examen blanc.

**Organisation des fiches** : chaque fiche de topic commence par « **Le principe** » (une phrase, une image, la question à se poser, un arbre de décision) ; la section « **Chiffres à connaître** » regroupe les chiffres du topic (tous réunis dans la [carte des chiffres](fiche-synthese.md#carte-des-chiffres)) ; les sections marquées « **(approfondissement)** » se sautent en révision de dernière minute.

| Topic | Fiches détaillées |
|---|---|
| [01 — Comprendre les coûts et les allouer](topics/01-comprendre-couts-allocation.md) | 7 : cloud journey, cost drivers, données de facturation, FOCUS, allocation, Kubernetes, anomalies |
| [02 — Optimiser l'usage](topics/02-optimisation-usage.md) | 10 : Iron Triangle, rightsizing, allumer si utile, gaspillage, stockage, architecture, Kubernetes, IA et GenAI, priorisation, sustainability |
| [03 — Optimiser le tarif](topics/03-optimisation-tarif.md) | 6 : leviers, application des remises, métriques (coverage, utilisation, ESR), portefeuille, règles, partnerships |
| [04 — Valeur, estimation et prévision](topics/04-valeur-prevision.md) | 6 : unit economics, KPIs ingénierie, shift left, prévision, budgets et dashboards, décider |
| [05 — Automatisation et gouvernance (FinOps as code)](topics/05-automatisation-gouvernance.md) | 8 : quoi automatiser, maturité, policy as code, guardrail ou gate, CI/CD, remédiation, outillage, mesure |
| [06 — FinOps appliqué à Azure et Databricks](topics/06-azure-databricks-finops.md) | 8 : Cost Management, engagements Azure, gouvernance, durabilité, tables système, modèle de coût, leviers, outils |

## Révision et entraînement
- [Examen blanc](examen-blanc.md) : 50 questions neutres, réparties sur les thèmes officiels, dont 9 calculs et 4 « Choose two » ; à passer le lun. 8 nov. (J-4).
- [Fiche de synthèse](fiche-synthese.md) : le condensé à relire à J-2 (principes en une page, réflexes, FOCUS, formules, calculs types, carte des chiffres, retraits et renommages).
- [Révision express J-1](revision-express.md) : une page à relire la veille
- [Stickers](stickers.md) : un post-it par topic, ce qu'il faut apprendre et ne pas oublier
- [Glossaire](glossaire.md) : les termes techniques du FCE ; les bases sont dans le [glossaire FOCP](../03-finops-practitioner/glossaire.md).
- [Suivi](suivi.md) : diagnostic par fiche, score par thème, fiche d'erreurs.
