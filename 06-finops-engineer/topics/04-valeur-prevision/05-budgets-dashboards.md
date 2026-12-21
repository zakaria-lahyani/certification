# Budgets, alertes et dashboards pour ingénieurs — FinOps Certified Engineer
> Fiche détaillée du sujet « Budgets et dashboards » de la mind map de [04 — Valeur, estimation et prévision](../04-valeur-prevision.md). Domaine officiel : **Data-Driven Decision Making** (thème du cours FCE) ; capabilities *Budgeting* (domaine *Quantify Business Value*), *Reporting & Analytics* et *Invoicing & Chargeback* (domaine *Understand Usage & Cost*).

## L'essentiel en 5 lignes
- Le **budget** est l'engagement de l'organisation à financer une équipe à un certain niveau ; la **prévision** est la promesse de l'équipe de livrer de la valeur pour cette dépense : le budget fixe l'enveloppe, la prévision dit si on va la tenir.
- **Deux types d'alerte** : sur le **réel** (déjà dépensé) et sur le **prévu** (on va dépasser) ; Azure : `thresholdType` = `Actual` ou `Forecasted`, jusqu'à **5 notifications** par budget, seuils de 0,01 % à 1 000 %.
- **Budgeting Run** : seuils appliqués en continu, chacun avec un **propriétaire** et un **délai de réponse**, avec assez de **marge** pour couvrir le retard des données et l'intervalle d'évaluation, pour déclencher alerte, gate d'approbation ou *throttle* **avant** le dépassement.
- Un budget **ne coupe rien** par défaut (Azure : *« Resources aren't affected, and your consumption isn't stopped »*) ; l'arrêt est une **automatisation explicite** (action group Azure, Budgets actions AWS) documentée, testée, avec un responsable.
- Dashboard ingénieur = **grain ressource/job**, **quotidien** au minimum, **propriétaire + action + impact €**, coût unitaire **à côté** des métriques de performance, **dans ses outils** ; **showback** d'abord (montrer sans facturer) pour bâtir la confiance, chargeback ensuite.

## Budget, prévision, variance

### Définitions et KPIs (Budgeting)
| Élément | Définition ou formule |
|---|---|
| Budget | Processus stratégique et continu pour fixer des limites de dépense, les suivre et les aligner sur les objectifs ; mené par la **Finance** |
| Holdback | Financement non alloué mobilisable par les propriétaires de budget pour les dépassements, erreurs de prévision, petites corrections |
| *CSP Cloud Budget Burn Rate* | `Actual Cloud Spending / Time Period` |
| Variance budget vs prévu | `(Budgeted CSP Effective Cost − Forecasted CSP Effective Cost) / Budgeted CSP Effective Cost` |
| Variance budget vs réel | `(Budget − Actual) / Budget` ; négatif = défavorable |
| Seuils max de variance (budget vs réel) | **20 %** Crawl, **15 %** Walk, **12 %** Run |
| *Carbon Budget Burn Rate* | `Allocated Cloud Emissions / Time Period` |

Bases Practitioner (escalade, holdback, cycles) : [fiche FOCP Budgeting](../../../03-finops-practitioner/topics/04-quantify-business-value/03-budgeting.md).

### Calculs
Budget mensuel de l'équipe data : **10 000 €**.
1. Au jour 10 : 4 000 € dépensés → burn rate = 400 €/jour → projection linéaire sur 30 jours = **12 000 €** : l'alerte *Forecasted* à 100 % se déclenche alors que le réel n'est qu'à 40 %.
2. Fin de mois : réel 10 800 € → variance = (10 000 − 10 800) ÷ 10 000 = **−8 %** : défavorable mais sous le seuil Run de 12 %.
3. Prévision du trimestre 34 500 € pour un budget de 30 000 € → (30 000 − 34 500) ÷ 30 000 = **−15 %** : à traiter **avant** la dépense (optimisation, holdback, escalade).

### Processus de résolution d'un dépassement (Framework)
1. Les rapports de seuils signalent un dépassement **anticipé** (Engineering).
2. Investiguer la cause et optimiser si possible (Engineering, Product).
3. Si la cause est comprise, demander le **holdback** du propriétaire de budget.
4. Escalader au niveau supérieur ou à la Finance si nécessaire.
5. Le Leadership approuve l'ajustement, ou le refuse et fixe une action corrective.

## Alertes réel et prévu

### Azure Cost Management : budgets
| Élément | Valeur (doc Microsoft) |
|---|---|
| Scopes | Groupe d'administration, abonnement, groupe de ressources ; EA (compte de facturation, département, compte d'inscription) ; MCA (compte de facturation, profil, section de facture, client) |
| Périodes | Monthly, Quarterly, Annually ; BillingMonth, BillingQuarter, BillingYear/BillingAnnual pour certains types d'abonnement |
| Alertes | `Actual` (coût accumulé) et `Forecasted` (projection) ; au moins un seuil ; **jusqu'à 5** seuils et 5 e-mails |
| Plage de seuil | **0,01 % à 1 000 %** du budget |
| Délai des données | Coût disponible en général sous **8 à 24 h** ; budgets évalués **toutes les 24 h** ; e-mail en général **dans l'heure** après l'évaluation |
| Base de coût | **Coût réel, sans amortissement** ; inclut les achats de réservation (filtrer *Publisher Type = Azure* et *Charge Type = Usage* pour l'usage seul) |
| Action groups | **Seulement** aux scopes abonnement et groupe de ressources ; peuvent déclencher runbook, Azure Function, webhook, notification mobile |
| Effet | Notification seulement : ressources non affectées, consommation non arrêtée |
| Droits | Owner : tout budget ; Contributor et Cost Management Contributor : leurs budgets (et le montant des autres) ; Reader et Cost Management Reader : lecture |
| Divers | Un budget expiré est supprimé ; tous les abonnements du scope doivent avoir **une seule devise** ; les budgets créés en PowerShell n'envoient pas de notification (doc) |

Budget en IaC, créé **avec** la ressource (Bicep, scope groupe de ressources) :
```bicep
param budgetAmount int = 10000
param ownerEmail string
param actionGroupId string

resource teamBudget 'Microsoft.Consumption/budgets@2024-08-01' = {
  name: 'budget-data-ingest-prod'
  properties: {
    category: 'Cost'
    amount: budgetAmount
    timeGrain: 'Monthly'
    timePeriod: {
      startDate: '2027-01-01T00:00:00Z' // premier jour du mois
    }
    notifications: {
      actual80: {
        enabled: true
        operator: 'GreaterThanOrEqualTo'
        threshold: 80
        thresholdType: 'Actual'
        contactEmails: [ ownerEmail ]
      }
      forecast100: {
        enabled: true
        operator: 'GreaterThan'
        threshold: 100
        thresholdType: 'Forecasted'
        contactEmails: [ ownerEmail ]
        contactGroups: [ actionGroupId ]  // runbook ou webhook vers le chat de l'équipe
      }
    }
  }
}
```
- Règles du type de ressource : `operator` = `EqualTo`, `GreaterThan` ou `GreaterThanOrEqualTo` ; date de début au **premier du mois**, pas plus de 12 mois dans le futur ; sans `endDate`, fin par défaut à **10 ans**.
- Automatisation du déploiement des budgets et garde-fous : [CI/CD](../05-automatisation-gouvernance/05-ci-cd.md), [Remédiation](../05-automatisation-gouvernance/06-remediation.md) ; vue Azure complète : [Cost Management](../06-azure-databricks-finops/01-cost-management.md) et [coûts AZ-104](../../../04-az-104/topics/01-identites-gouvernance/04-couts.md).

### AWS Budgets
- Types : coût, usage, utilisation et couverture des RI et des Savings Plans, budgets de coût IA.
- Alertes sur le **réel** (après accumulation) et sur le **prévu** (avant accumulation) ; e-mail et/ou SNS.
- Données mises à jour **jusqu'à 3 fois par jour** (8 à 12 h entre deux mises à jour), sauf budgets IA (quelques minutes).
- **Budget actions** : appliquer une politique **IAM** ou une **SCP**, ou cibler des instances **EC2 / RDS** ; exécution **automatique** ou **après approbation manuelle** ; plusieurs actions possibles au même seuil (exemple de la doc : à 90 % du coût **prévu**, appliquer un *Deny IAM* sur la création d'EC2).
- La doc rappelle le retard entre usage et notification : la dépense peut dépasser le seuil avant l'alerte.

### Vendor-neutral
- Le budget est un **signal** ; l'arrêt est une automatisation explicite, décidée et testée.
- Seuils typiques : réel 50/80/100 %, prévu 100 % (pratique courante, non officielle).

## Owner et délai

### Ce que demande le Budgeting Run
- Seuils **appliqués en continu** ; quand la dépense approche une ligne de budget, une réponse définie se déclenche (**alerte, gate d'approbation, throttle**) **avant** le dépassement.
- Marge suffisante pour couvrir le **retard des données de facturation** et l'**intervalle d'évaluation** des alertes.
- Chaque seuil a un **propriétaire** et un **délai de réponse** exigé.
- Si un workload a besoin d'une limite de dépense : documenter le contrôle séparé (approbation, throttling, arrêt), vérifier l'impact sur le service, nommer qui peut l'autoriser, **tester** la réponse avant de s'y fier.
- Engineering : surveiller la dépense qui dépasse **ou tend à dépasser** le budget ; faire approuver les changements planifiés qui dégradent les projections.

### Calcul : marge pour le retard
Dépense quotidienne 400 € ; chaîne Azure dans le pire cas : données à 24 h + évaluation toutes les 24 h + e-mail ~1 h ≈ **49 h**.
1. Dépense possible avant la notification : 400 × 49 ÷ 24 ≈ **817 €**.
2. Pour être prévenu avant 10 000 €, poser le seuil réel au plus à (10 000 − 817) ÷ 10 000 ≈ **91,8 %** → arrondir à **90 %**.
3. Ajouter un seuil *Forecasted* à 100 % pour réagir plusieurs jours plus tôt.

### Matrice seuil → réponse (exemple)
| Seuil | Type | Réponse | Propriétaire | Délai |
|---|---|---|---|---|
| 80 % | Actual | Message dans le canal de l'équipe | Tech lead de l'équipe | 2 jours ouvrés |
| 100 % | Forecasted | Ticket + analyse des causes (top ressources, anomalies) | Tech lead + FinOps | 1 jour ouvré |
| 90 % | Actual | Gate : tout déploiement qui ajoute du coût demande approbation | Propriétaire du budget | Immédiat |
| 110 % | Actual | Throttle documenté (ex. réduire l'autoscaling max des environnements hors prod) | Propriétaire du budget | Testé à l'avance |

## Vue ressource quotidienne

### Ce dont l'ingénieur a besoin
| Besoin | Traduction | Anti-pattern |
|---|---|---|
| **Grain fin** | Ressource, job, cluster, environnement | Total par BU ou centre de coût |
| **Fraîcheur** | Quotidien au minimum ; télémétrie d'usage pour le quasi temps réel | Rapport mensuel après facture |
| **Actionnable** | Propriétaire, recommandation, impact en €/mois, lien vers la ressource | Liste de coûts sans action |
| **Contexte** | Coût unitaire à côté des métriques de perf (latence, durée de job) | Coût isolé de la valeur |
| **Dans ses outils** | PR, IDE, chat, Grafana ou notebook, ticket | Portail finance séparé |
| **Tendance + anomalies** | Courbe, delta vs semaine précédente, alerte | Chiffre instantané |

- WAF CO:03 : collecter des coûts **quotidiens** ; rapports avec coûts incurred, coûts **amortis**, tendances et prévisions ; alertes aux seuils clés et détection d'**anomalies** ([Anomalies](../01-comprendre-couts-allocation/07-anomalies.md)).
- Cost Analysis Azure : vue quotidienne limitée à **3 mois** de plage (1 mois au scope groupe d'administration) ; Microsoft conseille de vérifier les coûts **chaque semaine**, et **chaque jour** pendant une à deux semaines après un déploiement.
- KPI associé : **Cost Visibility Delay** = heure d'affichage − heure de génération du coût ; plus il est court, plus l'ingénieur corrige tôt (Crawl ≈ un mois ; Run : aussi vite que le CSP le permet).

### Exemple de tuile de dashboard (par job, quotidien)
| Job | Coût J-1 | Δ vs J-8 | €/To (7 j) | Durée p95 | Waste 7 j | Propriétaire | Action suggérée |
|---|---|---|---|---|---|---|---|
| gold_aggregates | 118 € | **+42 %** | 74,4 | 52 min | 12,5 % | data-gold | Analyser les échecs, revoir la taille du cluster |
| bronze_ingest | 121 € | +3 % | 28,1 | 18 min | 2,2 % | data-ingest | Rien |

- Calcul du delta : (118 − 83) ÷ 83 ≈ **+42 %** si J-8 valait 83 €.
- Le coût unitaire sur 7 jours lisse les journées non closes et les runs irréguliers.

## Showback actionnable

### Showback vs chargeback
| | Showback | Chargeback |
|---|---|---|
| Définition (terminologie FinOps) | Stratégie d'allocation qui **rapporte** la consommation réelle des services IT, sans l'imputer au P&L | Stratégie d'allocation qui **impute** la dépense réelle aux budgets et comptes du P&L |
| Effet | Prise de conscience, confiance dans les données | Responsabilité financière directe |
| Prérequis | Allocation correcte, données acceptées | Showback stable, règles de coûts partagés validées par la Finance |
| Ordre | **D'abord** | Ensuite |

Bases : [fiche FOCP Showback et chargeback](../../../03-finops-practitioner/topics/03-understand-usage-cost/04-showback-chargeback.md).

### Rendre le showback actionnable
- Chaque ligne a un **propriétaire** (tag `owner` ou `team` conforme) et une **action** (recommandation, lien vers la ressource, impact €/mois).
- Classer par **impact** et par **effort** ([Priorisation](../02-optimisation-usage/09-priorisation.md)) plutôt que par coût brut.
- Exemple : top 3 de l'équipe data-gold ce mois-ci : (1) disques orphelins 380 €/mois, effort faible ; (2) cluster interactif sans auto-termination 2 200 €/mois, effort faible ; (3) migration vers un tier de stockage froid 900 €/mois, effort moyen → traiter (2), (1), puis (3).
- Livrer **là où l'ingénieur travaille** : message hebdomadaire dans le chat de l'équipe, ticket automatique, commentaire de PR.
- Mesurer l'effet : délai de remédiation, part des recommandations traitées, tendance du coût unitaire ([KPIs](02-kpis-ingenierie.md)).

## Tableaux de comparaison / de décision
| Besoin | Mécanisme |
|---|---|
| Être prévenu **avant** de dépasser | Alerte *Forecasted* |
| Savoir qu'on a déjà consommé X % | Alerte *Actual* |
| Arrêter automatiquement un environnement de test | Action group (Azure) ou budget action (AWS), documentée et testée |
| Bloquer la création de ressources quand le budget est épuisé (AWS) | Budget action IAM ou SCP |
| Donner de la visibilité sans conflit avec la Finance | Showback |
| Responsabiliser financièrement les équipes | Chargeback |
| Pic de coût inattendu sur un jour | Détection d'anomalies, pas le budget mensuel |

| | Azure Budgets | AWS Budgets |
|---|---|---|
| Alerte réel / prévu | Oui / oui | Oui / oui |
| Fréquence | Évaluation toutes les 24 h | Jusqu'à 3 mises à jour par jour |
| Action native | Action group (scope abonnement ou RG) | Budget actions : IAM, SCP, EC2, RDS |
| Arrêt par défaut | Non | Non (action à configurer) |

## Pièges d'examen
- Un budget n'est pas un garde-fou bloquant (sauf automatisation explicite) : c'est un **signal**.
- Seuil d'alerte à 100 % du réel : avec le retard des données, l'alerte arrive **après** le dépassement ; prévoir une marge et une alerte prévue.
- Variance de budget : diviser par le **budget**, pas par le réel ; 20/15/12 % = seuils de variance budget vs réel.
- Budget Azure évalué sur le coût **réel non amorti** : un achat de réservation peut déclencher une alerte.
- Action groups Azure : uniquement aux scopes abonnement et groupe de ressources.
- Un dashboard mensuel par BU n'aide pas l'ingénieur : il faut grain ressource, fraîcheur, propriétaire, action.
- Chargeback avant que les données soient acceptées = conflits ; showback d'abord.
- Un seuil sans propriétaire ni délai de réponse n'est pas du Budgeting Run.

## Questions flash
1. Deux types de seuils d'un budget Azure ?
<details><summary>Réponse</summary>

`Actual` (coût accumulé) et `Forecasted` (coût projeté).
</details>

2. Combien de notifications par budget Azure, et quelle plage de seuil ?
<details><summary>Réponse</summary>

Jusqu'à 5 ; de 0,01 % à 1 000 % du budget.
</details>

3. Un budget Azure arrête-t-il les ressources ?
<details><summary>Réponse</summary>

Non : il notifie ; un action group peut lancer une automatisation (runbook, fonction, webhook).
</details>

4. Actions possibles d'un AWS Budget action ?
<details><summary>Réponse</summary>

Appliquer une politique IAM ou une SCP, cibler des instances EC2 ou RDS ; automatique ou après approbation.
</details>

5. Budget 10 000 €, réel 10 800 € : variance ?
<details><summary>Réponse</summary>

(10 000 − 10 800) ÷ 10 000 = −8 % (défavorable).
</details>

6. Que doit avoir chaque seuil en Budgeting Run ?
<details><summary>Réponse</summary>

Un propriétaire, un délai de réponse, et une marge couvrant le retard des données et l'intervalle d'évaluation.
</details>

7. Fréquence d'évaluation des budgets Azure et délai typique des données ?
<details><summary>Réponse</summary>

Évaluation toutes les 24 h ; données en général sous 8 à 24 h.
</details>

8. Showback ou chargeback en premier ?
<details><summary>Réponse</summary>

Showback, pour bâtir la confiance dans les données.
</details>

9. Six caractéristiques d'un dashboard utile à l'ingénieur ?
<details><summary>Réponse</summary>

Grain fin, fraîcheur quotidienne, actionnable (propriétaire, action, impact), contexte (coût unitaire et perf), dans ses outils, tendance et anomalies.
</details>

10. Burn rate de 400 €/jour au jour 10 d'un budget de 10 000 € : projection ?
<details><summary>Réponse</summary>

12 000 € sur 30 jours : l'alerte prévue à 100 % se déclenche.
</details>

## Sources
- https://www.finops.org/framework/capabilities/budgeting/ — définition, holdback, maturité, seuils avec propriétaire et délai, marge, processus de dépassement, KPIs, 20/15/12
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — scopes, périodes, Actual/Forecasted, 5 seuils, 0,01-1 000 %, évaluation 24 h, action groups, coût non amorti, rôles
- https://learn.microsoft.com/en-us/azure/templates/microsoft.consumption/budgets — schéma Bicep, `thresholdType`, opérateurs, 5 notifications, règles de date
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html — types de budgets, réel et prévu, 3 mises à jour par jour
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-controls.html — budget actions IAM, SCP, EC2, RDS
- https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/checklist — CO:03 données quotidiennes, alertes, anomalies
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/quick-acm-cost-analysis — granularité quotidienne, revue hebdomadaire
- https://www.finops.org/kpi/cost-visibility-delay/ — Cost Visibility Delay
- https://www.finops.org/assets/terminology/ — showback, chargeback

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
