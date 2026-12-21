# Licensing & SaaS — FinOps Certified Practitioner
> Fiche détaillée du sujet « Licensing and SaaS » de la mind map de [05 — Optimize Usage & Cost](../05-optimize-usage-cost.md). Domaine officiel : **Optimize Usage & Cost** (capability **Licensing & SaaS**).

## L'essentiel en 5 lignes
- **Licensing & SaaS** : comprendre et optimiser l'impact des **licences logicielles** et des **investissements SaaS** sur la structure de coût et la valeur ; connaître les conditions des éditeurs, les **droits d'usage** et la tarification, et planifier le déploiement pour éviter le **sur-déploiement** (risque de **conformité**, pénalités d'audit) et le **sous-déploiement** (**shelfware**, gaspillage).
- Notions clés : licences **perpétuelles vs as-a-service**, contrats **pluriannuels**, **true-up** possible en cours de contrat mais **pas de true-down** avant le renouvellement, **compteurs secondaires** (accès, API, données stockées), **BYOL**, **marketplace**, **audits**, licences **incluses** dans certaines ressources cloud (facturées à la minute).
- 3 blocs d'activités : **Pricing and Purchasing**, **Use in Cloud** (tagger, allouer, normaliser en **FOCUS**), **Managing use** (IaaS vs PaaS / SaaS / licencié, timing des engagements longs, **ITAM/SAM**).
- **Shift left** : tester les conditions commerciales et la **flexibilité de sortie avant signature** ; la **récupération** des droits inutilisés est une étape prévue du cycle de vie, pas une trouvaille d'audit annuel.
- KPIs (FinOps for SaaS WG) : **License Utilization Rate** = assignées ÷ achetées × 100 ; **Active-to-Provisioned User Ratio** = actifs ÷ provisionnés × 100 ; **SaaS Unit Cost** = coût SaaS ÷ unités consommées ; **SaaS Optimization ROI** = économies ÷ coût de mise en œuvre.

## Définition et notions
### Ce que dit le framework
- La capability couvre l'impact des licences et du SaaS sur **coût et valeur**.
- Elle exige de comprendre les **conditions de licence** des éditeurs, les **droits d'usage** et la tarification.
- Objectif : planifier l'usage pour éviter **sur-déploiement** et **sous-déploiement**.
- Collaboration requise : Engineering, Finance, Procurement, **Legal** (Legal est cité, mais ne fait pas partie des personas du framework).
- L'intégration avec **ITAM / SAM** est qualifiée de **cruciale**.
- Créée en **2024**, nom inchangé en 2026.

### Les notions officielles
| Notion | Ce qu'il faut savoir |
|---|---|
| **Organizational agreements** | Achat via accords d'entreprise (nombre d'utilisateurs ou de cœurs) : renouvellements, frais à compteur secondaire, clauses de true-up / true-down |
| **Perpétuel vs as-a-service** | Contrats souvent **pluriannuels ou perpétuels** → on ne peut pas les changer vite ; certains prennent des **années** à ajuster ou quitter |
| **True-up / true-down** | On peut **ajouter** des licences en cours de contrat (true-up), on ne peut généralement **pas en retirer** avant le renouvellement (pas de true-down) |
| **Secondary meters** | Nombre d'accès, usage d'API, données stockées : coûts **en plus** de la licence principale |
| **BYOL** | *Bring Your Own License* : apporter ses licences existantes dans le cloud, **selon les règles de l'éditeur**, qui diffèrent entre cloud et on-prem |
| **Marketplace** | Licences **à la demande** pour des besoins précis ; conditions différentes ; acheter en marketplace un droit **déjà détenu en BYOL** est du gaspillage |
| **Audits et conformité** | L'éditeur peut **auditer** ; le sur-usage entraîne des **pénalités** |
| **Cloud licensing** | Certains fournisseurs **incluent** les licences d'OS ou de base de données dans certaines ressources, **facturées à la minute** |

### Pourquoi le FinOps s'en occupe
- Les licences et le SaaS ne suivent pas l'élasticité du cloud : une VM éteinte cesse de coûter à la minute, un contrat de 1 000 sièges **continue** de coûter.
- Une licence **incluse** dans une ressource cloud se comporte comme du cloud (on paie quand ça tourne) ; une licence **apportée** (BYOL) se comporte comme un actif déjà payé, à **maximiser**.
- Le coût d'une décision d'architecture peut donc dépendre davantage de la licence que du compute : d'où la présence de la capability dans le domaine Optimize, à côté d'Architecting ([01](01-architecting-placement.md)).

## Shelfware
- **Shelfware** (littéralement « logiciel sur l'étagère ») : licences ou droits **payés mais inutilisés** ; c'est le **sous-déploiement**.
- Le terme apparaît aussi en Rate Optimization : un **Commitment Utilization Score** bien inférieur à 100 % signale des engagements inutilisés, du shelfware ([03](03-rate-optimization.md)).
- Le **waste reduction** de Usage Optimization cite explicitement les **licences redondantes** et les **sièges SaaS inactifs** ([02](02-usage-optimization.md)).
- La **récupération** (*reclamation*) des droits inutilisés est une étape **planifiée** du cycle de vie ; à **Run**, elle est déclenchée **automatiquement** par des seuils d'usage. Engineering prévient FinOps et SAM quand une licence n'est plus nécessaire.

### Les deux KPIs à ne pas confondre
| KPI | Formule | Mesure |
|---|---|---|
| **License Utilization Rate** | (Assigned Licenses ÷ Purchased Licenses) × 100 | Les licences sont-elles **attribuées** ? |
| **Active-to-Provisioned User Ratio** | (Active Users ÷ Provisioned Users) × 100 | Les utilisateurs attribués **s'en servent-ils** ? |

### Exemple chiffré
Outil SaaS : **200 sièges achetés** à **30 €/siège/mois** ; **180 assignés** ; **120 actifs** sur les 90 derniers jours.
1. License Utilization Rate = 180 ÷ 200 × 100 = **90 %** : l'attribution semble bonne.
2. Active-to-Provisioned = 120 ÷ 180 × 100 = **66,7 %** : un tiers des sièges assignés ne sert pas.
3. Sièges réellement utiles : 120 ; shelfware = 200 − 120 = **80 sièges** = 80 × 30 = **2 400 €/mois**, 28 800 €/an.
4. Action immédiate : **récupérer** les 60 sièges assignés inactifs et les **réaffecter** aux nouveaux arrivants au lieu d'en acheter (évite un true-up). Action au renouvellement : renégocier à la baisse (pas de true-down en cours de contrat).
5. Le premier KPI seul aurait masqué le problème : c'est le **second** qui révèle le gaspillage.

## True up no true down
### Le mécanisme
- **True-up** : ajustement **à la hausse** du nombre de licences en cours de contrat, quand l'usage dépasse le volume acheté (souvent constaté à une date anniversaire ou lors d'un audit).
- **True-down** : ajustement **à la baisse** ; en général **impossible avant le renouvellement**.
- Conséquence : le contrat agit comme un **cliquet** : le volume payé peut monter, pas descendre.

### Exemple chiffré
Contrat **3 ans**, **1 000 utilisateurs** à **300 €/utilisateur/an**.
| Année | Utilisateurs réels | Volume payé | Coût annuel | Shelfware |
|---|---|---|---|---|
| 1 | 1 000 | 1 000 | 300 000 € | 0 |
| 2 | 1 150 | **1 150** (true-up de 150) | 345 000 € (+45 000 €) | 0 |
| 3 | 900 | **1 150** (pas de true-down) | 345 000 € | 250 × 300 = **75 000 €** |

- Leçon : avant un true-up, chercher d'abord les sièges à **récupérer** ; une hausse temporaire (projet, saisonnier) peut se payer pour toujours jusqu'au renouvellement.
- Préparer le renouvellement **bien à l'avance** avec Procurement et ITAM/SAM (le framework rappelle que certains contrats prennent des années à ajuster).

### Consumption vs commitment (SaaS)
- KPI de Rate Optimization pour le SaaS : **Consumption versus Commitment = unités consommées ÷ unités engagées**.
- Exemple : 1 150 000 appels API consommés pour 1 000 000 engagés → **1,15** → **risque de dépassement** (overage, souvent plus cher). À 0,70 → sous-usage, ajuster l'engagement au renouvellement.
- Walk : suivre la consommation face aux **montants contractuels** et aux **seuils de dépassement**.

## BYOL
### Le principe
- **BYOL** (*Bring Your Own License*) : réutiliser des licences existantes (avec droits de portabilité) sur des ressources cloud au lieu de payer des images **license-included**. Exemple fournisseur : **Azure Hybrid Benefit** pour Windows Server et SQL Server.
- Les **règles de l'éditeur** s'appliquent et diffèrent entre cloud et on-prem : vérifier les droits avant de basculer (risque d'audit). Exemple : pour Azure Hybrid Benefit sur SQL, licences avec **Software Assurance**, et une **période de migration de 180 jours** pendant laquelle la licence peut servir des deux côtés ; ensuite, uniquement dans Azure.
- **Engineering** considère le **BYOL vs SaaS dès l'architecture** et **tague** les ressources éligibles au BYOL ; **FinOps** identifie les ressources éligibles ; **ITAM** **maximise le BYOL quand il est moins cher que la marketplace**.
- **Procurement** compare **prix, engagement, marketplace et BYOL** et évalue l'impact sur les **seuils de dépense** chez le fournisseur cloud (un achat marketplace peut compter dans un engagement de dépense négocié **(à vérifier selon le contrat)**).

### Exemple chiffré : BYOL vs license-included
20 VMs tournant 730 h/mois. Prix fictifs : **0,60 €/h** avec licence incluse ; **0,40 €/h** en base, l'organisation détient déjà des licences portables (maintenance comprise).
- License-included : 20 × 730 × 0,60 = **8 760 €/mois**.
- BYOL : 20 × 730 × 0,40 = **5 840 €/mois**.
- Économie : **2 920 €/mois**, soit 35 040 €/an, **à condition** que les licences détenues soient réellement disponibles (pas déjà utilisées on-prem) et que les règles de l'éditeur le permettent.
- Piège inverse : acheter en marketplace une licence déjà détenue en BYOL = **double paiement**.

## ITAM and SAM
- **ITAM** (*IT Asset Management*) est une **persona allied** du framework ; **SAM** (*Software Asset Management*) en est la partie logicielle.
- Rôle officiel d'**ITAM** : résumer les **droits non alloués**, suivre la **position de licences** des ressources cloud, **gérer les renouvellements**, maximiser le BYOL quand il est moins cher que la marketplace, analyser les achats marketplace face aux droits détenus.
- Quand impliquer ITAM/SAM : via la capability **Intersecting Disciplines** (domaine Manage) ([Tools and neighbors](../06-manage-finops-practice/04-tools-and-neighbors.md)).
- À **Walk**, ITAM/SAM collaborent sur les workloads licenciés nouveaux ou migrés ; à **Run**, **FinOps et SAM partagent outils et données**.

### Les 3 blocs d'activités officielles
| Bloc | Contenu |
|---|---|
| **Understanding Licensing & SaaS Pricing and Purchasing** | Accords d'entreprise (gestion fournisseur, termes, renouvellements, compteurs secondaires, true-up / true-down) ; droits **BYOL** par catégorie technologique (outils de mesure de l'éditeur, conformité) ; perpétuel vs as-a-service ; achat via **marketplaces** |
| **Understanding Licenses & SaaS Use in Cloud** | Définir comment **tagger et allouer** les coûts de licences et SaaS, qu'ils soient ou non dans les données de facturation ; normaliser en **FOCUS** ; collecter les infos de licences (facturation, fournisseur, contexte métier) ; **serveurs de licences** et données d'engagements contractuels |
| **Managing use of Licenses & SaaS** | Comparer IaaS avec licences, **PaaS** ou **SaaS** ; arbitrer produits licenciés / SaaS / IaaS, y compris le **timing des engagements longs** ; savoir quand impliquer **ITAM ou SAM** |

### Exemple chiffré : la checklist pré-signature (Walk)
Besoin **validé** avec Product et ITAM : une base de données pour **300 utilisateurs** pendant 3 ans, croissance prévue jusqu'à 350 la 3e année. Quatre options comparées avant signature (prix fictifs) :

| Option | Calcul sur 3 ans | Coût total | Flexibilité de sortie |
|---|---|---|---|
| A : contrat SaaS 3 ans, 350 sièges dès le départ à 25 €/mois | 350 × 25 × 36 | **315 000 €** | Aucune (pas de true-down) |
| B : contrat SaaS 3 ans, 300 sièges à 25 €/mois + true-up de 50 la 3e année | 300 × 25 × 36 + 50 × 25 × 12 | 270 000 + 15 000 = **285 000 €** | Aucune, mais volume au plus juste |
| C : marketplace mensuel à 32 €/siège, volume réel (300, 320, 350) | (300 + 320 + 350) × 32 × 12 | 970 × 384 = **372 480 €** | Totale (arrêt à tout moment) |
| D : IaaS + licences détenues en **BYOL** (licences déjà payées) | Infrastructure 6 000 €/mois × 36 | **216 000 €** + exploitation interne (à chiffrer) | Moyenne |

- B est meilleur que A de **30 000 €** : ne pas pré-acheter la croissance, la couvrir par un **true-up** quand elle arrive.
- C coûte **87 480 €** de plus que B : la flexibilité de sortie a un prix ; pertinent seulement si la demande est **incertaine**.
- D paraît le moins cher, mais il faut ajouter le coût d'exploitation (patching, sauvegardes, astreintes) et vérifier que les licences ne sont pas **déjà utilisées** on-prem.
- La checklist officielle compare **prix, engagement, marketplace et BYOL** face à la **demande validée** ; elle n'impose pas l'option la moins chère, elle rend l'arbitrage explicite. L'écart A − B est une **cost avoidance** (dépense évitée), pas une économie sur une facture existante ([06](../04-quantify-business-value/06-savings-vs-avoidance.md)).

## Maturité Crawl / Walk / Run
| Niveau | Critères officiels (paraphrase) |
|---|---|
| **Crawl** | Licences et SaaS facturés à part, pas d'allocation complexe pour le showback ; cas d'usage simples ; contacts identifiés (Procurement, FP&A/TBM, Security, SAM) ; **termes revus au renouvellement**, une fois l'engagement déjà pris ; dépassements et paliers compris |
| **Walk** | Données de facturation licences et SaaS en **FOCUS**, **marketplace incluse** ; BYOL et cas complexes revus ; **FinOps consulté aux renouvellements** ; ITAM/SAM sur les workloads licenciés ; **checklist pré-signature** (prix, engagement, marketplace, BYOL vs demande validée) ; prévisions incluant le logiciel ; consommation suivie face aux montants contractuels et seuils de dépassement |
| **Run** | Coûts licences et SaaS **dynamiques** dans showback et chargeback via FOCUS ; canaux et termes complexes gérés ; **récupération automatique** sous seuil d'usage ; responsabilités de renouvellement, sortie et consommation **imposées par policy** ; collecte automatisée chez les éditeurs ; analyse d'usage **bien avant chaque renouvellement** ; prévisions mises à jour après optimisation ; **TCO incluant le logiciel** ; outils partagés FinOps + SAM |

## Personas
| Persona | Rôle |
|---|---|
| **FinOps Practitioner** | Identifier les ressources licenciées et marketplace, les ressources **éligibles BYOL**, cartographier le SaaS utilisé, participer aux revues de workloads, modéliser les arbitrages d'architecture |
| **Product** | Utiliser les données FinOps et SAM pour estimer le coût total ; intégrer la licence au design des fonctionnalités ; planifier l'usage à long terme |
| **Finance** | Intégrer licences et SaaS aux **prévisions** ; définir les responsabilités de **renouvellement, sortie, consommation** |
| **Procurement** | Comparer **prix, engagement, marketplace, BYOL** ; valider demande et **flexibilité** des contrats ; impact sur les seuils de dépense CSP |
| **Engineering** | BYOL vs SaaS dans l'architecture ; tagger l'éligibilité BYOL ; coordonner avec FinOps et SAM **avant** renouvellements ou résiliations ; optimiser avant renouvellement |
| **Leadership** | Revoir les demandes de nouvelles licences pour **éviter les achats en double** ; arbitrer les modèles de déploiement |
| **ITAM** (allied) | Droits non alloués, position de licences, renouvellements, maximisation du BYOL, contrôle des achats marketplace |

## KPIs et mesures de succès
| KPI | Formule | Exemple |
|---|---|---|
| **Active-to-Provisioned User Ratio** | (Active Users ÷ Provisioned Users) × 100 | 120 ÷ 180 = **66,7 %** |
| **License Utilization Rate** | (Assigned Licenses ÷ Purchased Licenses) × 100 | 180 ÷ 200 = **90 %** |
| **SaaS Optimization ROI** | Savings from SaaS Optimization Actions ÷ Implementation Cost | 90 000 € ÷ 15 000 € = **6** |
| **SaaS Unit Cost** | Total SaaS Cost ÷ Total Units of Consumption | 60 000 € ÷ 3 000 000 appels = **0,02 €/appel** |

- Sources de données candidates : journaux d'activité ou d'audit des éditeurs, systèmes d'**identité et d'accès**, rapports d'usage SaaS, portails de licences, plateformes de gestion SaaS, outils ITAM/SAM, factures et API des éditeurs, télémétrie produit.
- **Mesures de succès** officielles : coûts licences et SaaS **visibles et rapportés** ; licences achetées en marketplace **pleinement utilisées** ; ressources nécessitant une licence **conformes**.
- Le KPI **Redundant Application Coverage Percent** (dépense en outils qui se recouvrent ÷ dépense SaaS totale) est publié sur la page Architecting & Workload Placement ([01](01-architecting-placement.md)).
- **Entrées** officielles : données de facturation et d'usage CSP, données SAM/ITAM, détails des contrats SaaS, informations d'architecture, données marketplace bien taguées (Data Ingestion), serveurs de licences, tags d'usage BYOL.

## Tableaux de comparaison / de décision
| Situation | Concept / action |
|---|---|
| Licences payées, non utilisées | **Shelfware** → récupération, renégociation au renouvellement |
| Utilisateurs en hausse en cours de contrat | **True-up** (après avoir récupéré les sièges inactifs) |
| Utilisateurs en baisse en cours de contrat | Pas de **true-down** → attendre le renouvellement, réaffecter |
| Licences portables détenues, VMs en license-included | **BYOL** |
| Besoin ponctuel, court | **Marketplace** (on arrête de payer quand on n'a plus besoin) |
| Achat marketplace d'un droit déjà détenu | Gaspillage → contrôle ITAM |
| Factures qui augmentent sans hausse d'utilisateurs | **Compteurs secondaires** (API, stockage, accès) |
| Sur-déploiement constaté | Risque d'**audit** et de pénalités |
| Termes revus seulement au renouvellement | **Crawl** |
| Checklist avant signature | **Walk** |
| Récupération automatique sous seuil | **Run** |

| | Perpétuel | As-a-service (abonnement, SaaS) | Marketplace |
|---|---|---|---|
| Paiement | Achat initial + maintenance | Récurrent, souvent pluriannuel | À l'usage ou abonnement court |
| Flexibilité | Faible | Faible à moyenne (true-up sans true-down) | Forte |
| Risque principal | Shelfware, maintenance payée pour rien | Engagement trop haut, compteurs secondaires | Doublon avec un droit BYOL, conditions différentes |

## Pièges d'examen
- Croire qu'on peut réduire les licences en cours de contrat : **true-up oui, true-down non** (jusqu'au renouvellement).
- Ne regarder que le **License Utilization Rate** : des licences **assignées** ne sont pas forcément **utilisées** (Active-to-Provisioned).
- Croire que la gestion des licences commence au renouvellement : **Crawl** ; la cible est d'intervenir **avant la signature** (shift left, checklist pré-signature).
- Ignorer les **compteurs secondaires** dans un calcul de coût SaaS.
- Acheter en **marketplace** une licence déjà détenue en **BYOL**.
- Croire que le BYOL est toujours permis : les **règles de l'éditeur** diffèrent entre cloud et on-prem.
- Attribuer la gestion des droits au seul FinOps : **ITAM/SAM** (allied) tiennent la position de licences, **Procurement** compare et négocie.
- Penser que sous-déploiement = conformité garantie mais sans coût : c'est du **shelfware** ; le **sur-déploiement**, lui, crée le risque d'audit.
- Oublier que **Leadership** doit revoir les nouvelles demandes de licences pour **éviter les achats en double**.

## Questions flash
1. Quels sont les deux risques que la planification des licences cherche à éviter ?
<details><summary>Réponse</summary>

Le **sur-déploiement** (non-conformité, pénalités d'audit) et le **sous-déploiement** (**shelfware**, gaspillage).
</details>

2. 200 licences achetées, 150 assignées : License Utilization Rate ?
<details><summary>Réponse</summary>

150 ÷ 200 × 100 = **75 %**.
</details>

3. 150 utilisateurs provisionnés, 90 actifs : Active-to-Provisioned User Ratio ?
<details><summary>Réponse</summary>

90 ÷ 150 × 100 = **60 %**.
</details>

4. Que signifie « true-up sans true-down » ?
<details><summary>Réponse</summary>

On peut **ajouter** des licences en cours de contrat, mais pas en **retirer** avant le renouvellement.
</details>

5. Qu'est-ce que le BYOL et quelle limite faut-il vérifier ?
<details><summary>Réponse</summary>

Apporter ses **licences existantes** dans le cloud ; vérifier les **règles de l'éditeur**, qui diffèrent entre cloud et on-prem.
</details>

6. Qu'est-ce qu'un compteur secondaire ?
<details><summary>Réponse</summary>

Un coût en plus de la licence principale : **nombre d'accès, usage d'API, données stockées**.
</details>

7. Que signifie le shift left pour Licensing & SaaS ?
<details><summary>Réponse</summary>

Tester les **conditions commerciales et la flexibilité de sortie avant la signature** ; prévoir la récupération des droits inutilisés dans le cycle de vie.
</details>

8. Licences et SaaS en FOCUS avec marketplace, FinOps consulté aux renouvellements : quel niveau ?
<details><summary>Réponse</summary>

**Walk**.
</details>

9. Quelle persona allied suit la position de licences et gère les renouvellements ?
<details><summary>Réponse</summary>

**ITAM** (avec SAM).
</details>

10. Coût SaaS 45 000 €/mois pour 1 500 000 transactions : SaaS Unit Cost ?
<details><summary>Réponse</summary>

45 000 ÷ 1 500 000 = **0,03 €** par transaction.
</details>

## Sources
- https://www.finops.org/framework/capabilities/licensing-saas/ — définition, notions (perpétuel, true-up / true-down, compteurs secondaires, BYOL, marketplace, audits, licences incluses), 3 blocs d'activités, shift left, maturité, personas, KPIs (Active-to-Provisioned, License Utilization Rate, SaaS Optimization ROI, SaaS Unit Cost), mesures de succès, entrées
- https://www.finops.org/framework/capabilities/rate-optimization/ — Consumption versus Commitment, Commitment Utilization Score (shelfware), comparaison prix / engagement / marketplace / BYOL
- https://www.finops.org/framework/capabilities/usage-optimization/ — licences redondantes et sièges SaaS inactifs dans le waste reduction
- https://www.finops.org/framework/capabilities/architecting-workload-placement/ — Redundant Application Coverage Percent
- https://learn.microsoft.com/azure/azure-sql/azure-hybrid-benefit — exemple de BYOL fournisseur (Azure Hybrid Benefit : Software Assurance, 180 jours de migration)

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0). Prix et volumes des exemples fictifs.
