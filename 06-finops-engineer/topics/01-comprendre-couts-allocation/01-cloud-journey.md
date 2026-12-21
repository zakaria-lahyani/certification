# Cloud journey — FinOps Certified Engineer
> Fiche détaillée du sujet « Cloud journey » de la mind map de [01 — Comprendre les coûts et les allouer](../01-comprendre-couts-allocation.md). Domaine officiel : **Cloud Journey for Organizations** (thème du cours FCE), capabilities *Data Ingestion*, *Allocation*, *Reporting & Analytics* et *Anomaly Management* du domaine **Understand Usage & Cost**.

## L'essentiel en 5 lignes
- Les besoins FinOps de l'ingénieur **évoluent avec l'adoption du cloud** : console native et budgets au début, exports et tags obligatoires en croissance, pipeline de données **FOCUS** multi-sources à l'échelle, coût intégré aux outils des développeurs en régime établi.
- Règle du Framework (Data Ingestion) : le but n'est **pas** *« to amass the largest and most granular dataset available in real-time »*, mais d'intégrer la donnée qui apporte de la valeur **au niveau de maturité actuel**.
- Ce qui ne se rattrape pas doit être fait **tôt** : structure de comptes, tags obligatoires, activation des exports (GCP n'ajoute pas l'historique pour un dataset régional ; un tag posé aujourd'hui ne recolore pas le passé).
- Une migration *lift & shift* transporte le surdimensionnement on-premises : les premiers gros gains viennent de l'**usage** (rightsizing, extinction), le **tarif** (engagements) vient ensuite, sur la base stable.
- Chaque capability a son Crawl / Walk / Run : par exemple Data Ingestion passe de *« Cloud-provider tools which don't require specific data ingestion »* (Crawl) à *« a unified data repository »* (Run).

> Le contenu du module *Cloud Journey for Organizations* du cours (learn.finops.org) n'est pas lisible sans compte. Les stades ci-dessous sont une **synthèse** construite à partir des pages de capabilities du Framework et des docs fournisseurs ; les noms de stades ne sont pas officiels.

## Vue d'ensemble : quatre stades (synthèse)
| Stade | Situation typique | Besoin data / FinOps de l'ingénieur | Maturité |
|---|---|---|---|
| **Premiers workloads** | 1 compte / 1 subscription / 1 projet, quelques équipes, facture lisible à la main | Console native, budgets, structure de comptes propre dès le départ, tags minimaux | Crawl |
| **Croissance** | Plusieurs comptes ou subscriptions par produit et environnement, premiers engagements | **Exports** quotidiens, tags obligatoires, showback par équipe, coût **amorti**, détection d'anomalies native | Crawl → Walk |
| **Échelle** | Multi-cloud + SaaS (Databricks, Snowflake…), Kubernetes partagé, centaines d'équipes | **Pipeline** de données de coût, normalisation **FOCUS**, enrichissement CMDB, allocation K8s, unit economics, automatisation | Walk → Run |
| **Optimisation continue** | Le coût est une métrique d'ingénierie comme la latence | Coût dans les outils des développeurs, estimation avant déploiement, garde-fous en CI/CD | Run |

Bases du modèle de maturité (Crawl / Walk / Run, maturité cible par capability) : voir la fiche FOCP [Maturity model](../../../03-finops-practitioner/topics/02-phases-maturite/05-maturity-model.md) et [Target maturity](../../../03-finops-practitioner/topics/02-phases-maturite/06-target-maturity.md). Ici on regarde ce que chaque stade **demande à l'ingénieur** en données, en outillage et en conventions.

## Premiers workloads
### Situation
- Un seul fournisseur, un seul compte (ou une poignée), peu d'équipes. La facture du mois se lit encore dans la console.
- Le risque principal n'est pas le montant, c'est la **dette de structure** : tout ce qui n'est pas décidé maintenant (hiérarchie, tags, exports) coûtera cher à rattraper.

### Ce que l'ingénieur met en place
| Action | Pourquoi maintenant | Exemple concret |
|---|---|---|
| **Structure de comptes** pensée pour l'allocation | La hiérarchie alloue sans tag ; changer de structure plus tard implique de migrer des ressources | AWS : Organization + OU `prod` / `nonprod` ; Azure : management group + une subscription par produit × environnement ; GCP : organization / folders / projects |
| **Tags minimaux obligatoires** | On ne retague pas le passé dans la donnée de facturation | `CostCenter`, `Owner`, `Env`, `App` ; mêmes clés que les futurs labels Kubernetes |
| **Budgets** avec alertes | Premier garde-fou, gratuit ; un budget **n'arrête rien** | Budget mensuel par subscription, seuils *Actual* et *Forecasted* |
| **Activer les exports** même si personne ne les lit encore | Certains fournisseurs ne reconstituent pas l'historique | GCP : export BigQuery régional sans données rétroactives ; Azure et AWS permettent un rattrapage limité |
| Outils **natifs** pour l'analyse | Suffisant à ce stade, coût nul | Cost analysis (Azure), Cost Explorer (AWS), rapports Cloud Billing (GCP) |

### Ce qu'il ne faut pas faire
- Construire un data lake multi-cloud de coûts pour un seul compte : le Framework demande de dimensionner la donnée à la valeur actuelle.
- Acheter des engagements sur 3 ans avant de connaître le profil d'usage : l'engagement vient **après** la stabilisation et le rightsizing (voir [Leviers de tarif](../03-optimisation-tarif/01-leviers.md)).
- Repousser les tags « à plus tard » : AWS permet d'activer rétroactivement une clé de tag sur 12 mois (*backfill*), mais **sans ajouter de tag aux usages passés** des ressources qui ne le portaient pas.

## Croissance multi comptes
### Situation
- Plusieurs comptes ou subscriptions (par produit, par environnement), plusieurs équipes, premiers engagements (réservations, savings plans).
- La question devient « **qui** dépense quoi ? » : le showback par équipe apparaît.

### Ce que l'ingénieur met en place
1. **Exports quotidiens** vers un stockage objet (S3, ADLS, BigQuery), avec gestion du **overwrite** du mois en cours (voir [Données de facturation](03-donnees-facturation.md)).
2. **Coût amorti** (`EffectiveCost` en FOCUS, *amortized* chez Azure) pour le showback : une équipe ne doit pas porter tout un achat d'engagement le mois du paiement.
3. **Tags obligatoires appliqués** par la politique : Azure Policy `deny` / `modify`, AWS Tag Policies, tags par défaut dans les modules IaC (voir [Allocation](05-allocation.md)).
4. **Détection d'anomalies native** activée et routée vers les propriétaires (voir [Anomalies](07-anomalies.md)).
5. **Règles de coûts partagés** documentées : support, taxes, réseau hub, engagements inutilisés.

### Repères Framework à ce stade (Walk)
| Capability | Description Walk (page officielle) |
|---|---|
| Data Ingestion | *« Normalizing cost metrics between sources to provide consistent repository »* ; données au niveau ressource de plusieurs sources, contrôles de complétude |
| Allocation | *« Ownership and metadata fields are required in the provisioning template »*, conformité vérifiée périodiquement ; coûts partagés répartis en proportionnel, fixe ou parts égales |
| Anomaly Management | *« Context-relevant thresholds »* ; *« Unexpected spending automatically routed to responsible teams »* |
| Reporting & Analytics | Vues personnalisées, suivi de KPIs, showback, enrichissement, prévisions et détection d'anomalies ; début du self-service |

## Échelle multi cloud
### Situation
- Plusieurs clouds, des SaaS facturés à l'usage (Databricks, Snowflake, API de modèles IA), des clusters Kubernetes mutualisés, des centaines d'équipes.
- Chaque fournisseur a son schéma, ses noms de services, sa devise, sa granularité : sans normalisation, aucun rapport transverse n'est fiable.

### Ce que l'ingénieur met en place
| Brique | Rôle | Fiche |
|---|---|---|
| **Pipeline** ingest → normalize → enrich → store → serve | Dépôt unique, idempotent, contrôlé | [Données de facturation](03-donnees-facturation.md) |
| **FOCUS** comme schéma pivot | Mêmes colonnes, même sémantique pour tous les fournisseurs | [FOCUS](04-focus.md) |
| **Enrichissement CMDB** | Relier compte / ressource à une application, une équipe, un centre de coût | [Allocation](05-allocation.md) |
| **Allocation Kubernetes** | Passer du coût des nœuds au coût par namespace / équipe | [Kubernetes](06-kubernetes.md) |
| **Unit economics** | Coût par transaction, par To traité, par client | [Unit economics](../04-valeur-prevision/01-unit-economics.md) |
| **Automatisation** | Policy as code, remédiation | [Policy as code](../05-automatisation-gouvernance/03-policy-as-code.md) |

### Repères Framework à ce stade (Run)
- Data Ingestion : *« Managing a unified data repository of cloud usage and cost data »*, ingestion au grain le plus fin, normalisation de toutes les sources, historique conservé, contrôles qualité automatisés.
- Allocation : *« Ownership and metadata fields are enforced as a precondition for provisioning »* ; coûts partagés distingués des coûts dédiés ; allocation en quasi temps réel.
- Anomaly Management : *« Automation created to detect, suggest resolution, or resolve anomalous spending alerts »*.
- Reporting & Analytics : jeux de données combinés en une source, écart prévu / réalisé remonté automatiquement dès qu'un seuil est franchi.

## Optimisation continue : le coût comme métrique d'ingénierie
- Le coût est affiché là où travaillent les ingénieurs (*data in the path*) : tableau de bord du service, pull request, ticket.
- **Shift left** : estimation du coût avant déploiement, revue d'architecture, garde-fous en CI/CD (voir [Shift left](../04-valeur-prevision/03-shift-left.md) et [CI/CD](../05-automatisation-gouvernance/05-ci-cd.md)).
- Les anomalies sont rapprochées des déploiements ; les lancements prévus sont annoncés pour ajuster l'attendu.

## Règle transverse : dimensionner la donnée à la valeur
| Signal | Investissement data adapté |
|---|---|
| Mono-fournisseur, faible dépense, peu d'équipes | Outils natifs, budgets, exports activés « pour plus tard » |
| Showback demandé par les équipes | Exports quotidiens + coût amorti + tags obligatoires |
| Plusieurs fournisseurs ou SaaS | Normalisation FOCUS, dépôt central |
| Cluster partagé, plateforme data partagée | Métriques d'usage (K8s, DBU) jointes à la facture |
| Décisions produit pilotées par le coût unitaire | Données business jointes (transactions, clients) |

Le Framework le formule ainsi pour Data Ingestion : les besoins de données doivent évoluer avec la maturité, la variété des services et les politiques de l'organisation.

### KPIs Data Ingestion utiles pour piloter le parcours
| KPI | Formule officielle | Lecture |
|---|---|---|
| **Cost Visibility Delay** | Time of Displaying Cost − Time of Cost Generation | Crawl : de l'ordre d'**un mois** ; vise J+1 |
| **Frequency of Data Updates** | Time of Latest Cost Update − Time of Previous Cost Update | Cible Framework : données de facturation au moins **une fois par jour** |
| **ETL Processing Time** | End Time − Start Time | Doit rester **inférieur** à l'intervalle de mise à jour |
| Data Currency | Temps depuis la dernière mise à jour de chaque source vs attendu | Détecte un export manquant |
| Coverage | % du coût total disponible en reporting normalisé | Monte avec l'ajout des sources (SaaS, K8s) |

Exemple : export quotidien livré à 06:00 UTC, pipeline terminé à 07:30, dashboard rafraîchi à 08:00. ETL Processing Time = 1 h 30 < 24 h : conforme. Si un usage de 14:00 la veille apparaît à 08:00 le lendemain, Cost Visibility Delay = 18 h.

## Migrations et *lift & shift*
- Une VM migrée à l'identique garde la taille dimensionnée pour le pic on-premises : on paie à l'heure une capacité qui servait de marge.
- Ordre de travail : **mesurer** l'usage réel quelques semaines, **rightsizer** et éteindre ce qui ne sert pas, **puis** engager la base stable (voir [Rightsizing](../02-optimisation-usage/02-rightsizing.md)).
- Vérifier les **licences** avant de migrer (Windows Server, SQL Server : Hybrid Benefit ou BYOL ; voir [Cost drivers](02-cost-drivers.md)).
- Prévoir le **double run** (ancien et nouveau en parallèle) dans la prévision : c'est un coût attendu, pas une anomalie.
- Les flux entre l'on-premises et le cloud (sortie de données, réplication) deviennent des coûts de transfert à estimer.

## Les questions auxquelles la donnée doit répondre, par stade
| Stade | Question typique | Données minimales | Exemple de requête (FOCUS) |
|---|---|---|---|
| Premiers workloads | Combien dépense-t-on ce mois et sur quel service ? | Console native ou export brut | `SUM(BilledCost) GROUP BY ServiceName` |
| Croissance | Combien coûte chaque équipe, engagements étalés ? | Export quotidien + tags | `SUM(EffectiveCost) GROUP BY Tags.team` |
| Croissance | Quelle part de la dépense est non allouée ? | Tags + hiérarchie | % `EffectiveCost` sans tag obligatoire |
| Échelle | Combien coûte un produit sur tous les fournisseurs ? | FOCUS multi-sources + CMDB | `SUM(EffectiveCost) GROUP BY product` après jointure CMDB |
| Échelle | Combien coûte chaque namespace d'un cluster partagé ? | Facture + métriques K8s | Coût amorti des nœuds × max(request, usage) |
| Optimisation continue | Combien coûte une transaction, un client ? | FOCUS + données business | `SUM(EffectiveCost) / SUM(transactions)` |

```sql
-- Stade « croissance » : premier showback amorti par équipe (DuckDB)
SELECT COALESCE(json_extract_string(Tags, '$.team'), '(untagged)') AS team,
       ROUND(SUM(EffectiveCost), 2) AS effective_cost
FROM focus
WHERE BillingPeriodStart = DATE '2027-10-01'
GROUP BY ALL ORDER BY effective_cost DESC;
```
La ligne `(untagged)` reste **visible** dans le rapport : la masquer ferait croire à une allocation complète.

## Signaux de passage au stade suivant
| Signal observé | Ce qu'il révèle | Investissement suivant |
|---|---|---|
| Les équipes demandent « combien coûte mon service ? » à l'équipe centrale | Pas de self-service | Showback amorti, vues par tag |
| Le montant non tagué dépasse ce qu'on peut expliquer à la main | Tags non imposés | Policy `deny` / `modify`, tags par défaut dans l'IaC |
| Deux clouds ou un SaaS significatif apparaissent dans la dépense | Schémas hétérogènes | Normalisation FOCUS dans un dépôt central |
| Un cluster partagé dépasse une part notable de la facture | Coût non attribuable par tag | Allocation K8s (OpenCost ou split du fournisseur) |
| Les pics sont découverts à la facture, des semaines après | Détection manuelle (Crawl) | Détection d'anomalies par segment, routage aux équipes |
| Les décisions d'architecture se prennent sans chiffrage | Coût hors du cycle d'ingénierie | Estimation avant déploiement, garde-fous CI/CD |

## Scénario fil rouge
Une entreprise migre une application web vers un cloud public.
1. **Mois 1-3** (premiers workloads) : une subscription `prod`, une `nonprod` ; tags `CostCenter`, `Owner`, `Env`, `App` imposés en `deny` sur les resource groups et hérités par `modify` ; budget mensuel par subscription ; export FOCUS quotidien activé vers un storage account, même si personne ne le lit.
2. **Mois 4-12** (croissance) : 6 équipes, premier savings plan sur la base stable ; showback mensuel en `EffectiveCost` ; alertes d'anomalie par subscription routées vers les propriétaires.
3. **Année 2** (échelle) : arrivée d'une plateforme data SaaS et d'un cluster Kubernetes partagé ; le pipeline charge les exports FOCUS des deux fournisseurs dans un même dépôt, enrichi par la CMDB ; le cluster est alloué par namespace en max(request, usage) avec un idle visible.
4. **Année 3** (optimisation continue) : coût par transaction dans le tableau de bord de chaque service ; estimation de coût dans les pull requests d'infrastructure ; seuils d'anomalie par composant de service.

À chaque étape, l'investissement reste proportionné à la valeur : l'export activé au mois 1 ne coûte presque rien, mais sans lui l'historique de l'année 2 serait incomplet.

## Tableaux de comparaison / de décision
| Question d'examen | Réponse attendue |
|---|---|
| Startup, un seul compte, premiers workloads : quel investissement data ? | Outils natifs, budgets, structure de comptes et tags dès le départ |
| Plusieurs équipes demandent leur coût mensuel | Exports quotidiens, coût amorti, tags obligatoires, showback |
| Trois clouds + deux SaaS, rapports incohérents | Normalisation FOCUS dans un dépôt central |
| Cluster K8s partagé par 20 équipes | Métriques K8s + facture (OpenCost, split cost allocation) |
| Le coût doit influencer la conception | Estimation avant déploiement, garde-fous CI/CD, coût dans les outils des devs |
| Migration lift & shift terminée, facture élevée | Rightsizing et extinction d'abord, engagements ensuite |

| Stade | Base de coût dominante | Outil dominant | Automatisation |
|---|---|---|---|
| Premiers workloads | Billed (console) | Natif | Budgets |
| Croissance | Amortized | Natif + exports | Politiques de tags, alertes |
| Échelle | `EffectiveCost` FOCUS | Pipeline + BI ou plateforme FinOps | Policy as code, remédiation |
| Optimisation continue | `EffectiveCost` + unités business | Outils des devs | Garde-fous CI/CD |

## Pièges d'examen
- Proposer un data lake FOCUS multi-cloud à une organisation qui démarre sur un seul compte : surdimensionné.
- Proposer des engagements pluriannuels juste après une migration : on optimise l'usage d'abord.
- Croire qu'un tag ajouté aujourd'hui recolore l'historique : en général non (le backfill AWS change le **statut d'activation** des clés, pas les tags des usages passés).
- Croire que la maturité « Run » est la cible partout : la cible dépend de la valeur métier de chaque capability.
- Oublier d'activer les exports dès le départ : l'historique non exporté peut être perdu (GCP).
- Confondre « plus de données » et « meilleure maturité » : le Framework juge la donnée à la valeur qu'elle apporte.
- Considérer le double run d'une migration comme une anomalie à corriger : c'est un coût prévu, à intégrer à la prévision.
- Répondre avec un nom de produit (Cost Explorer, Cost analysis) quand la question demande le concept (« native cloud provider cost tools »).

## Questions flash
1. Quelle phrase du Framework résume la règle « dimensionner la donnée à la valeur » ?
<details><summary>Réponse</summary>

Data Ingestion : le but n'est pas *« to amass the largest and most granular dataset available in real-time »*, mais d'intégrer la donnée utile au niveau de maturité actuel.
</details>

2. Description Crawl de la capability Data Ingestion ?
<details><summary>Réponse</summary>

*« Decision to use Cloud-provider tools which don't require specific data ingestion »* ; données analysées séparément, sans normalisation ; Cost Visibility Delay d'environ un mois.
</details>

3. Trois décisions à prendre dès les premiers workloads ?
<details><summary>Réponse</summary>

Structure de comptes (hiérarchie), tags minimaux obligatoires, budgets ; et activer les exports.
</details>

4. Pourquoi une migration lift & shift coûte-t-elle souvent plus que prévu ?
<details><summary>Réponse</summary>

Elle transporte le dimensionnement on-premises (marge pour le pic) ; on paie à l'heure une capacité inutilisée. Rightsizer d'abord.
</details>

5. À quel stade la normalisation FOCUS devient-elle indispensable ?
<details><summary>Réponse</summary>

Quand plusieurs fournisseurs (clouds, SaaS) doivent être comparés ou agrégés : stade « échelle ».
</details>

6. Formule de l'ETL Processing Time et règle associée ?
<details><summary>Réponse</summary>

End Time − Start Time ; il doit rester inférieur à la fréquence de mise à jour des données.
</details>

7. Description Run de l'Allocation ?
<details><summary>Réponse</summary>

*« Ownership and metadata fields are enforced as a precondition for provisioning »* ; coûts partagés distingués des dédiés ; allocation en quasi temps réel.
</details>

8. Le backfill des cost allocation tags AWS ajoute-t-il des tags aux usages passés ?
<details><summary>Réponse</summary>

Non : il applique le statut d'activation actuel des clés aux 12 mois précédents au plus ; une ressource qui n'avait pas le tag reste non taguée pour cette période.
</details>

9. Quel KPI mesure le délai entre la génération d'un coût et son affichage ?
<details><summary>Réponse</summary>

**Cost Visibility Delay** = Time of Displaying Cost − Time of Cost Generation.
</details>

10. Le double run pendant une migration est-il une anomalie ?
<details><summary>Réponse</summary>

Non : c'est un coût attendu, à prévoir dans le forecast et à documenter pour ne pas déclencher de faux positifs.
</details>

## Sources
- https://www.finops.org/framework/capabilities/data-ingestion/ — définition, KPIs (Cost Visibility Delay, ETL Processing Time…), Crawl/Walk/Run, règle « valeur actuelle », mise à jour au moins quotidienne
- https://www.finops.org/framework/capabilities/allocation/ — Crawl/Walk/Run (métadonnées manuelles → requises dans le template → précondition au provisioning)
- https://www.finops.org/framework/capabilities/anomaly-management/ — maturité (routage automatique, automatisation de la résolution)
- https://www.finops.org/framework/capabilities/reporting-analytics/ — maturité, self-service, écart prévu / réalisé
- https://docs.cloud.google.com/billing/docs/how-to/export-data-bigquery — pas de données rétroactives pour un dataset régional, backfill limité en multi-région
- https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-allocation-backfill.html — backfill du statut des tags sur 12 mois, sans tags ajoutés au passé
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — budgets : les ressources ne sont pas affectées
- https://learn.finops.org/finops-certified-engineer-course-materials — liste des modules du cours (contenu non accessible)
