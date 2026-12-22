# Budgets, alertes et dashboards pour ingénieurs — FinOps Certified Engineer
> Fiche détaillée du sujet « Budgets et dashboards » de la mind map de [04 — Valeur, estimation et prévision](../04-valeur-prevision.md). Domaine officiel : **Data-Driven Decision Making** (thème du cours FCE) ; capabilities *Budgeting* (domaine *Quantify Business Value*), *Reporting & Analytics* et *Invoicing & Chargeback* (domaine *Understand Usage & Cost*).
> **Fiche de référence de la certification pour les budgets** (Azure Cost Management, AWS, Databricks, Google Cloud) : les autres topics y renvoient.

## L'essentiel en 5 lignes
- **Principe** : le budget fixe l'enveloppe, la prévision dit si on la tiendra ; une alerte **signale**, seule une automatisation explicite agit.
- **Deux alertes** : sur le **réel** (déjà dépensé) et sur le **prévu** (on va dépasser) ; Azure : `Actual` ou `Forecasted`, 5 notifications au plus.
- **Prévoir la marge** : données Azure en 8 à 24 h, évaluation toutes les 24 h ; chaque seuil a un **propriétaire** et un **délai**.
- **Rien ne s'arrête seul** : Azure passe par un action group, AWS par les Budgets actions ; Databricks ne bloque que Unity Gateway et Genie.
- **Dashboard ingénieur** : grain ressource, quotidien, propriétaire, action, impact €, coût unitaire près de la perf ; **showback d'abord**, chargeback ensuite.

## Budget, prévision et variance

### Ce que dit le Framework
- Le **budget** est l'engagement de l'organisation à **financer** une équipe à un certain niveau ; la **prévision** est la promesse des équipes Engineering et Product de **livrer de la valeur** pour cette dépense.
- Budgeting = processus stratégique et continu pour fixer des limites de dépense, les suivre et les ajuster de façon transparente ; mené surtout par la **Finance**, avec le FinOps pour la stratégie de budget et de holdback.
- Responsabilités **Engineering** : surveiller la dépense qui dépasse **ou tend à dépasser** le budget ; chercher avec le FinOps les optimisations qui évitent le dépassement ; faire approuver par les propriétaires de budget les changements planifiés qui dégradent les projections.

### Définitions et KPIs (Budgeting)

| Élément | Définition ou formule |
|---|---|
| Holdback | Financement non affecté, mobilisable par un propriétaire de budget pour les changements, dépassements, erreurs de prévision et petites corrections ; il diminue avec la maturité |
| *CSP Cloud Budget Burn Rate* | `Actual Cloud Spending / Time Period` ; succès = burn rate aligné sur le budget |
| Variance budget vs prévu | `(Budgeted CSP Effective Cost − Forecasted CSP Effective Cost) / Budgeted CSP Effective Cost` |
| Variance budget vs réel | Formule usuelle `(Budget − Actual) / Budget` (la page Budgeting ne la détaille pas) ; négatif = défavorable |
| Seuils max de variance (budget vs réel) | **20 %** Crawl, **15 %** Walk, **12 %** Run |
| *Carbon Budget Burn Rate* | `Allocated Cloud Emissions / Time Period` |

### Maturité du Budgeting

| Niveau | Budgeting |
|---|---|
| **Crawl** | Budget fixé à l'approbation, rapproché du réel après coup ; cycle **annuel** ; holdback géré centralement par la Finance ; Engineering absent |
| **Walk** | Cadence régulière non automatisée ; cycle hybride annuel et plus court ; holdback géré par quelques propriétaires au niveau BU ; demande confrontée à l'*affordability* avant de financer |
| **Run** | Cycle court (**rolling quarterly**) et automatisé ; budgets alignés sur l'allocation ; holdback réparti entre de nombreux propriétaires |
| **Run (seuils)** | Appliqués **en continu** : approcher une ligne de budget déclenche une réponse définie (**alerte, gate d'approbation, throttle**) **avant** le dépassement |

Bases Practitioner (escalade, holdback, cycles) : [fiche FOCP Budgeting](../../../03-finops-practitioner/topics/04-quantify-business-value/03-budgeting.md).

### Calculs
Budget mensuel de l'équipe data : **10 000 €**.
1. Au jour 10 : 4 000 € dépensés → burn rate = 400 €/jour → projection linéaire sur 30 jours = **12 000 €** : l'alerte *Forecasted* à 100 % se déclenche alors que le réel n'est qu'à 40 %.
2. Fin de mois : réel 10 800 € → variance = (10 000 − 10 800) ÷ 10 000 = **−8 %** : défavorable mais sous le seuil Run de 12 %.
3. Prévision du trimestre 34 500 € pour un budget de 30 000 € → (30 000 − 34 500) ÷ 30 000 = **−15 %** : à traiter **avant** la dépense (optimisation, holdback, escalade).

### Processus de résolution d'un dépassement (Framework)
1. Les rapports de seuils **anticipent** un dépassement (Engineering).
2. Investiguer la cause et optimiser si possible (Engineering, Product).
3. Si besoin, le propriétaire du budget demande du **holdback** (accordé s'il est disponible et la cause comprise).
4. Sinon, un propriétaire de niveau supérieur ou la Finance examine la demande et peut puiser dans un holdback de niveau supérieur.
5. Le Leadership ajuste le budget : il approuve, ou il refuse et fixe une action corrective.

## Alertes sur le réel et sur le prévu

### Azure Cost Management : budgets

| Élément | Valeur (doc Microsoft) |
|---|---|
| Scopes RBAC | Groupe d'administration, abonnement, groupe de ressources |
| Scopes de facturation | Voir la liste sous le tableau (EA, MCA, contrat individuel) |
| Périodes | Monthly, Quarterly, Annually ; Billing month / quarter / year pour pay-as-you-go, MSDN, Visual Studio (alignées sur la facture) |
| Trimestre et année | Montant **réparti également** sur les mois ; le coût évalué repart de zéro à chaque période |
| Alertes | `Actual` (coût accumulé) et `Forecasted` (projection) ; au moins **1** seuil et 1 destinataire ; **jusqu'à 5** seuils et 5 e-mails |
| Plage de seuil | **0,01 % à 1 000 %** du budget (toujours un pourcentage) |
| Délai | Coût disponible en général sous **8 à 24 h** ; budgets évalués **toutes les 24 h** ; e-mail en général **dans l'heure** après l'évaluation |
| Base de coût | **Coût réel, sans amortissement** ; inclut les achats de réservation (filtrer *Publisher Type = Azure* et *Charge Type = Usage* pour l'usage seul) |
| Action groups | **Seulement** aux scopes abonnement et groupe de ressources ; runbook, Azure Function, Logic App, webhook, notification mobile |
| Effet | *« Resources aren't affected, and your consumption isn't stopped »* : notification seulement |
| Droits | Owner : tout budget ; Contributor et Cost Management Contributor : leurs budgets (et le montant des autres) ; Reader et Cost Management Reader : lecture |
| Devise | Tous les abonnements du scope dans **une seule devise** (pas d'évaluation multidevise : alertes manquées) |

- Scopes de facturation : **EA** (compte de facturation, département, compte d'inscription) ; **contrat individuel** (compte de facturation) ; **MCA** (compte de facturation évalué en **USD** quelle que soit la devise de facturation, profil, section de facture, client évalués dans la devise de facturation).
- Un budget expiré est **supprimé** automatiquement ; un nouvel abonnement peut attendre **48 h** avant d'avoir accès aux budgets.
- Destinataires par **rôle** (Owner, Contributor, Reader du scope) : seulement via l'**API** Budgets, pas dans le portail ; langue de l'e-mail réglable (`locale`).
- Filtres possibles : dimensions (groupe de ressources, service…) et **tags**.
- Un budget créé en **PowerShell n'envoie pas de notification** ; Microsoft recommande l'API REST (obligatoire pour les clients MCA), Bicep/ARM ou le portail.
- Après création, le budget apparaît dans **Cost Analysis** face à la tendance ; les *cost allocation rules* (EA, MCA) sont prises en compte dans les budgets ([Cost Management](../06-azure-databricks-finops/01-cost-management.md)).

### AWS Budgets
- Types : coût, usage, utilisation et couverture des RI, utilisation et couverture des Savings Plans, **budgets de coût IA** (Bedrock, Kiro, AWS Quick).
- Base de coût au choix : blended, unblended, net unblended, **amortized**, net amortized ; remises, remboursements, support et taxes inclus ou exclus.
- Alertes sur le **réel** (après accumulation) et sur le **prévu** (avant accumulation) ; e-mail et/ou topic **SNS** (puis applications de chat).
- Données mises à jour **jusqu'à 3 fois par jour** (8 à 12 h entre deux mises à jour), sauf budgets IA (quelques minutes).
- La doc rappelle le retard entre usage et facturation : la dépense peut dépasser le seuil avant l'alerte.

**Budget actions** :
- Appliquer une politique **IAM** ou une **SCP**, ou cibler des instances **EC2 / RDS** du compte ; exécution **automatique** ou **après approbation manuelle** ; rôle IAM dédié pour qu'AWS Budgets exécute l'action.
- Plusieurs actions au même seuil (exemple de la doc : à 90 % du coût **prévu**, appliquer un *Deny IAM* sur la création d'EC2 et cibler des instances EC2).
- Depuis le compte de management : SCP sur un autre compte possible, mais **pas** de ciblage EC2/RDS d'un autre compte.
- Budget de coût IA : peut **bloquer les nouvelles requêtes Amazon Bedrock** à la limite ; les budgets IA par utilisateur ou groupe (preview) alertent sans bloquer.

### Budgets Databricks
- Où : account console → *Usage* → *Budgets* ; **account admin**, ou workspace admin via Governance Hub pour ses workspaces ; rôles de budget (ex. *Budget Manager*).
- Filtres : workspaces, type de ressource (*All* ou *Unity Gateway*), **custom tags** ; sans filtre = tout le compte.
- Seuils : **4 seuils partagés** au plus, **mensuels** seulement, chacun avec e-mail et/ou **webhook** (Beta) ; Unity Gateway : seuils quotidiens et mensuels **par utilisateur** en plus.
- Calcul en **USD au prix catalogue** (add-ons inclus), **sans** crédits ni remises négociées ; jusqu'à **24 h** de délai avant l'e-mail (quasi temps réel pour Unity Gateway).
- **Block usage** : seulement pour les budgets **Unity Gateway** (un seul seuil, le plus haut) et Genie ; un budget *All* n'arrête jamais le compute.
- **1 000** budgets max par compte ; `system.billing.usage` reste la source de vérité. Détails : [Gouvernance Databricks](../06-azure-databricks-finops/03-gouvernance.md).

### Vendor-neutral
- Le budget est un **signal** ; l'arrêt est une automatisation explicite, décidée, documentée et testée, avec un responsable.
- Seuils typiques : réel 50/80/100 %, prévu 100 % (pratique courante, non officielle).
- En hors-prod, une action automatique (arrêt, refus de création) est acceptable ; en prod, l'humain décide ([Quoi automatiser](../05-automatisation-gouvernance/01-quoi-automatiser.md)).

## Budgets en IaC et automatisation (approfondissement)

### Budget Azure en Bicep, créé avec la ressource
```bicep
param budgetAmount int = 10000
param ownerEmail string
param actionGroupId string

resource teamBudget 'Microsoft.Consumption/budgets@2026-06-01' = {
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

| Propriété | Règle (référence du type de ressource) |
|---|---|
| Version d'API | `2026-06-01` = la plus récente (les versions `2023-05-01`, `2023-11-01`, `2024-08-01` restent valides) |
| `timePeriod.startDate` | **1er du mois**, pas plus de 12 mois dans le futur ; sans `endDate`, fin à **10 ans** |
| `timeGrain` | `Monthly`, `Quarterly`, `Annually` ; `BillingMonth`, `BillingQuarter`, `BillingAnnual` pour certains contrats |
| `threshold` | Toujours un **pourcentage**, entre 0 et 1 000 |
| `operator` | `EqualTo`, `GreaterThan`, `GreaterThanOrEqualTo` |
| `notifications` | **5** au plus par budget |
| `contactEmails` | Au moins un e-mail (ou un action group aux scopes abonnement et RG) |
| `contactGroups` | ID complets d'action groups, **uniquement** aux scopes abonnement et groupe de ressources |

- Terraform : `azapi_resource` sur `Microsoft.Consumption/budgets`, ou les ressources `azurerm_consumption_budget_subscription`, `azurerm_consumption_budget_resource_group`, `azurerm_consumption_budget_management_group`.
- Scénario officiel Microsoft : budget mensuel de 1 000 $ ; à **80 %**, une Logic App appelle un runbook Azure Automation qui arrête les VM du groupe de ressources *Optional* ; à **100 %**, toutes les VM.
- Chaînes d'automatisation et garde-fous : [Remédiation](../05-automatisation-gouvernance/06-remediation.md), [CI/CD](../05-automatisation-gouvernance/05-ci-cd.md) ; administration Azure (portail, CLI) : [coûts AZ-104](../../../04-az-104/topics/01-identites-gouvernance/04-couts.md).

## Budgets Google Cloud (approfondissement)
- Le budget envoie des **notifications programmatiques** sur un topic **Pub/Sub**, plusieurs fois par jour : `costAmount`, `budgetAmount`, `alertThresholdExceeded` (réel), `forecastThresholdExceeded` (prévu).
- Livraison *at-least-once*, ordre non garanti : la fonction qui agit doit être **idempotente**.
- Le budget n'arrête rien ; désactiver la facturation du projet est une automatisation séparée, radicale, réservée aux bacs à sable.

## Propriétaire, délai de réponse et marge

### Ce que demande le Framework
- **Run** : seuils appliqués **en continu** ; quand la dépense approche une ligne de budget, une réponse définie se déclenche (**alerte, gate d'approbation, throttle**) **avant** le dépassement.
- Paragraphe *Shift Left* de la page Budgeting : le budget devient une **entrée de conception**. Poser les seuils avec assez de **marge** pour le retard des données de facturation et l'**intervalle d'évaluation** des alertes ; donner à **chaque seuil** un **propriétaire** et un **délai de réponse**.
- Si un workload a besoin d'une limite de dépense : documenter le contrôle séparé (approbation, throttling, arrêt), vérifier l'impact sur le service, nommer qui peut l'autoriser, **tester** la réponse avant de s'y fier.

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

## Dashboard quotidien au grain ressource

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
- Cost Analysis Azure : granularité quotidienne sur **3 mois** au plus (1 mois au scope groupe d'administration) ; Microsoft conseille de vérifier les coûts **chaque semaine**, et **chaque jour** pendant une à deux semaines après un déploiement.
- KPI associé : **Cost Visibility Delay** = heure d'affichage − heure de génération du coût ; plus il est court, plus l'ingénieur corrige tôt (Crawl ≈ un mois ; Run : aussi vite que le CSP le permet, exemple de la page : AWS = 2 jours).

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
| Définition (terminologie FinOps) | Stratégie d'allocation qui **rapporte** la consommation réelle des services IT, sans l'imputer au P&L | Stratégie d'allocation qui **impute** la dépense réelle aux budgets de l'organisation |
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

## Tableaux de comparaison et de décision

| Besoin | Mécanisme |
|---|---|
| Être prévenu **avant** de dépasser | Alerte *Forecasted* |
| Savoir qu'on a déjà consommé X % | Alerte *Actual* |
| Arrêter automatiquement un environnement de test | Action group (Azure) ou budget action (AWS), documentée et testée |
| Bloquer la création de ressources quand le budget est épuisé (AWS) | Budget action IAM ou SCP |
| Couper l'usage IA au plafond | Budget de coût IA AWS (Bedrock) ; budget Unity Gateway avec *Block usage* (Databricks) |
| Donner de la visibilité sans conflit avec la Finance | Showback |
| Responsabiliser financièrement les équipes | Chargeback |
| Pic de coût inattendu sur un jour | Détection d'anomalies, pas le budget mensuel |

| | Azure Budgets | AWS Budgets | Budgets Databricks |
|---|---|---|---|
| Alerte réel / prévu | Oui / oui | Oui / oui | Réel seulement (seuils mensuels) |
| Seuils | 5 notifications | Plusieurs alertes et actions | 4 seuils partagés |
| Fréquence | Évaluation toutes les 24 h | Jusqu'à 3 mises à jour par jour | Jusqu'à 24 h de délai |
| Base de coût | Réel non amorti | Au choix (dont amorti) | Prix catalogue USD, sans remise |
| Action native | Action group (scope abonnement ou RG) | Budget actions : IAM, SCP, EC2, RDS | E-mail, webhook (Beta) ; *Block usage* Unity Gateway |
| Arrêt par défaut | Non | Non (action à configurer) | Non (sauf Unity Gateway, Genie) |

## Pièges d'examen
- Un budget n'est pas un garde-fou bloquant (sauf automatisation explicite) : c'est un **signal**.
- Seuil d'alerte à 100 % du réel : avec le retard des données, l'alerte arrive **après** le dépassement ; prévoir une marge et une alerte prévue.
- Variance de budget : diviser par le **budget**, pas par le réel ; 20/15/12 % = seuils de variance budget vs réel.
- Budget Azure évalué sur le coût **réel non amorti** : un achat de réservation peut déclencher une alerte.
- Action groups Azure : uniquement aux scopes abonnement et groupe de ressources (pas groupe d'administration ni scopes de facturation).
- Budget Azure créé en PowerShell : aucune notification.
- Budget Databricks : prix catalogue, **sans** remises ni DBCU ; il ne coupe pas le compute.
- Un dashboard mensuel par BU n'aide pas l'ingénieur : il faut grain ressource, fraîcheur, propriétaire, action.
- Chargeback avant que les données soient acceptées = conflits ; showback d'abord.
- Un seuil sans propriétaire ni délai de réponse n'est pas actionnable (paragraphe *Shift Left* de la page Budgeting).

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

Non : il notifie ; un action group peut lancer une automatisation (runbook, fonction, Logic App, webhook).
</details>

4. Actions possibles d'un AWS Budget action ?
<details><summary>Réponse</summary>

Appliquer une politique IAM ou une SCP, cibler des instances EC2 ou RDS ; automatique ou après approbation.
</details>

5. Budget 10 000 €, réel 10 800 € : variance ?
<details><summary>Réponse</summary>

(10 000 − 10 800) ÷ 10 000 = −8 % (défavorable).
</details>

6. Que doit avoir chaque seuil selon la page Budgeting ?
<details><summary>Réponse</summary>

Un propriétaire, un délai de réponse, et une marge couvrant le retard des données et l'intervalle d'évaluation.
</details>

7. Fréquence d'évaluation des budgets Azure et délai typique des données ?
<details><summary>Réponse</summary>

Évaluation toutes les 24 h ; données en général sous 8 à 24 h ; e-mail en général dans l'heure.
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

11. Combien de seuils pour un budget Databricks, et sur quel prix ?
<details><summary>Réponse</summary>

4 seuils mensuels partagés au plus ; prix catalogue en USD, sans remises.
</details>

12. Sur quel scope MCA un budget Azure est-il évalué en USD ?
<details><summary>Réponse</summary>

Le compte de facturation MCA (les profils, sections de facture et clients sont évalués dans la devise de facturation).
</details>

## Sources
- https://www.finops.org/framework/capabilities/budgeting/ — définition, holdback, maturité, Run (seuils appliqués avant le dépassement), paragraphe Shift Left (propriétaire, délai, marge), processus de dépassement, KPIs, 20/15/12
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — scopes, MCA en USD, périodes, Actual/Forecasted, 5 seuils, 0,01-1 000 %, évaluation 24 h, action groups, coût non amorti, rôles, devise unique, PowerShell
- https://learn.microsoft.com/en-us/azure/templates/microsoft.consumption/budgets — schéma Bicep, API 2026-06-01, `thresholdType`, opérateurs, 5 notifications, règles de date
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html — types de budgets, base de coût, réel et prévu, 3 mises à jour par jour, budgets IA
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-controls.html — budget actions IAM, SCP, EC2, RDS, compte de management, blocage Bedrock
- https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/budgets — budgets Databricks : 4 seuils, prix catalogue, webhook Beta, 24 h, 1 000 budgets, Block usage
- https://docs.cloud.google.com/billing/docs/how-to/budgets-programmatic-notifications — Pub/Sub, champs, at-least-once
- https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/checklist — CO:03 données quotidiennes, alertes, anomalies
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/quick-acm-cost-analysis — granularité quotidienne, revue hebdomadaire
- https://www.finops.org/kpi/cost-visibility-delay/ — Cost Visibility Delay
- https://www.finops.org/assets/terminology/ — showback, chargeback

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
