# Outillage de l'automatisation — FinOps Certified Engineer
> Fiche détaillée du sujet « Outillage » de la mind map de [05 — Automatisation et gouvernance](../05-automatisation-gouvernance.md). Domaine officiel : **Automation** (thème officiel du cours ; liens avec *Partnerships* et *FOCUS* ; capability *Automation, Tools & Services* du domaine *Manage the FinOps Practice*).

## L'essentiel en 5 lignes
- **Principe** : choisir un outil, c'est comparer natif, tiers, open source et interne sur des critères écrits, puis **documenter** et réévaluer la décision.
- Critères officiels : fonctionnalité, complexité d'intégration, coût, scalabilité, durabilité, plus **interopérabilité et standards ouverts** (ex. **FOCUS**).
- Procurement exige **accès aux données, interopérabilité, stratégies de sortie** ; Finance modélise le **coût complet** ; l'open source coûte en exploitation.
- **OpenCost** = coûts Kubernetes (CNCF Incubating) ; **Cloud Custodian** = règles YAML multi-cloud ; **Infracost** = coût des changements IaC dans la PR.
- Maturité : Crawl = pas d'analyse build/buy ; Walk = analyse de base ; Run = analyse documentée, **ROI réel comparé au projeté**, réévaluation continue.

## Natif, tiers, open source ou interne
### Les quatre familles

| Catégorie | Exemples | Forces | Limites |
|---|---|---|---|
| **Natif fournisseur** | Azure Cost Management, Advisor, Azure Policy ; AWS Cost Explorer, Budgets, Organizations, Config ; GCP Billing, Recommender, Organization Policy | Inclus ou gratuit (ex. Organization Policy Service sans frais), intégré, données à jour, contrôle **au runtime** | Vue mono-cloud, peu de SaaS, langages de règles différents par cloud |
| **Tiers commercial** | Plateformes du **FinOps Landscape** (finops.org/landscape) | Multi-cloud + SaaS, fonctions avancées, support, time to value | Coût de licence, **lock-in** → clauses de sortie et d'accès aux données |
| **Open source** | OpenCost, Cloud Custodian, Infracost (CLI), OPA, Checkov | Gratuit, extensible, pas de lock-in de licence, communauté | Coût d'**exploitation** et de maintenance interne, support communautaire |
| **Interne (build)** | Scripts, Functions, notebooks, lakehouse FOCUS, dashboards maison | Besoin très spécifique, maîtrise totale | **Dette**, dépendance à quelques personnes, time to value |

- Quatrième option du Framework : **service professionnel** (formation, conseil, services managés) ; attention à la **dépendance**, capitaliser le savoir.
- Bases build/buy/native et grille pondérée : fiche FOCP [Outils et voisins](../../../03-finops-practitioner/topics/06-manage-finops-practice/04-tools-and-neighbors.md).

### Couches d'une chaîne FinOps as code

| Couche | Natif Azure | Natif AWS | Natif GCP | Open source / multi-cloud |
|---|---|---|---|---|
| Données | Exports Cost Management (FOCUS) | Data Exports (FOCUS) | Export BigQuery | Lakehouse sur **FOCUS** |
| Politique runtime | Azure Policy | SCP, tag policies, Config | Organization Policy | — |
| Politique IaC | PSRule for Azure | Hook CloudFormation (tag policies) | — | OPA/Conftest, Checkov, Sentinel (commercial) |
| Coût dans la PR | — | — | — | **Infracost** |
| Remédiation | Policy remediation, Automation, Functions | Config + SSM, Lambda, Budgets actions | Cloud Run functions | **Cloud Custodian** |
| Kubernetes | Add-on d'analyse des coûts AKS (bâti sur OpenCost) | *Split cost allocation data* pour EKS | *GKE cost allocation* (export BigQuery détaillé) | **OpenCost** |
| Plateforme data | Compute policies, tables système | — | — | Voir [08-outils](../06-azure-databricks-finops/08-outils.md) |

## Trois outils open source : OpenCost, Custodian, Infracost
### OpenCost

| Élément | Détail |
|---|---|
| Rôle | Mesure et **allocation des coûts Kubernetes** (par namespace, déploiement, label, pod) et coûts cloud associés |
| Statut | Projet **CNCF** accepté en juin 2022, **Incubating** depuis le 25 octobre 2024 ; issu de Kubecost |
| Usage FinOps | Showback / chargeback par équipe sur un cluster partagé, détection des requêtes surdimensionnées |
| Limites | À exploiter soi-même ; la qualité dépend des **requests/limits** et des labels |

Allocation Kubernetes détaillée : [06-kubernetes](../01-comprendre-couts-allocation/06-kubernetes.md) et optimisation : [07-kubernetes](../02-optimisation-usage/07-kubernetes.md).

### Cloud Custodian

| Élément | Détail |
|---|---|
| Rôle | Moteur de **règles YAML** : `resource` + `filters` + `actions` ; AWS, Azure, GCP, Kubernetes |
| Statut | Projet **CNCF Incubating** (accepté en juin 2020, Incubating depuis septembre 2022) |
| Exécution | `pull` (lancé à la demande ou par un ordonnanceur) ; AWS : `periodic`, `cloudtrail`, `config-rule`, `ec2-instance-state`… ; Azure : `azure-periodic`, `azure-event-grid` ; GCP : `gcp-audit`, `gcp-periodic` |
| Atouts FinOps | Un **seul langage** multi-cloud, `--dryrun`, cycle `mark-for-op`, filtres `offhour`/`onhour`, `cost`, `advisor-recommendation`, actions `notify`, `snapshot`, `delete` |
| Limites | Détection **après** la création (sauf mode événementiel), ne remplace pas la politique runtime qui **refuse** |

Exemples complets : [06-remediation](06-remediation.md).

### Infracost

| Élément | Détail |
|---|---|
| Rôle | *« shifts cloud costs left »* : coût des changements IaC dans la **PR**, l'IDE ou un agent de code |
| IaC | Terraform, CloudFormation, AWS CDK |
| CLI | `infracost scan`, `policies`, `guardrails`, `price` ; `breakdown`, `diff`, `comment` = CLI historique, absente de la référence actuelle |
| Infracost Cloud | **Guardrails** de coût (montant, %, seuil total ; notifier, commenter, bloquer), **FinOps policies** (régions, types préférés), **tagging policies**, suivi du coût évité |
| Données envoyées | Analyse locale ; *« No cloud credentials or secrets are sent to the API »* |

Usage en pipeline : [05-ci-cd](05-ci-cd.md).

### Moteurs de politique

| Outil | Licence / modèle | Cible |
|---|---|---|
| **OPA** (Rego) + **Conftest** | Open source (OPA est un projet CNCF) | Tout document structuré (plan Terraform, Kubernetes, YAML) |
| **Checkov** | Open source | IaC multi-format, checks intégrés |
| **Sentinel** | Inclus dans HCP Terraform / Terraform Enterprise | Runs Terraform |
| **PSRule for Azure** | Open source (Microsoft) | ARM, Bicep |

## Critères de choix et rôle de FOCUS
### Critères officiels et rôles

| Critère (Framework) | Question d'ingénieur |
|---|---|
| **Functionality** | Couvre-t-il nos clouds, SaaS, Kubernetes, IA ? Détecte-t-il **et** agit-il ? |
| **Integration complexity** | API, SSO, CI/CD, ITSM, ChatOps ; effort d'onboarding (souvent **sous-estimé**, avertissement officiel) |
| **Cost** | Licence + intégration + exploitation = **coût complet** (Finance) |
| **Scalability** | Milliers de comptes, millions de lignes de facturation, multi-tenant |
| **Sustainability** | Viabilité à long terme, communauté, éditeur, roadmap |
| **Interoperability / open standards** | Lit et écrit **FOCUS** ? Export complet des données ? |

- Procurement : contrats avec **accès aux données, interopérabilité, standards ouverts, stratégies de sortie**.
- Engineering : faisabilité, sécurité, conformité, intégrations sûres.
- Pas de réponse dogmatique : ni « toujours acheter » ni « toujours construire » ; la grille pondérée et le ROI tranchent.

### Pourquoi FOCUS est un critère d'outillage
- **Normalise** les données de facturation entre fournisseurs : une automatisation ou un rapport écrit une fois fonctionne pour tous.
- Réduit l'**effort d'intégration** et le **lock-in** : changer d'outil ne casse pas le modèle de données.
- FOCUS est un **format de données**, pas un levier tarifaire, et il ne remplace pas la stratégie de tags : il **transporte** les tags.
- Spécification et colonnes : [04-focus](../01-comprendre-couts-allocation/04-focus.md).

### Exemple de calcul : ROI d'un outil
- Outil tiers : 90 k€/an de licence + 40 k€ d'intégration la première année + 0,3 ETP d'exploitation (30 k€) = **160 k€** la première année.
- Bénéfices attribuables mesurés à 12 mois : 250 k€ d'économies (gaspillage supprimé) + 80 k€ de **coût évité** (PR bloquées par guardrails) = **330 k€**.
- ROI = (330 − 160) / 160 = **106 %**. ROI projeté dans le business case : 150 %. En Run, on **documente l'écart** (adoption plus lente que prévu) et on réévalue. Savings et cost avoidance se comptent séparément : [06-savings-vs-avoidance](../../../03-finops-practitioner/topics/04-quantify-business-value/06-savings-vs-avoidance.md).

### Exemple : open source « gratuit »
- Cloud Custodian : 0 € de licence, mais 0,5 ETP pour écrire, tester, exploiter les règles et le mailer (50 k€/an) + infrastructure négligeable.
- Comparé à un tiers à 60 k€/an qui couvre le même besoin avec support : l'écart est faible, la décision se fait sur la **flexibilité** et les **compétences internes**, pas sur la licence seule.

### Ce qu'aucun outil ne fait à votre place

| Besoin | Pourquoi l'outil ne suffit pas |
|---|---|
| Définir la politique | L'outil applique une règle ; la règle vient de *Governance, Policy & Risk* et des personas |
| Choisir la valeur d'un tag métier | Il faut la connaissance du propriétaire |
| Décider d'un engagement | Décision financière irréversible, contexte de roadmap |
| Faire agir les équipes | Adoption, formation (*Education & Enablement*), sponsor |
| Refuser un appel API hors CI | Seule la politique **native** du fournisseur le peut |

## Sélectionner un outil : démarche

| Étape | Contenu | Personas |
|---|---|---|
| 1. Besoins | Capabilities à outiller, Scopes (cloud, SaaS, Kubernetes, IA), contraintes de sécurité | Practitioner, Engineering, Finance, Product |
| 2. Marché | Natif, tiers (FinOps Landscape), open source, interne | Practitioner, Procurement |
| 3. Grille | Critères officiels **pondérés avant** la notation, preuve de concept sur des données réelles | Toutes |
| 4. Contrat | Accès aux données, export **FOCUS**, interopérabilité, sortie | Procurement, Legal |
| 5. Décision documentée | Recommandation, justification, **ROI projeté**, critères de succès | Leadership valide |
| 6. Revue post-implémentation | ROI **réel** vs projeté, adoption par persona, time to value | Practitioner, Finance |

### Grille pondérée : outil de remédiation (illustratif)
Notes de 1 à 5 ; contexte : 2 clouds, 300 comptes et souscriptions, équipe plateforme de 6 personnes à l'aise en YAML.

| Critère | Poids | Natifs (Policy + Config + scripts) | Cloud Custodian | Plateforme tierce |
|---|---|---|---|---|
| Functionality (multi-cloud, actions) | 30 % | 3 | 4 | 5 |
| Integration complexity (5 = simple) | 20 % | 3 | 3 | 4 |
| Cost (5 = moins cher, coût complet) | 20 % | 4 | 4 | 2 |
| Scalability | 15 % | 4 | 4 | 4 |
| Sustainability / standards ouverts | 15 % | 3 | 4 | 3 |
| **Score** | 100 % | **3,35** | **3,8** | **3,75** |

Calcul Custodian : 0,3×4 + 0,2×3 + 0,2×4 + 0,15×4 + 0,15×4 = 1,2 + 0,6 + 0,8 + 0,6 + 0,6 = **3,8** ; tiers : 1,5 + 0,8 + 0,4 + 0,6 + 0,45 = **3,75** ; natifs : 0,9 + 0,6 + 0,8 + 0,6 + 0,45 = **3,35**. Écart faible entre Custodian et le tiers : la décision se justifie par les compétences internes et se **réévalue** à 12 mois. Les natifs restent indispensables pour le **refus au runtime**.

## Registre des automatisations
Chaque automatisation en production est inscrite dans un **inventaire** (sortie officielle de la capability : inventaire des outils et services). Sans lui, conflits et angles morts.

| Champ | Exemple |
|---|---|
| Nom et objectif | `stop-dev-nightly` : arrêter les VM `env=dev` à 19 h |
| Propriétaire | Équipe plateforme, contact d'astreinte |
| Politique rattachée | POL-07 « hors-prod éteint hors heures ouvrées » |
| Déclencheur et périmètre | Cron 19 h, MG *NonProd* |
| Outil et identité | Custodian `azure-periodic`, identité managée avec rôle limité |
| Exclusions | Tag `schedule=off` (revu chaque trimestre) |
| Mode | Automatique (passé en auto le 2027-03-01 après FPR < 2 %) |
| Interactions connues | Auto-réparation désactivée pour `env=dev` |
| KPIs | Coût inactif évité, opt-out, incidents |

## Tableaux de comparaison / de décision

| Situation | Choix probable |
|---|---|
| Mono-cloud, démarrage, peu de budget outil | **Natif** |
| Multi-cloud + SaaS, besoin de vue unifiée rapide | **Buy** (après analyse documentée) |
| Kubernetes multi-tenant à répartir par namespace | **OpenCost** (ou tiers qui l'intègre) |
| Politiques de nettoyage multi-cloud en YAML | **Cloud Custodian** |
| Coût visible dans la PR Terraform | **Infracost** |
| Règles identiques sur plans Terraform de plusieurs clouds | **OPA / Conftest** |
| Refuser une création non conforme quel que soit le canal | **Natif runtime** (Azure Policy, SCP, org policy) |
| Besoin unique, compétences data internes (ex. lakehouse FOCUS) | **Build** sur standards ouverts |
| Dans tous les cas | Décision **documentée**, ROI projeté puis réel, réévaluée |

| Famille | Coût de licence | Coût d'exploitation | Lock-in | Time to value |
|---|---|---|---|---|
| Natif | Nul ou faible | Faible | Fournisseur cloud | Rapide |
| Tiers | Élevé | Faible à moyen | Éditeur (à contractualiser) | Rapide |
| Open source | Nul | **Moyen à élevé** | Faible | Moyen |
| Interne | Nul | **Élevé** | Compétences internes | Lent |

## Pièges d'examen
- Choisir l'outil au **prix de licence** seul : ignorer intégration, exploitation, coût complet.
- « Open source = gratuit » : le coût d'exploitation et de maintenance est réel.
- Laisser **chaque équipe** choisir son outil : données incohérentes, coûts dupliqués.
- Oublier les **clauses de sortie** et d'accès aux données dans le contrat (rôle de Procurement).
- Croire que FOCUS **baisse les prix** ou **remplace les tags**.
- Penser qu'un outil tiers dispense de la **politique runtime** native : seul le fournisseur cloud refuse l'appel API.
- Acheter un outil au jour 1 : sponsor, objectifs et visibilité avec le **natif** d'abord.
- Confondre OpenCost (coûts **Kubernetes**) et Infracost (coût des changements **IaC**).

## Questions flash
1. Les trois options que le Framework demande de comparer ?
<details><summary>Réponse</summary>

**Outils natifs** du fournisseur, **solutions commerciales tierces**, **automatisation interne**.
</details>

2. Critères officiels d'évaluation d'une automatisation ?
<details><summary>Réponse</summary>

*Functionality, integration complexity, cost, scalability, sustainability* (+ interopérabilité et standards ouverts).
</details>

3. Rôle et statut d'OpenCost ?
<details><summary>Réponse</summary>

Allocation des coûts **Kubernetes** ; projet **CNCF Incubating** depuis octobre 2024.
</details>

4. Quel outil pour des règles de nettoyage multi-cloud en YAML ?
<details><summary>Réponse</summary>

**Cloud Custodian**.
</details>

5. Quel outil pour voir le coût d'un changement Terraform dans la PR ?
<details><summary>Réponse</summary>

**Infracost**.
</details>

6. Pourquoi FOCUS est-il un critère de sélection ?
<details><summary>Réponse</summary>

Il **normalise** les données de facturation entre fournisseurs : moins d'intégration, automatisations réutilisables, moins de lock-in.
</details>

7. Clauses que Procurement doit obtenir ?
<details><summary>Réponse</summary>

**Accès aux données**, **interopérabilité**, **standards ouverts**, **stratégies de sortie**.
</details>

8. Marqueur Run de *Automation, Tools & Services* pour l'outillage ?
<details><summary>Réponse</summary>

Analyse détaillée et **documentée** pour tout investissement important, **ROI réel comparé au projeté**, réévaluation continue face au marché.
</details>

9. 160 k€ investis, 330 k€ de bénéfices : ROI ?
<details><summary>Réponse</summary>

(330 − 160) / 160 ≈ **106 %**.
</details>

10. Un outil tiers peut-il remplacer Azure Policy ou les SCP ?
<details><summary>Réponse</summary>

Non pour le **refus au runtime** : seul le fournisseur cloud bloque l'appel API ; le tiers détecte, rapporte, recommande ou agit après coup.
</details>

## Sources
- https://www.finops.org/framework/capabilities/automation-tools-services/ — comparaison natif / tiers / interne, critères, maturité, KPIs ROI
- https://www.finops.org/landscape/ — paysage des outils et services
- https://www.cncf.io/blog/2024/10/31/opencost-advances-to-the-cncf-incubator/ — OpenCost Incubating
- https://www.cncf.io/projects/opencost/ — dates d'acceptation (juin 2022) et d'incubation (octobre 2024)
- https://www.opencost.io/docs/ — périmètre d'OpenCost
- https://www.cncf.io/projects/cloud-custodian/ — Cloud Custodian Incubating (juin 2020, septembre 2022)
- https://learn.microsoft.com/en-us/azure/aks/cost-analysis — add-on d'analyse des coûts AKS (OpenCost)
- https://docs.aws.amazon.com/eks/latest/userguide/cost-monitoring-aws.html — split cost allocation data EKS
- https://docs.cloud.google.com/kubernetes-engine/docs/how-to/cost-allocations — GKE cost allocation
- https://cloudcustodian.io/docs/azure/advanced/azurefunctions.html — modes Azure
- https://cloudcustodian.io/docs/aws/lambda.html — modes AWS et GCP listés dans la documentation
- https://www.infracost.io/docs/ — IaC supportés, données envoyées
- https://www.infracost.io/docs/features/cli_commands/ — CLI actuelle
- https://www.infracost.io/docs/infracost_cloud/guardrails/ — guardrails de coût
- https://docs.cloud.google.com/compute/docs/access/custom-constraints — Organization Policy Service sans frais (page des contraintes custom)
- https://focus.finops.org/ — spécification FOCUS
