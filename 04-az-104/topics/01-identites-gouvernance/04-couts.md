# Coûts : budgets, alertes, action groups et Azure Advisor — AZ-104

> Fiche détaillée du sujet « Coûts » de la mind map de [01 — Identités et gouvernance](../01-identites-gouvernance.md). Domaine officiel : **Manage Azure identities and governance (20–25 %)**, sous-groupe *Manage Azure subscriptions and governance* : *Manage costs by using alerts, budgets, and Azure Advisor recommendations*. Guide d'étude vérifié le 2026-12-21 (compétences au 17 avril 2026).

## L'essentiel en 5 lignes

- Un budget surveille et prévient, il n'arrête jamais rien : pour agir, il déclenche un **action group** qui lance l'automatisation.
- Seuils en % du coût **réel** (*Actual*) ou **prévu** (*Forecasted*) : **5 seuils et 5 e-mails** max ; action group seulement sur abonnement ou RG.
- Rien n'est temps réel : données sous **8 à 24 h**, budgets évalués **toutes les 24 h**, nouvel abonnement visible sous **48 h**.
- Cost alerts : budget, crédit et quota de département (EA), **anomalie** (abonnement) ; **Cost analysis** découpe le coût réel ou amorti, notamment par **tag**.
- **Azure Advisor** (gratuit) : **5 catégories**, dont Cost ; ses alertes passent par l'Activity log et un action group, pour les catégories Reliability, Performance et Cost seulement.

## Budgets : surveiller sans arrêter

### Portées et périodes

| Type de compte | Portées possibles |
|---|---|
| Portées Azure RBAC | **Management group**, **abonnement**, **groupe de ressources** |
| Enterprise Agreement (EA) | Compte de facturation, département, compte d'inscription |
| Microsoft Customer Agreement (MCA) | Compte de facturation, profil de facturation, section de facture, client (partenaires) |
| Individuel (pay-as-you-go) | Compte de facturation |

- *Reset period* : **mensuel**, **trimestriel** ou **annuel** (le montant est réparti par mois dans le portail) ; *Billing month/quarter/year* pour les offres pay-as-you-go et MSDN.
- Date de début et **date d'expiration** : à l'expiration, le budget est **supprimé**.
- **Filtres** possibles (RG, ressource, service, **tag**…) pour viser une partie de la portée.
- Une seule devise par portée. Montant réel évalué sur le coût **non amorti**, achats de réservations compris (filtrer *Publisher type* = Azure et *Charge type* = Usage pour n'y voir que l'usage).

### Seuils et notifications

- Au moins **1** seuil et **1** destinataire ; jusqu'à **5 seuils** et **5 adresses e-mail** par budget.
- Type de seuil : **Actual** (coût constaté) ou **Forecasted** (coût prévu pour la période) ; valeur de **0,01 % à 1 000 %** du montant.
- E-mail envoyé en général dans l'heure qui suit l'évaluation ; expéditeur `azure-noreply@microsoft.com` (à autoriser dans les filtres anti-spam).
- Notification push possible via l'application **Azure mobile** (dans l'action group).
- Destinataires par **rôle** (Owner, Contributor, Reader de la portée) : seulement via l'**API** Budgets.

### Délais

| Étape | Délai |
|---|---|
| Disponibilité des données de coût | 8 à 24 h |
| Évaluation des budgets | Toutes les 24 h |
| Envoi de l'e-mail après évaluation | Généralement < 1 h |
| Nouvel abonnement dans Cost Management | Jusqu'à 48 h |

Conséquence : un budget ne protège pas d'une dépense brutale en quelques heures ; il signale une dérive.

### Droits

| Rôle sur la portée | Budgets |
|---|---|
| Owner | Créer, modifier, supprimer tous les budgets |
| Contributor, **Cost Management Contributor** | Créer et gérer **leurs** budgets ; modifier le montant des budgets des autres |
| Reader, Cost Management Reader | Voir les budgets |

### Créer un budget

Portail : *Cost Management* > *Budgets* > *Add* (ou depuis un RG > *Budgets*), puis *Create budget* (montant, période, expiration) et *Set alerts* (seuils, action group, e-mails).

```powershell
$ag = Get-AzActionGroup -ResourceGroupName rg-ops -Name ag-budget
New-AzConsumptionBudget -Amount 1000 -Name bdg-sub -Category Cost `
  -StartDate 2027-01-01 -EndDate 2027-12-31 -TimeGrain Monthly `
  -ContactEmail finops@contoso.com -NotificationKey Key1 -NotificationThreshold 0.8 `
  -NotificationEnabled -ContactGroup $ag.Id
Get-AzConsumptionBudget
```

Un budget créé avec **PowerShell** n'envoie pas de notifications : pour les alertes, passer par le portail, l'API REST ou un modèle ARM/Bicep. Microsoft recommande l'API REST, que la CLI ne suit pas toujours dans sa dernière version.

```bash
az consumption budget create-with-rg --budget-name bdg-rg -g rg-app --amount 100 \
  --category Cost --time-grain Monthly \
  --time-period '{"start-date":"2027-01-01","end-date":"2027-12-31"}' \
  --notifications '{"actual80":{"enabled":true,"operator":"GreaterThanOrEqualTo","threshold":80,"contact-emails":["finops@contoso.com"]}}'
az consumption budget list --resource-group rg-app -o table
```

- Le groupe `az consumption` est en **préversion**. `az consumption budget create` (abonnement, ou RG avec `-g`) ne prend pas de notifications ; `create-with-rg` accepte `--notifications` (5 au plus).
- Format de `--notifications` repris de l'exemple officiel : clés en kebab-case (`contact-emails`, `contact-groups`), seuil en pourcentage ; sans type précisé, le seuil porte sur le coût réel (*Actual*).

```bicep
targetScope = 'resourceGroup'
param actionGroupId string

resource budget 'Microsoft.Consumption/budgets@2023-05-01' = {
  name: 'bdg-rg'
  properties: {
    category: 'Cost'
    amount: 100
    timeGrain: 'Monthly'
    timePeriod: { startDate: '2027-01-01', endDate: '2027-12-31' }
    notifications: {
      actual80: {
        enabled: true
        operator: 'GreaterThanOrEqualTo'
        threshold: 80
        thresholdType: 'Actual'
        contactEmails: [ 'finops@contoso.com' ]
        contactGroups: [ actionGroupId ]
      }
      forecast100: {
        enabled: true
        operator: 'GreaterThan'
        threshold: 100
        thresholdType: 'Forecasted'
        contactEmails: [ 'finops@contoso.com' ]
      }
    }
  }
}
```

(`2023-05-01` est une version supportée de l'API Budgets ; la plus récente est `2026-06-01`. Les action groups dans `contactGroups` ne sont acceptés qu'aux portées abonnement et RG.)

## Action groups : passer à l'action

### Principe

- Un **action group** (ressource Azure Monitor, `Microsoft.Insights/actionGroups`) regroupe des **notifications** et des **actions** réutilisables par plusieurs alertes ; un budget s'y relie dans *Set alerts* > *Action group*.
- Budgets + action groups : portées **abonnement** et **RG** seulement (pas MG ni portées de facturation).
- Nom court (*short name*, affiché dans les SMS) : **12 caractères** max. Région **Global** ou régionale.

| Notifications | Actions |
|---|---|
| E-mail | Automation **runbook** |
| E-mail aux membres d'un **rôle ARM** (Owner, Contributor, Reader, Monitoring Contributor, Monitoring Reader) | Azure **Function** |
| SMS | **Logic App** (ex. message Teams) |
| Notification push (Azure mobile app) | **Webhook** / Secure webhook (Entra ID) |
| Appel vocal | Event Hubs, ITSM |

- Les nouvelles adresses e-mail doivent être validées par un code à usage unique (OTP) dans les **30 minutes** ; les notifications SMS, voix, push et e-mail sont soumises à une limitation de débit.

```bash
az monitor action-group create --name ag-budget --resource-group rg-ops --short-name agbudget \
  --action email finops finops@contoso.com \
  --action webhook stopvms https://<logicapp-or-runbook-webhook-url>
az monitor action-group show --name ag-budget -g rg-ops --query id -o tsv
```

### Scénario type : désallouer les VM de dev

Scénario documenté par Microsoft :
1. **Runbook Automation** qui arrête les VM (ex. *Stop Azure V2 VMs*), exposé par un **webhook** ; l'identité managée du compte Automation porte le rôle nécessaire (VM Contributor).
2. **Logic App** déclenchée par HTTP : elle lit `NotificationThresholdAmount` dans la charge utile du budget ; à **80 %**, elle arrête les VM du RG *Optional* ; à **100 %**, toutes les VM.
3. **Action group** dont l'action est la Logic App (ou directement le runbook si un seul seuil suffit).
4. **Budget** mensuel avec ses seuils reliés à l'action group.

Les action groups sont aussi la brique des alertes de métriques et de journaux : voir [Alertes](../05-monitoring-sauvegarde/02-alertes.md).

## Cost alerts, anomalies et Cost analysis

### Types d'alertes de coût

| Alerte | Comptes | Déclenchement |
|---|---|---|
| Budget | EA, MCA, pay-as-you-go | Seuil de budget atteint |
| Credit | **EA seulement** | 90 % et 100 % du solde Azure Prepayment |
| Department spending quota | **EA seulement** | Seuil du quota de département (ex. 50 %, 75 %) |
| Anomaly | Abonnements | Coût journalier hors de la plage attendue |

- Page *Cost Management* > **Cost alerts** : statut *active* ou *dismissed* (une alerte écartée peut être réactivée).
- Droits sur les alertes : Owner, Contributor, Cost Management Contributor en lecture et mise à jour ; Reader et Cost Management Reader en lecture.

### Alertes d'anomalie

- Détection sur la portée **abonnement** uniquement, visible dans les *smart views* de Cost analysis (*Insights*).
- Modèle de prévision (WaveNet) entraîné sur les **60 derniers jours** ; détection **36 h** après la fin de la journée (UTC).
- Création : *Cost alerts* > *+ Add* > *Alert type* = **Anomaly** ; rôle **Cost Management Contributor** (ou Owner, Contributor) ; **5** règles max par abonnement ; e-mail envoyé une seule fois, à la détection. Indisponible dans Azure Government.

### Cost analysis et exports

- Vues : *smart views* (Resources, Resource groups, Services, Subscriptions, Reservations ; avec KPI et insights) et vues **personnalisables** (*Accumulated costs*, *Daily costs*, *Cost by service*, *Cost by resource*, *Invoice details*).
- **Coût réel** (*actual*) : achats comptés le jour de l'achat ; **coût amorti** (*amortized*) : réservations et savings plans répartis sur la durée d'usage.
- *Group by* : service, RG, région, **tag** (dont `cm-resource-parent` pour rattacher les coûts d'enfants à un parent) ; granularité journalière (3 mois max ; 1 mois à la portée MG) ou mensuelle ; **prévision** sur les graphiques en aire ou colonnes.
- Téléchargement : image (vues personnalisables), CSV ou Excel ; vues enregistrées et partageables ; abonnement à des envois planifiés.
- **Exports** planifiés vers un compte de stockage : coût réel, amorti, format **FOCUS**, price sheet, réservations ; quotidien (month-to-date), mensuel ou ponctuel ; CSV ou Parquet. Rôles : Owner (tout), Contributor (ses exports), Reader (planifier ce qu'il peut voir).
- Accès minimal pour voir les coûts : **Read** sur la portée (Reader ou Cost Management Reader).

| | Coût réel (*Actual*) | Coût amorti (*Amortized*) |
|---|---|---|
| Achat d'une réservation ou d'un savings plan | Compté en entier le jour de l'achat | Réparti jour par jour sur les ressources qui en profitent |
| Smart views qui l'utilisent | Resources, Resource groups, Services, Subscriptions | Reservations |
| Usage typique | Rapprochement avec la facture, budgets | Répartition interne (showback/chargeback) |

Prévision de Cost analysis (régression linéaire sur l'historique, 90 jours d'historique recommandés pour une prévision annuelle) :

| Durée prévue | Historique utilisé |
|---|---|
| Jusqu'à 28 jours | 28 jours |
| Plus de 28 jours | Même durée que la prévision |
| Plus de 90 jours | 90 jours |

Les tags de répartition sont posés et imposés côté gouvernance : voir [Gouvernance](03-gouvernance.md).

## Azure Advisor : cinq catégories de recommandations

### Catégories et recommandations de coût

| Catégorie | Exemples |
|---|---|
| **Reliability** (ex-High Availability) | Zones de disponibilité, sauvegarde, redondance |
| **Security** | Recommandations de Defender for Cloud |
| **Performance** | SKU sous-dimensionnés, cache, réseau |
| **Cost** | VM ou VMSS sous-utilisées (redimensionner ou arrêter), réservations, savings plans, ressources inutilisées |
| **Operational excellence** | Bonnes pratiques de déploiement et de gestion |

- **Arrêt** (*shutdown*) proposé si, sur la période analysée : P95 du CPU max < **3 %**, P100 du CPU moyen des 3 derniers jours ≤ **2 %**, et réseau sortant < **2 %**.
- **Redimensionnement** : CPU, mémoire et réseau sortant ; cible P95 CPU ≤ 40 % (charge orientée utilisateurs) ou ≤ 80 % (autres), y compris vers une autre famille ou une série B burstable.
- Période d'analyse par défaut **7 jours**, modifiable (7, 14, 21, 30, 60, 90 jours ; mise à jour sous 48 h). Économies estimées au **prix public**, sans tenir compte des réservations ni des remises.

### Utiliser et configurer Advisor

- Accès : **Owner, Contributor ou Reader** sur l'abonnement, le RG ou la ressource. Gratuit.
- Délai : jusqu'à **24 h** pour les nouvelles ressources et pour reconnaître une action réalisée.
- Statuts d'une recommandation : **Postponed** (reportée), **Dismissed** (écartée), **Completed** (marquée comme faite).
- **Advisor score** par catégorie ; export des recommandations en **CSV** ou **PDF** ; workbooks.
- **Configuration** (*Advisor* > *Configuration*) : onglet *Resources* (inclure ou exclure des abonnements, des RG) et onglet **VM/Virtual Machine Scale Sets right sizing** (filtre par seuil de CPU moyen, par abonnement, qui filtre l'affichage sans changer le calcul). Il faut être **Owner de l'abonnement** ; effet sous **24 h**.
- Un lock **ReadOnly** sur l'abonnement empêche Advisor de fonctionner.

```bash
az advisor recommendation list --category Cost -o table
az advisor recommendation disable --ids <recommendationId> --days 30      # report (Postponed)
az advisor configuration update --low-cpu-threshold 10
```

`--low-cpu-threshold` accepte **5, 10, 15 ou 20** (% de CPU moyen).

### Advisor alerts

- Chaque nouvelle recommandation écrit un événement dans l'**Activity log** (catégorie *Recommendation*, opération `Microsoft.Advisor/recommendations/available/action`).
- Une **Advisor alert** filtre ces événements par **catégorie et niveau d'impact**, ou par **type de recommandation**, sur un abonnement (et un RG optionnel), et déclenche un **action group**.
- Disponible pour les catégories **High Availability (Reliability), Performance et Cost** seulement : ni Security, ni Operational excellence.

## Tableaux de comparaison / de décision

**Quel outil pour quel besoin ?**

| Besoin | Outil |
|---|---|
| Être prévenu quand la dépense mensuelle dépasse 80 % | Budget, seuil Actual 80 % |
| Être prévenu **avant** de dépasser | Budget, seuil **Forecasted** 100 % |
| Désallouer automatiquement des VM au seuil | Budget + **action group** + runbook/Logic App |
| Être prévenu d'un pic de coût inhabituel | Alerte d'**anomalie** (abonnement) |
| Être prévenu à 90 % du prépaiement EA | Alerte **Credit** (automatique, EA) |
| Savoir quelles VM redimensionner | **Advisor**, catégorie Cost |
| Être prévenu des nouvelles recommandations de coût | **Advisor alert** + action group |
| Répartir les coûts par centre de coût | Tags + Cost analysis *Group by* tag |
| Fournir les données brutes à un outil BI | **Export** planifié vers un compte de stockage |

**Qui peut faire quoi ?**

| Action | Owner | Contributor | Cost Mgmt Contributor | Reader / Cost Mgmt Reader |
|---|---|---|---|---|
| Voir coûts et budgets | Oui | Oui | Oui | Oui |
| Créer un budget | Oui | Oui (les siens) | Oui (les siens) | Non |
| Créer une alerte d'anomalie | Oui | Oui | Oui | Non |
| Modifier les règles Advisor de right sizing | Oui (Owner d'abonnement) | Non | Non | Non |
| Voir les recommandations Advisor | Oui | Oui | Oui (lecture) | Reader : oui |

**Budget ou spending limit ?**

| | Budget | Spending limit |
|---|---|---|
| Offres | Toutes les portées supportées | Offres à crédit (essai gratuit, MSDN/Visual Studio…) |
| Effet | Notifie (et action group) | **Désactive l'abonnement entier** à épuisement du crédit |
| Granularité | MG, abonnement, RG, filtres | Abonnement |

## Pièges d'examen

- Croire qu'un **budget** arrête les ressources tout seul : il notifie ; pour agir, action group + automatisation.
- Attendre une alerte **instantanée** : données sous 8 à 24 h, évaluation toutes les 24 h.
- Relier un **action group** à un budget de **management group** ou de compte de facturation : seulement abonnement et RG.
- Prévoir plus de **5 seuils** ou plus de **5 e-mails** sur un même budget.
- Donner **Reader** à quelqu'un qui doit créer des budgets : il faut Cost Management Contributor (ou Contributor/Owner).
- Utiliser un budget pour être prévenu des **nouvelles recommandations Advisor** : c'est une Advisor alert (Activity log + action group), qui n'existe que pour Reliability, Performance et Cost.
- Croire qu'un Contributor peut changer le seuil CPU du right sizing Advisor : il faut être **Owner de l'abonnement**.
- Chercher les alertes **Credit** ou **Department spending quota** hors Enterprise Agreement : elles sont propres à l'EA.
- Penser qu'une alerte d'anomalie se crée sur un RG ou un MG : abonnement seulement.

## Questions flash

1. Combien de seuils et d'adresses e-mail par budget ?
<details><summary>Réponse</summary>

Jusqu'à 5 seuils et 5 adresses e-mail (au moins 1 de chaque).
</details>

2. Différence entre un seuil Actual et un seuil Forecasted ?
<details><summary>Réponse</summary>

Actual se déclenche sur le coût déjà constaté ; Forecasted sur le coût prévu pour la fin de la période, donc avant le dépassement.
</details>

3. Sur quelles portées un budget peut-il déclencher un action group ?
<details><summary>Réponse</summary>

Abonnement et groupe de ressources seulement.
</details>

4. Que faut-il pour désallouer automatiquement les VM de dev quand le budget prévu atteint 100 % ?
<details><summary>Réponse</summary>

Un seuil Forecasted à 100 % relié à un action group qui lance un runbook Automation (ou une Logic App / Function) qui désalloue les VM.
</details>

5. Pourquoi une alerte de budget peut-elle arriver un jour après le dépassement ?
<details><summary>Réponse</summary>

Les données de coût arrivent sous 8 à 24 h et les budgets sont évalués toutes les 24 h.
</details>

6. Quels sont les types de cost alerts, et lesquels sont propres à l'EA ?
<details><summary>Réponse</summary>

Budget, Credit, Department spending quota, plus Anomaly. Credit et Department spending quota sont propres à l'Enterprise Agreement.
</details>

7. Quelles sont les cinq catégories d'Azure Advisor ?
<details><summary>Réponse</summary>

Reliability, Security, Performance, Cost, Operational excellence.
</details>

8. Qui peut modifier la règle de CPU du right sizing Advisor, et sous quel délai l'effet est-il visible ?
<details><summary>Réponse</summary>

Un Owner de l'abonnement ; jusqu'à 24 h.
</details>

9. Comment être alerté des nouvelles recommandations Advisor de coût ?
<details><summary>Réponse</summary>

Créer une Advisor alert (événement de l'Activity log, catégorie Recommendation) filtrée sur la catégorie Cost, avec un action group.
</details>

10. Quel rôle minimal pour créer un budget sur un RG sans pouvoir modifier les ressources ?
<details><summary>Réponse</summary>

Cost Management Contributor sur le RG.
</details>

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-104 — compétence *Manage costs by using alerts, budgets, and Azure Advisor recommendations*
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — portées, périodes, seuils (5, 0,01 à 1 000 %), délais, droits, action groups, PowerShell sans notifications, CLI
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/cost-mgt-alerts-monitor-usage-spending — types de cost alerts, droits, statuts
- https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/cost-management-budget-scenario — scénario runbook + Logic App + action group (80 % et 100 %)
- https://learn.microsoft.com/en-us/azure/cost-management-billing/understand/analyze-unexpected-charges — détection d'anomalies (60 jours, 36 h), alertes d'anomalie, 5 règles par abonnement
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/quick-acm-cost-analysis — vues, prévision, téléchargements, accès Read, délai de 48 h
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-improved-exports — exports (jeux de données, fréquences, formats, rôles)
- https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/action-groups — notifications et actions, short name 12 caractères, OTP e-mail, rôles ARM
- https://learn.microsoft.com/en-us/azure/advisor/advisor-overview — cinq catégories, gratuité, accès
- https://learn.microsoft.com/en-us/azure/advisor/advisor-cost-recommendations — critères d'arrêt et de redimensionnement, période d'analyse, limites
- https://learn.microsoft.com/en-us/azure/advisor/advisor-get-started — statuts, configuration (Owner d'abonnement, 24 h), export CSV/PDF
- https://learn.microsoft.com/en-us/azure/advisor/advisor-alerts-portal — Advisor alerts, Activity log, catégories couvertes
- https://learn.microsoft.com/en-us/rest/api/consumption/budgets/create-or-update — API Budgets (versions dont 2023-05-01 et 2026-06-01, 5 notifications, seuil 0 à 1 000, `contactGroups` abonnement et RG, `thresholdType` Actual par défaut)
- https://learn.microsoft.com/en-us/cli/azure/consumption/budget — `az consumption budget` (préversion), `create` et `create-with-rg`
- https://learn.microsoft.com/en-us/cli/azure/advisor/configuration — `--low-cpu-threshold` : 5, 10, 15 ou 20
