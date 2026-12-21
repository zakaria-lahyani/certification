# Inform : Visibility & Allocation — FinOps Certified Practitioner
> Fiche détaillée du sujet « Inform » de la mind map de [02 — Phases et modèle de maturité](../02-phases-maturite.md). Domaine officiel : **FinOps Phases** (Inform, Optimize, Operate) ; pondération non publiée par la FinOps Foundation (voir le [programme](../../README.md)).

## L'essentiel en 5 lignes
- **Inform = Visibility & Allocation** : examiner les données de **coût, d'usage et d'efficacité de la technologie** (*technology cost, usage and efficiency data*) pour comprendre l'état actuel.
- Capabilities citées par la page Phases : **Data Ingestion, Allocation, Reporting & Analytics, Forecasting, Unit Economics** ; elles servent à évaluer budgets, tendances, KPIs et benchmarks.
- But : une **allocation exacte** de la dépense entre catégories technologiques, pour des rapports fiables ; rester dans le budget, **prévoir dépenses et coûts carbone**, **éviter les surprises**.
- **Benchmarking** (contre d'autres organisations ou entre équipes) + **KPIs** + **unit metrics** = la mesure de la valeur de la technologie.
- On **revient en Inform en permanence** : prix élastiques et remises complexes (cloud, SaaS, IA) exigent des données à jour, et c'est en Inform qu'on **valide l'impact des optimisations**.

## Visibility and Allocation : la définition de la phase
### Ce que dit la page Phases
- Inform est la première des 3 phases (*Inform, Optimize, Operate*) sur lesquelles on itère pour faire progresser les capabilities du framework.
- Sous-titre officiel : ***Visibility & Allocation*** (inchangé entre les versions du framework).
- Activité centrale : **examiner les données de coût, d'usage et d'efficacité de la technologie**. Le mot *technology* remplace l'ancien *cloud* : le scope s'étend au **SaaS, à l'IA, aux licences, au data center, au private cloud** (voir [04 — Technology Categories](../01-principes-scopes-personas/04-technology-categories.md)).
- La phase combine les données de coût avec des données de **durabilité, d'utilisation et de performance** pour comprendre les **unit metrics**.
- Microsoft Learn (module *Get started with FinOps*, mis à jour en 2025) la résume ainsi : identifier les sources de données de coût, d'usage et d'efficacité ; s'en servir pour l'**allocation, l'analyse et le reporting** ; développer budgeting, tendances de prévision, KPIs de benchmarking et métriques de valeur business.

### Pourquoi « visibilité » d'abord
- Sans visibilité, impossible d'identifier des options (Optimize) ou de responsabiliser les équipes (Operate).
- Le principe *FinOps data should be accessible, timely, and accurate* s'applique d'abord ici (voir [02 — Les six principes](../01-principes-scopes-personas/02-six-principes.md)).
- Le principe *Everyone takes ownership for their technology usage* suppose que chaque équipe **voie** sa part de la dépense : c'est le rôle de l'allocation.

### Ce qu'Inform n'est pas
| Idée reçue | Réalité |
|---|---|
| Inform = produire une facture mensuelle | Inform = visibilité **exploitable** : allocation, tendances, KPIs, prévisions, unit metrics |
| Il faut finir Inform à 100 % avant d'optimiser | **Faux** : on commence petit et on itère (voir [04 — Lifecycle](04-lifecycle.md)) |
| Inform ne concerne que le cloud public | Toutes les catégories technologiques du scope |
| Inform se fait une seule fois | On y revient **en continu** |
| Recommander un rightsizing relève d'Inform | Non : **identifier et recommander** = Optimize |

## Allocation, reporting, forecast : les capabilities mobilisées
### Les 5 capabilities citées
| Capability | Domaine | Rôle en Inform | Fiche détaillée |
|---|---|---|---|
| **Data Ingestion** | Understand Usage & Cost | Collecter, normaliser (FOCUS) et rendre disponibles les données | [01 — Data Ingestion](../03-understand-usage-cost/01-data-ingestion.md) |
| **Allocation** | Understand Usage & Cost | Attribuer chaque coût à un propriétaire (tags, hiérarchie de comptes, coûts partagés) | [03 — Allocation](../03-understand-usage-cost/03-allocation.md) |
| **Reporting & Analytics** | Understand Usage & Cost | Dashboards, rapports par persona, analyses de tendance | [05 — Reporting & Analytics](../03-understand-usage-cost/05-reporting-analytics.md) |
| **Forecasting** | Quantify Business Value | Prévoir la dépense future (et ses coûts carbone) | [02 — Forecasting](../04-quantify-business-value/02-forecasting.md) |
| **Unit Economics** | Quantify Business Value | Coût par unité de valeur (client, transaction…) | [05 — Unit Economics](../04-quantify-business-value/05-unit-economics.md) |

D'autres capabilities alimentent naturellement la visibilité, sans être citées dans la liste de la page Phases : **Budgeting**, **KPIs & Benchmarking**, **Anomaly Management** (la **détection**).

### Allocation : la base de tout
- La page Phases : il faut **allouer la dépense avec exactitude** entre catégories technologiques pour que le reporting soit exact.
- Mécanismes (page Allocation) : hiérarchie de comptes / projets / abonnements, **tags et labels**, conventions de nommage, répartition des **coûts partagés** (proportionnelle, fixe, égale : *proportional, fixed, even-split*).
- KPI de la page Allocation : **Allocation Accuracy Index (AAI) = (Directly Attributed Costs / Total Infrastructure Costs) × 100**. Autres KPIs : % de coûts non catégorisables (*Uncategorized Cost Percentage*), % de coûts avec des métadonnées d'allocation correctes (*Metadata Compliance*).
- Repères du Maturity Model : allouer **au moins 70 %** des coûts à un propriétaire connu (Crawl), **au moins 85 %** (Walk), **plus de 90 %** de la dépense allouable (Run).

### Exemple chiffré : pourcentage alloué
Données fictives d'un mois :

| Élément | Montant |
|---|---|
| Dépense totale | 500 000 € |
| Coûts portés par un compte ou un tag rattaché à une équipe | 365 000 € |
| Coûts partagés répartis selon une règle documentée (support, réseau) | 60 000 € |
| Coûts sans propriétaire identifié | 75 000 € |

1. Coûts attribués directement : 365 000 / 500 000 = **73 %** (AAI).
2. Coûts alloués au total (direct + partagés répartis) : (365 000 + 60 000) / 500 000 = **85 %**.
3. Non alloués : 75 000 / 500 000 = **15 %**.
4. Lecture : selon l'indicateur retenu, l'organisation est au repère Crawl (≥ 70 %) ou au repère Walk (≥ 85 %). Il faut donc **définir le KPI** avant de comparer (les repères sont des exemples, pas des seuils normatifs).

### Reporting & Analytics
- Rapports adaptés à chaque persona : Engineering (coût par service, par ressource), Finance (écart budget, amorti vs facturé), Leadership (tendances, unit economics), Product (coût par fonctionnalité).
- La page Phases : Inform fournit l'information pour **évaluer le budget, les tendances de prévision, analyser les KPIs, se comparer (benchmark) et rendre compte des métriques**.
- Le **showback** (montrer à chaque équipe ce qu'elle coûte) est une activité de visibilité ; la refacturation formelle (*chargeback*) relève de la capability Invoicing & Chargeback (voir [04 — Showback / chargeback](../03-understand-usage-cost/04-showback-chargeback.md)).

### Forecasting et budgets
- La page Phases : les équipes business et finance doivent **dégager un ROI en restant dans le budget**, **prévoir avec exactitude les dépenses et les coûts carbone** et **éviter les surprises**.
- KPI de la page Forecasting : **Forecast Accuracy Rate (Spend) = (Forecasted Spend − Actual Spend) / Forecasted Spend** (dénominateur : la **prévision**).
- Repères d'écart prévision/réel (Maturity Model) : **< 20 %** (Crawl), **< 10 %** (Walk), **< 5 %** (Run).
- Repères d'écart **budget**/réel (page Budgeting) : **20 %** (Crawl), **15 %** (Walk), **12 %** (Run). Ne pas confondre les deux séries.

### Exemple chiffré : écart de prévision
- Prévision du trimestre : 1 200 000 € ; réel : 1 290 000 €.
- Formule de la page Forecasting : (1 200 000 − 1 290 000) / 1 200 000 = −90 000 / 1 200 000 = **−7,5 %** (dépassement de 7,5 %).
- En valeur absolue, 7,5 % < 10 % : l'écart est dans le repère **Walk** (et hors du repère Run, < 5 %).

### Anomalies : la détection est de la visibilité
- **Détecter** un pic de coût inattendu = visibilité (Inform).
- **Répondre** à l'anomalie (corriger, arrêter, intégrer au ticketing) = Operate.
- Capability **Anomaly Management** (domaine Understand Usage & Cost) : voir [06 — Anomaly Management](../03-understand-usage-cost/06-anomaly-management.md).

## Benchmarks, KPIs, unit metrics : mesurer la valeur
### Benchmarking
- La page Phases : se comparer **à d'autres organisations ou entre équipes internes** fournit des métriques pour juger de la performance.
- Deux formes : **benchmarking interne** (deux BU, deux produits, deux environnements) et **externe** (pairs du même secteur).
- Capability **KPIs & Benchmarking** (domaine Quantify Business Value) : voir [04 — KPIs & Benchmarking](../04-quantify-business-value/04-kpis-benchmarking.md).

### KPIs
- Un KPI mesure l'efficacité d'une capability ou de la pratique : % alloué, couverture des engagements, écart de prévision, taux d'utilisation, coût non alloué…
- Les KPIs sont construits en Inform, suivis en continu, et utilisés en Optimize pour **prioriser** les options.

### Unit metrics (unit economics)
- **Coût unitaire = coût alloué au service / nombre d'unités de valeur produites** (clients, transactions, To traités, appels d'API…).
- La persona **Product** fournit le **dénominateur** (l'unité de valeur business) ; l'allocation fournit le **numérateur**.
- La page Phases : combiner coûts, durabilité, utilisation et performance pour comprendre les unit metrics.

### Exemple chiffré : coût par transaction
| Mois | Coût alloué au service Paiement | Transactions | Coût par transaction |
|---|---|---|---|
| Janvier | 40 000 € | 8 000 000 | 0,0050 € |
| Février | 46 000 € | 11 500 000 | 0,0040 € |

1. Janvier : 40 000 / 8 000 000 = 0,005 €.
2. Février : 46 000 / 11 500 000 = 0,004 €.
3. La dépense **augmente de 15 %**, mais le coût unitaire **baisse de 20 %** : l'efficacité s'améliore. Une réponse « la hausse de coût est un problème » ignore la valeur produite.

## Validate optimization impact : revenir en Inform
### Pourquoi y revenir en permanence
- La page Phases : la nature **à la demande et élastique** du cloud, du SaaS et de l'IA, **associée à des mécanismes de prix et de remises complexes**, impose de revenir souvent en Inform.
- On y **valide l'impact des optimisations** décidées en Optimize et exécutées en Operate : la boucle se ferme ici.
- On y vérifie que l'organisation décide sur des **données à jour**.

### Exemple chiffré : valider un rightsizing
- Avant : 40 VM à 0,40 €/h, 730 h/mois → 40 × 0,40 × 730 = **11 680 €/mois**.
- Après rightsizing (exécuté en Operate) : 40 VM à 0,20 €/h → 40 × 0,20 × 730 = **5 840 €/mois**.
- Économie attendue : 5 840 €/mois. Économie **observée** sur la facture du mois suivant (Inform) : 5 100 €, car 4 VM ont été recréées dans l'ancienne taille.
- Lecture : l'écart (740 €) alimente le cycle suivant (Optimize : pourquoi ? Operate : policy qui empêche la régression).

### Économie réalisée ou évitée
- Les économies observées sur la facture (*cost savings*) se distinguent des coûts évités (*cost avoidance*) : voir [06 — Savings vs avoidance](../04-quantify-business-value/06-savings-vs-avoidance.md).

## Classer une activité en Inform
| Activité | Phase | Indice |
|---|---|---|
| Ingérer les données de facturation (FOCUS) dans un entrepôt | **Inform** | données, visibilité |
| Définir une stratégie de tags et allouer les coûts par équipe | **Inform** | allocation |
| Publier un dashboard de coûts par produit | **Inform** | reporting |
| Calculer le coût par transaction / par client | **Inform** | unit metrics |
| Comparer les dépenses entre équipes internes ou avec des pairs | **Inform** | benchmarking |
| Prévoir la dépense du trimestre prochain | **Inform** | forecasting |
| Construire la prévision budgétaire de l'exercice suivant | **Inform** | forecasting / budgeting |
| Vérifier qu'une optimisation a bien réduit les coûts | **Inform** | valider l'impact |
| Détecter un pic de coût inattendu | **Inform** | visibilité |
| Recommander l'arrêt des clusters inutilisés | Optimize | identifier une option |
| Déployer une policy qui bloque les ressources sans tags | Operate | gouvernance appliquée |

Règle d'or : **comprendre / mesurer → Inform**.

## Ce que chaque persona attend d'Inform
| Persona | Ce qu'elle consomme | Ce qu'elle apporte |
|---|---|---|
| FinOps Practitioner | Toutes les données normalisées | Ingestion, allocation, rapports, KPIs |
| Engineering | Coût et utilisation de ses ressources, anomalies | Tags, métadonnées, contexte technique |
| Finance | Écart budget / réel, prévisions, coût amorti | Budgets, plan de comptes, centres de coûts |
| Product | Coût par fonctionnalité, unit economics | Le **dénominateur** (unité de valeur business) |
| Procurement | Consommation par fournisseur, engagements en cours | Termes contractuels, remises négociées |
| Leadership | Tendances, KPIs, benchmarks | Objectifs, priorités |

Les données doivent être **accessibles, à jour et exactes** pour chacune : un même rapport ne convient pas à toutes les personas. Détails : [05 — Core personas](../01-principes-scopes-personas/05-core-personas.md).

## Tableaux de comparaison / de décision
### Inform face aux deux autres phases
| | Inform | Optimize | Operate |
|---|---|---|---|
| Sous-titre | Visibility & Allocation | Rates & Usage | Continuous Improvement & Usage |
| Question | « Où en est-on ? » | « Que pourrait-on faire ? » | « Faisons-le, durablement » |
| Livrable | Allocation, rapports, KPIs, prévisions | Liste d'options priorisée + backlog | Changements appliqués, capabilities mûries |
| Verbe-clé | Voir, mesurer | Identifier, prioriser | Exécuter, institutionnaliser |

### Ancien vocabulaire → actuel
| Ancien | Actuel |
|---|---|
| « cloud cost, usage and efficiency data » | « **technology** cost, usage and efficiency data » |
| *Understand **Cloud** Usage & Cost* (domaine) | *Understand Usage & Cost* |
| *FinOps Lifecycle* | *FinOps Phases* |
| *Cost Allocation* (capability) | *Allocation* |

### Inform et maturité d'Allocation (page Allocation)
| Niveau | Marqueurs |
|---|---|
| Crawl | Allocation simple par listes de comptes connus ; conformité des tags **inégale** ; propriétaires et métadonnées saisis à la main **après** le déploiement ; coûts partagés payés par des budgets centraux |
| Walk | Stratégie documentée à plusieurs mécanismes ; allocation possible au niveau application / service ; champs de propriété **requis** dans les templates mais contrôlés périodiquement ; coûts partagés répartis (proportionnel, fixe, égal) |
| Run | Allocation à toute granularité ; métadonnées **imposées avant le provisioning** (requêtes incomplètes bloquées) ; correction automatique des tags ; allocation **quasi temps réel** |

## Pièges d'examen
- « Inform s'arrête aux factures » → faux : KPIs, benchmarks, unit metrics et prévisions en font partie.
- « On termine Inform avant de passer à Optimize » → faux : on itère, on commence petit (pas de *analysis paralysis*).
- « Détecter une anomalie = Optimize ou Operate » → la **détection** est de la visibilité (Inform) ; la **réponse** relève d'Operate.
- « Vérifier l'effet d'un rightsizing = Operate » → faux : valider l'impact, c'est **revenir en Inform**.
- « Inform = cloud uniquement » → faux : la définition parle de **technology** (SaaS, IA, data center…).
- Confondre **20/10/5** (écart de prévision, Maturity Model) et **20/15/12** (écart budgétaire, Budgeting).
- « Une dépense en hausse est forcément mauvaise » → regarder le **coût unitaire** : la valeur peut croître plus vite que le coût.
- « Product fournit le coût dans les unit economics » → non : Product fournit le **dénominateur** (l'unité de valeur).
- Le sous-titre d'Inform est **Visibility & Allocation**, pas *Visibility & Reporting*.

## Questions flash
1. Quel est le sous-titre officiel de la phase Inform ?
<details><summary>Réponse</summary>

**Visibility & Allocation**.
</details>

2. Quelles capabilities la page Phases cite-t-elle pour Inform ?
<details><summary>Réponse</summary>

Data Ingestion, Allocation, Reporting & Analytics, Forecasting et Unit Economics.
</details>

3. Quelles données examine-t-on en Inform ?
<details><summary>Réponse</summary>

Les données de **coût, d'usage et d'efficacité de la technologie** (et pas seulement du cloud), combinées aux données de durabilité, d'utilisation et de performance.
</details>

4. Pourquoi faut-il revenir en permanence en Inform ?
<details><summary>Réponse</summary>

Parce que les prix à la demande et élastiques (cloud, SaaS, IA) et les remises complexes changent sans cesse, et parce que c'est en Inform qu'on valide l'impact des optimisations.
</details>

5. Un ingénieur repère un pic de coût inattendu dans un dashboard. Quelle phase ?
<details><summary>Réponse</summary>

**Inform** (détection, visibilité). Corriger la cause relèverait d'Operate.
</details>

6. Formule de l'Allocation Accuracy Index ?
<details><summary>Réponse</summary>

**(Directly Attributed Costs / Total Infrastructure Costs) × 100**.
</details>

7. Prévision 200 000 €, réel 210 000 €. Écart selon la formule de la page Forecasting, et repère atteint ?
<details><summary>Réponse</summary>

(200 000 − 210 000) / 200 000 = **−5 %**. 5 % est sous le repère Walk (< 10 %) mais pas strictement sous le repère Run (< 5 %).
</details>

8. Qui fournit le dénominateur des unit economics ?
<details><summary>Réponse</summary>

La persona **Product** (l'unité de valeur business : client, transaction…).
</details>

9. Contre qui se compare-t-on en benchmarking selon la page Phases ?
<details><summary>Réponse</summary>

**Contre d'autres organisations ou entre équipes** internes.
</details>

10. Coût +15 %, coût par transaction −20 %. Bonne ou mauvaise nouvelle ?
<details><summary>Réponse</summary>

Plutôt bonne : l'efficacité unitaire s'améliore ; le volume (valeur produite) croît plus vite que le coût.
</details>

## Sources
- https://www.finops.org/framework/phases/ — sous-titre, définition, capabilities citées, budgets / carbone / surprises, benchmarking, retour permanent en Inform
- https://www.finops.org/framework/capabilities/allocation/ — mécanismes, KPIs (AAI, Uncategorized Cost, Metadata Compliance), maturité Crawl/Walk/Run
- https://www.finops.org/framework/capabilities/forecasting/ — formule Forecast Accuracy Rate (dénominateur = prévision)
- https://www.finops.org/framework/capabilities/budgeting/ — écart budgétaire 20 / 15 / 12 %
- https://www.finops.org/framework/maturity-model/ — repères 70 / 85 / > 90 % et 20 / 10 / 5 %
- https://learn.microsoft.com/en-us/training/modules/get-started-with-finops/5-finops-phases — résumé d'Inform (allocation, analyse, reporting, KPIs)
