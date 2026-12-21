# Anomalies — FinOps Certified Engineer
> Fiche détaillée du sujet « Anomalies » de la mind map de [01 — Comprendre les coûts et les allouer](../01-comprendre-couts-allocation.md). Domaine officiel : **Data** et **Automation** (thèmes du cours FCE), capability **Anomaly Management** du domaine *Understand Usage & Cost*.

## L'essentiel en 5 lignes
- Définition Framework : *« Detect, identify, alert and manage unexpected or unforecasted technology cost and usage irregularities »* ; cycle : **détecter → notifier le bon propriétaire → analyser / catégoriser (vrai ou faux positif) → résoudre → documenter**.
- **Budget** = seuil fixe cumulé sur une période (enveloppe) ; **anomalie** = écart à l'attendu modélisé sur l'historique (surprise), détectable même sous le budget. Un budget Azure **n'arrête rien**.
- Détecter **par sous-catégorie** (service × compte × région × tag) et en **coût amorti** : sur le total net, un crédit ou une baisse ailleurs masque un pic ; un achat d'engagement en billed crée un faux positif.
- Le **routage** repose sur les métadonnées d'allocation : pas de tag, pas de propriétaire, pas d'action (Walk : *« Unexpected spending automatically routed to responsible teams »*).
- Résoudre = **corriger l'environnement** (supprimer, redimensionner, réparer) **ou ajuster l'attendu** (lancement prévu, croissance) ; dans les deux cas, documenter. Les lancements prévus sont annoncés en amont.

Bases Practitioner : [Anomaly Management FOCP](../../../03-finops-practitioner/topics/03-understand-usage-cost/06-anomaly-management.md). Ici : détection en SQL, services natifs, routage et automatisation.

## Le cadre Framework
| Étape | Contenu officiel |
|---|---|
| Detect anomalies | Choisir les outils de détection, documenter comment les alertes sont créées et journalisées et qui en est responsable, alerter les bonnes personnes par les bons canaux |
| Enable anomaly detection | Définir l'information nécessaire et la renvoyer vers **Data Ingestion** ; politiques de gestion des anomalies |
| Manage anomalies | *« Analyze reported anomalies »*, catégoriser, gérer les faux positifs, enquêter, documenter anomalies et résolutions |

**Inputs** : données de coût via Data Ingestion, outil de détection (fournisseur, éditeur ou maison), **métadonnées d'allocation** alignées sur le reporting, stratégie d'allocation qui assigne l'usage aux équipes, politique de gouvernance, processus documentés.

| Maturité | Description officielle |
|---|---|
| Crawl | *« Manually checking for anomalous spending using reporting »* ; réaction souvent plus d'une semaine après ; alertes vers une équipe centrale |
| Walk | *« Context-relevant thresholds are detected »* ; *« Unexpected spending automatically routed to responsible teams »* ; segmentation grâce aux métadonnées d'allocation |
| Run | *« Automation created to detect, suggest resolution, or resolve anomalous spending alerts »* ; seuils liés aux composants de service et mis à jour avec leur cycle de vie ; résolution de chaque anomalie capturée |

### KPIs
| KPI | Formule | Repère |
|---|---|---|
| **Anomaly Detection Rate** | Total Cost of Anomaly Spikes / Total Spend = Anomaly Cost % | Vert < 2 %, jaune 2 à 7 %, rouge > 7 % (à ajuster) ; la page écrit « Total AI Spend » au dénominateur |
| **Total Unpredicted Variance of Spend** | Coût effectif total des anomalies détectées − dépense prévue des services concernés | — |
| **Anomaly-Detected Cost Avoidance** | Montant imprévu et corrigeable × nombre de jours projetés où l'anomalie aurait continué | Se reporte en **cost avoidance**, pas en savings |
| Autres | Nombre d'anomalies par période, MTTD (détection), délai de notification du propriétaire, durée des anomalies non résolues, % traité par automatisation | — |

### Exemple chiffré
Un cluster GPU de test oublié ajoute **480 €/jour** à un service dont la dépense prévue est 820 €/jour (coût observé 1 300 €/jour). Détecté et supprimé au jour 2, il aurait sinon tourné jusqu'à la fin du mois (20 jours de plus).
- Unpredicted variance (2 jours) = (1 300 − 820) × 2 = **960 €**.
- Cost avoidance = 480 × 20 = **9 600 €** (dépense évitée, pas une baisse de la facture existante ; voir [Savings vs avoidance](../../../03-finops-practitioner/topics/04-quantify-business-value/06-savings-vs-avoidance.md)).

## Budget vs détection d'anomalie
| | Budget | Détection d'anomalie |
|---|---|---|
| Logique | Seuil fixe cumulé sur une période | Écart à ce qui était attendu (modèle sur l'historique) |
| Détecte | Dépassement d'enveloppe | Pic soudain, même sous le budget ; aussi les baisses |
| Réglage | Montant + seuils en % | Peu de réglages (sensibilité, périmètre) |
| Faux positifs typiques | Achat d'engagement en coût actual | Lancement prévu, fin de mois, saisonnalité courte |

### Azure
| | Budget Cost Management | Anomaly detection Cost Management |
|---|---|---|
| Base de coût | **Actual** (pas d'amortissement) | Usage quotidien de la subscription |
| Fonctionnement | Évalué toutes les **24 h** ; données disponibles en 8 à 24 h ; email en général dans l'heure | Évaluation quotidienne, prévision sur les **60 derniers jours** (modèle de deep learning **WaveNet**, univarié, non supervisé), exécutée **36 h** après la fin de la journée UTC |
| Seuils | Jusqu'à **5** seuils (*Actual* ou *Forecasted*) et 5 emails, de **0,01 % à 1 000 %** | Intervalle de confiance prédéterminé |
| Actions | Email ; **action group** (Functions, webhooks…) aux scopes subscription et resource group | Email unique à la détection (résumé, principaux resource groups, lien portail) |
| Scope | MG, subscription, RG, scopes de facturation | Alertes uniquement au scope **subscription**, **5** règles max par subscription |
| Effet sur les ressources | **Aucun** : la consommation n'est pas stoppée | Aucun |
| Droits | Owner, Contributor, Cost Management Contributor | Cost Management Contributor ou `Microsoft.CostManagement/scheduledActions/write` |

- Automatisation des alertes d'anomalie : API **Scheduled Actions** (kind `InsightAlert`) ; réponse via Logic Apps (boîte mail surveillée → Teams / Slack, ticket ITSM), Microsoft Sentinel, ou un service principal pour ne pas dépendre des droits d'un utilisateur.
- Non disponible dans Azure Government et les clouds souverains.

### AWS Cost Anomaly Detection
- Modèles de machine learning, saisonnalité hebdomadaire ou mensuelle et croissance naturelle prises en compte pour limiter les faux positifs.
- Tourne environ **trois fois par jour** sur le coût **net unblended** (après remises) ; s'appuie sur Cost Explorer, d'où jusqu'à **24 h** de délai ; un nouveau moniteur met 24 h à démarrer ; **10 jours** d'historique nécessaires pour un nouveau service.
- Périmètres : services AWS indépendamment, comptes membres, **cost allocation tags**, cost categories.
- Alertes individuelles ou en rapports agrégés, par email ou **SNS** (vers Slack / Chime via Amazon Q Developer), intégration **EventBridge**.
- Analyse des causes racines classées par impact en dollars selon 4 dimensions : service, compte, région, usage type.
- Ne surveille pas les produits **Marketplace** (sauf modèles tiers sur Amazon Bedrock) : utiliser un budget filtré sur l'entité de facturation.

## Par sous catégorie
### Pourquoi pas le total
- Le total net **compense** : un crédit de 2 000 € le même jour masque un pic de 1 500 €.
- Un petit service qui triple reste invisible dans un total de 200 000 €/mois.
- Le Walk demande des seuils **contextuels** : un seuil par segment (service × compte × région, ou par tag `team`).

### Préparer la donnée
- Base : **`EffectiveCost`** (amorti), comme dans le use case officiel *Identify anomalous daily spending by subaccount* : *« purchases can cause false positives »*.
- Exclure ou traiter à part `ChargeClass = 'Correction'` (mois clos) et `ChargeCategory = 'Purchase'`.
- Grain **quotidien** par `ChargePeriodStart` ; attendre la stabilisation (J-1 ou J-2) pour ne pas alerter sur des données partielles.

```sql
-- Use case FOCUS officiel : coût effectif quotidien par fournisseur et sous-compte (à tracer)
SELECT DATE(ChargePeriodStart) AS Day, ServiceProviderName, SubAccountId,
       SUM(EffectiveCost) AS DailyEffectiveCost
FROM focus_data_table
WHERE ChargePeriodStart >= ? AND ChargePeriodEnd < ?
GROUP BY DATE(ChargePeriodStart), ServiceProviderName, SubAccountId;
```
Variantes officielles : *by subaccount and region*, *by subaccount, region, and service*. Le use case ne fixe aucun seuil : la détection y est visuelle (graphique multi-lignes).

### Détection maison : écart à la moyenne mobile
```sql
-- Segment = sous-compte × service ; alerte si > moyenne 28 j + 3 écarts-types ET écart absolu > 50
WITH daily AS (
  SELECT CAST(ChargePeriodStart AS DATE) AS d, SubAccountId, ServiceName,
         SUM(EffectiveCost) AS cost
  FROM focus
  WHERE ChargeCategory = 'Usage' AND ChargeClass IS NULL
  GROUP BY ALL),
stats AS (
  SELECT *, AVG(cost)    OVER w AS mean_28,
            STDDEV(cost) OVER w AS sd_28
  FROM daily
  WINDOW w AS (PARTITION BY SubAccountId, ServiceName ORDER BY d
               ROWS BETWEEN 28 PRECEDING AND 1 PRECEDING))
SELECT d, SubAccountId, ServiceName, cost, ROUND(mean_28, 2) AS expected,
       ROUND(cost - mean_28, 2) AS delta
FROM stats
WHERE d = CURRENT_DATE - 2
  AND cost > mean_28 + 3 * sd_28
  AND cost - mean_28 > 50
ORDER BY delta DESC;
```
- Le **double seuil** (statistique **et** absolu) évite d'alerter sur un service à 2 € qui passe à 8 €.
- La fenêtre exclut le jour courant (`1 PRECEDING`) pour que le pic ne gonfle pas sa propre référence.
- Ajouter la saisonnalité hebdomadaire (comparer au même jour des semaines précédentes) réduit les faux positifs du lundi.

## Router via tags
- **Pas de tag, pas de propriétaire, pas d'action** : la qualité de l'allocation conditionne le délai de résolution (voir [Allocation](05-allocation.md)).
- Table de routage : `Tags.team` → canal / file d'attente ; à défaut `SubAccountId` → propriétaire du compte ; à défaut, équipe FinOps (et le cas alimente le KPI de non alloué).
- Le message d'alerte contient : segment, coût observé vs attendu, delta, premier jour, top ressources, lien vers la vue détaillée, propriétaire, action attendue.
- Enquête quand le propriétaire est inconnu : journal d'activité (qui a créé ou modifié la ressource), droits d'écriture sur le scope parent, tags ; Azure Resource Graph pour les changements de configuration.

```sql
-- Attacher un propriétaire à chaque anomalie détectée (table anomalies issue de la requête précédente)
SELECT a.*, COALESCE(t.team, o.owner_team, 'finops-central') AS route_to
FROM anomalies a
LEFT JOIN (SELECT SubAccountId, ServiceName, ANY_VALUE(json_extract_string(Tags,'$.team')) AS team
           FROM focus GROUP BY ALL) t USING (SubAccountId, ServiceName)
LEFT JOIN account_owners o USING (SubAccountId);
```

| Canal | Quand |
|---|---|
| Message dans le canal de l'équipe | Écart modéré, propriétaire connu |
| Ticket ITSM (ServiceNow, Jira) | Besoin de suivi et de traçabilité de la résolution |
| Page d'astreinte | Montant horaire élevé et en croissance (fuite active) |
| Remédiation automatique | Cas connus et réversibles (ex. arrêter un environnement de test hors horaires) ; voir [Remédiation](../05-automatisation-gouvernance/06-remediation.md) |

## Corriger ou ajuster
| Diagnostic | Exemple | Résolution |
|---|---|---|
| Vrai positif, gaspillage | Ressource oubliée, boucle de logs, job relancé en boucle, egress inattendu | **Corriger l'environnement** : supprimer, réduire, réparer ; chiffrer la cost avoidance |
| Vrai positif, attendu mais non annoncé | Lancement produit, campagne marketing, migration (double run) | **Ajuster l'attendu** (prévision, budget, seuil) ; rappeler la règle de prévenir en amont |
| Faux positif | Achat d'engagement en billed, correction d'un mois clos, données partielles | Corriger la **détection** (base amortie, exclusions, délai) |
| Erreur du fournisseur | Prix erroné, double facturation | Ticket au support, suivi d'un **Credit** ou d'une **Correction** |

- Une anomalie peut être **légitime** : la bonne réponse est « ajuster l'attendu et documenter », pas « supprimer la ressource ».
- Documenter chaque cas : cause, propriétaire, montant, délai de détection, action ; c'est l'entrée des seuils Run et des KPIs (MTTD, % automatisé).
- Boucle avec la prévision : les lancements prévus sont des entrées du forecast (voir [Prévision](../04-valeur-prevision/04-prevision.md)).

## Checklist d'une détection bien conçue
1. Base **`EffectiveCost`**, grain quotidien, données stabilisées (J-1 ou J-2).
2. Exclusions documentées : `ChargeClass = 'Correction'`, achats, crédits ponctuels.
3. Segments alignés sur l'allocation (sous-compte × service × région, ou tag `team`).
4. Double seuil : statistique (écart à l'attendu) **et** absolu (montant minimal).
5. Saisonnalité prise en compte (jour de semaine, fin de mois).
6. Routage automatique vers un propriétaire, avec repli explicite.
7. Message actionnable : observé, attendu, delta, top ressources, lien.
8. Résolution tracée (catégorie, cause, montant, délai) et revue périodique des faux positifs.

## Tableaux de comparaison / de décision
| Besoin | Outil |
|---|---|
| Ne pas dépasser une enveloppe mensuelle | Budget (seuils actual et forecasted) |
| Être prévenu d'un pic de 300 €/jour sur un service, même sous le budget | Détection d'anomalie |
| Agir automatiquement à un seuil de budget Azure | Action group (Function, Logic App, webhook) |
| Alerte Azure d'anomalie sur un resource group précis | Impossible en natif (règles au scope subscription) : détection maison sur l'export |
| Anomalies sur des achats Marketplace AWS | Budget filtré sur l'entité de facturation |
| Multi-cloud, un seul processus | Détection maison sur le dépôt FOCUS (`EffectiveCost` quotidien par segment) |

## Pièges d'examen
- « Un budget Azure arrête les ressources » → **non**, il notifie (et peut déclencher un action group).
- « Détecter sur le total net suffit » → non : compensation par les crédits et les baisses ailleurs.
- « Détecter en billed » → les achats d'engagement deviennent des faux positifs ; utiliser `EffectiveCost`.
- Inclure les `Correction` dans la tendance du mois courant : faux pic ou fausse baisse.
- « Toute anomalie doit être supprimée » → non, elle peut être légitime : ajuster l'attendu et documenter.
- « Le budget remplace la détection d'anomalie » → non : un pic peut rester sous le budget.
- Envoyer toutes les alertes à l'équipe FinOps : c'est du Crawl ; le Walk route vers les équipes responsables.
- Reporter la cost avoidance d'une anomalie comme des savings.
- Croire que l'anomaly detection Azure s'applique à un management group : alertes au scope subscription seulement.

## Questions flash
1. Les étapes du cycle Anomaly Management ?
<details><summary>Réponse</summary>

Détecter, notifier le propriétaire, analyser et catégoriser (vrai / faux positif), résoudre (corriger ou ajuster l'attendu), documenter.
</details>

2. Sur combien de jours d'historique repose la détection Azure, et quand s'exécute-t-elle ?
<details><summary>Réponse</summary>

60 jours (modèle WaveNet) ; 36 h après la fin de la journée UTC.
</details>

3. Combien de règles d'alerte d'anomalie par subscription Azure ?
<details><summary>Réponse</summary>

5, au scope subscription uniquement.
</details>

4. Quelle base de coût utilisent les budgets Azure ?
<details><summary>Réponse</summary>

Le coût **actual**, sans amortissement ; d'où des alertes au mois d'achat d'une réservation.
</details>

5. À quelle fréquence tourne AWS Cost Anomaly Detection et sur quel coût ?
<details><summary>Réponse</summary>

Environ trois fois par jour, sur le coût net unblended.
</details>

6. Pourquoi le use case FOCUS de détection somme-t-il `EffectiveCost` ?
<details><summary>Réponse</summary>

Pour amortir les paiements initiaux : les achats créeraient sinon des faux positifs.
</details>

7. Formule de l'Anomaly-Detected Cost Avoidance ?
<details><summary>Réponse</summary>

Montant imprévu et corrigeable × nombre de jours projetés où l'anomalie aurait continué.
</details>

8. Description Walk de l'Anomaly Management ?
<details><summary>Réponse</summary>

Seuils contextuels ; dépenses inattendues routées automatiquement vers les équipes responsables grâce aux métadonnées d'allocation.
</details>

9. Un pic correspond à un lancement prévu mais non annoncé. Que faire ?
<details><summary>Réponse</summary>

Ajuster l'attendu (prévision, seuil), documenter, et rappeler la règle d'annonce préalable des lancements.
</details>

10. Bandes de l'Anomaly Detection Rate proposées par le Framework ?
<details><summary>Réponse</summary>

Vert < 2 %, jaune 2 à 7 %, rouge > 7 % (à adapter).
</details>

## Sources
- https://www.finops.org/framework/capabilities/anomaly-management/ — définition, étapes, inputs, KPIs et bandes, Crawl/Walk/Run
- https://learn.microsoft.com/en-us/azure/cost-management-billing/understand/analyze-unexpected-charges — WaveNet, 60 jours, 36 h, alertes au scope subscription, 5 règles, droits, Scheduled Actions, automatisations
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — budgets : actual / forecasted, 5 seuils, 0,01 à 1 000 %, évaluation 24 h, coût actual sans amortissement, aucun effet sur les ressources, action groups
- https://docs.aws.amazon.com/cost-management/latest/userguide/manage-ad.html — AWS Cost Anomaly Detection : 3 fois par jour, net unblended, 24 h, 10 jours d'historique, causes racines, Marketplace
- https://focus.finops.org/docs/use-cases/v1-4/identify-anomalous-daily-spending-by-subaccount/ — requête officielle, EffectiveCost contre les faux positifs
- https://focus.finops.org/use-cases/ — variantes par région et service
