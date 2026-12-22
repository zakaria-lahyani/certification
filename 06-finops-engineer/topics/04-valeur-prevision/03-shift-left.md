# Shift left : estimer avant de déployer — FinOps Certified Engineer
> Fiche détaillée du sujet « Shift left » de la mind map de [04 — Valeur, estimation et prévision](../04-valeur-prevision.md). Domaine officiel : **Data-Driven Decision Making** (thème du cours FCE) ; capability *Planning & Estimating* du domaine Framework *Quantify Business Value*, avec *Automation* pour l'outillage en CI.

## L'essentiel en 5 lignes
- **Principe** : chiffrer coût et valeur **avant** de construire, quand changer coûte le moins : conception, revue d'architecture, pull request.
- **Planning & Estimating** : estimation exploratoire d'un workload qui n'existe pas encore, portée surtout par Engineering avec le FinOps ; elle alimente le Forecasting.
- **Shift-Left FinOps** n'est **pas une capability** : c'est un pattern qui applique plus tôt Planning & Estimating, Governance et Automation.
- **Le diff de coût vit dans la PR** : l'outil IaC (ex. Infracost) voit les ressources déclarées, pas l'usage, et part des prix publics.
- **Maturité** : Crawl, estimation ponctuelle ; Walk, modèle refait à chaque gate ; Run, une estimation avec fourchette et confiance suit la décision.

## Définitions et place dans le cycle

### Ce que dit le Framework
- Planning & Estimating : estimer ce qu'un workload peut **coûter** et ce qu'il peut **rapporter** (y compris opportunités d'automatisation, de durabilité, d'optimisation) dans un modèle technologique donné, avant sa construction.
- Portage : surtout les personas **Engineering**, soutenues par le FinOps ; Engineering **mène** l'estimation dans son périmètre ; Product, Finance ou Leadership interviennent pour les estimations importantes, complexes ou qui demandent un budget d'essai.
- Responsabilités **Engineering** : estimer l'**impact coût des changements de code et de configuration** ; savoir quels scénarios considérer et quand une nouvelle estimation modifie une prévision existante ; obtenir l'approbation pour les changements qui affectent la dépense ou les budgets ; concevoir l'infrastructure en pensant coût, optimisation et carbone.
- Sorties : estimations de coût, de carbone et de délai **par scénario**, recommandations comparant les scénarios, risques et **niveaux de confiance**, scorecard de qualité des données.
- Page *Shift-Left FinOps* : ramener coût, valeur, conception, propriété et mesures de succès **dans les décisions tôt** ; on peut commencer à **un seul point de décision** (priorisation produit, renouvellement de contrat) ; attention, bloquer les développeurs **au mauvais moment** provoque rejet et ressentiment.
- Bases Practitioner : [fiche FOCP Planning & Estimating](../../../03-finops-practitioner/topics/04-quantify-business-value/01-planning-estimating.md).

### Où se place chaque contrôle dans le SDLC

| Étape | Contrôle coût | Outil / artefact | Qui |
|---|---|---|---|
| Idéation, priorisation | Estimation grossière en fourchette, coût unitaire cible, *affordability* | Calculateur public, comparaison avec un système similaire | Product + Engineering |
| Conception, revue d'architecture | **Cost model** (coût initial, run rate, coûts récurrents) ; options comparées ; decision record | Azure WAF CO:02, AWS Well-Architected (pilier Cost), calculateurs | Architecte, FinOps |
| PoC / trial run | Valider les **compteurs de facturation** des gros postes (WAF CO:06) | Environnement éphémère en IaC, export de coût | Engineering |
| Code (IDE) | Prix des ressources pendant l'écriture de l'IaC | Extension IDE Infracost, `infracost price` | Développeur |
| **Pull request / CI** | **Diff de coût** commenté ; politiques (tags, SKU interdits) ; seuil d'approbation si +X €/mois | Infracost en CI (GitHub Actions, GitLab CI, Azure DevOps), policy as code | Reviewer, plateforme |
| Release gate, déploiement | Tags obligatoires, budget créé avec la ressource, limites | Azure Policy, budgets en IaC | Plateforme |
| Run | Budgets *actual* et *forecasted*, anomalies, unit cost au quotidien | Cost Management, dashboards | Équipe propriétaire |
| Feedback | **Estimé vs réel**, recalibrage, CPI | Registre d'estimations | FinOps + Engineering |

Garde-fous et gates en CI/CD : [Guardrail ou gate](../05-automatisation-gouvernance/04-guardrail-ou-gate.md), [CI/CD](../05-automatisation-gouvernance/05-ci-cd.md), [Policy as code](../05-automatisation-gouvernance/03-policy-as-code.md).

## Techniques d'estimation et calculateurs

### Techniques d'estimation du Framework

| Technique | Bon pour | Limite |
|---|---|---|
| **Calculateurs** (fournisseur, tiers) | Substituer un service par un autre | Pas pour une application entière ou un environnement qui n'existe pas encore |
| **Calculateurs carbone** | Empreinte **actuelle** (outils fournisseurs ou tiers) | Ne projettent pas l'empreinte future |
| **Application similaire** | Point de départ quand les architectures sont homogènes | Point de départ, pas estimation finale ; exige un système comparable |
| **Extrapolation des coûts passés** | Changement isolé dans un gros système | Pas pour un système nouveau |
| **Phasage** (*expectations of future plans*) | Ressources lancées progressivement | Évite de surestimer la dépense initiale |
| **Trial run** | Très réaliste ; teste aussi les scripts de déploiement | Coûte un peu ; financement R&D ou budget existant (la Finance peut financer l'essai) |

### Calculateurs fournisseurs
- **Azure Pricing Calculator** : coût horaire ou mensuel par service et région à partir des prix publics ; estimation exportable et partageable. **TCO Calculator** : comparer on-prem vs Azure.
- **AWS Pricing Calculator** : version publique (calculator.aws, sans compte, gratuite) et version **dans la console** (GA mai 2025, avec vos remises et engagements) :
  - *Workload estimate* : usage **incrémental** à modéliser ; ne modélise pas les engagements ; **gratuit**.
  - *Bill estimate* : part du dernier *anniversary bill* (usage **et** engagements existants) + un *bill scenario* ; réservé aux comptes de gestion et autonomes ; **5 gratuits par mois**, puis **2 $** l'estimation.
  - Taux : *before discount* (on-demand public) ou *after discount* (vos remises).

### Calcul : phasage
Un service atteint 10 000 €/mois à pleine charge ; lancement à 20 % du trafic le mois 1, 50 % le mois 2, 100 % le mois 3.
- Estimation naïve du trimestre : 3 × 10 000 = **30 000 €**.
- Estimation phasée : 2 000 + 5 000 + 10 000 = **17 000 €** (−43 %).
- Le phasage s'applique aux ressources **à la consommation** ; une base de données provisionnée coûte souvent son plein tarif dès le mois 1.

## Revue d'architecture et cost model

### Le cost model (Azure WAF CO:02)
- Recommandation : *« Create and maintain a cost model »* qui estime le **coût initial**, les **run rates** et les **coûts récurrents** ; négocier un budget qui couvre le modèle avec une **marge** pour les dépenses imprévues.
- Contenu : composants clés (serveurs, bases, réseau, licences), caractéristiques du workload, exigences (performance, scalabilité, observabilité, sauvegarde, DR), **services de support** souvent oubliés (monitoring, sécurité, gouvernance), modèle de facturation (consommation, engagement, Spot), coûts de fiabilité et d'exploitation.
- Relier le modèle aux **cost drivers** (volume d'usage, clients servis, capacité de stockage) par des formules, et aux métriques business (coût par client, par transaction).
- Exemple Microsoft pour un workload neuf : objectif de revenu quotidien 100 000 $ ÷ panier moyen 100 $ = **1 000 visiteurs par jour** à supporter ; on dimensionne à partir de là.
- Revoir le modèle **avant et après** chaque changement de conception.

### Autres checklists utiles en revue

| Code WAF | Recommandation | Usage en shift-left |
|---|---|---|
| CO:03 | Collecter les coûts **quotidiens** ; coûts incurred et amortis, tendances, prévisions ; alertes et anomalies | Prévoir la donnée avant le go-live |
| CO:04 | Garde-fous : release gates, politiques, limites de ressources, contrôles d'accès | Placer les gates |
| CO:06 | Aligner l'usage sur les incréments de facturation ; **PoC** pour valider les compteurs des gros postes | Trial run ciblé |

### Bonnes pratiques d'estimation
- Donner une **fourchette** et un **niveau de confiance** (Run), pas un chiffre unique.
- Inclure : tarifs réels (remises), coûts partagés et support, **egress**, licences, environnements hors prod, objectifs carbone.
- Lister les **hypothèses** (volumes, runs par jour, rétention) : ce sont elles qu'on vérifiera au feedback.
- Comparer au moins deux options et consigner le choix dans un decision record ([Décider](06-decider.md)).

## Diff de coût IaC dans la pull request

### Principe
- L'estimation est produite **avant le merge**, au moment où changer coûte le moins ; le commentaire de PR affiche le **delta de coût mensuel**, les violations de politiques FinOps et les problèmes de tags.
- Seuil d'approbation : par exemple, revue FinOps obligatoire si le delta dépasse **+500 €/mois** ou **+10 %** du coût du projet (seuils internes, à définir).
- Le chiffre évité est une **cost avoidance** potentielle, à reporter séparément des savings ([Décider](06-decider.md)).

### Limites de l'estimation sur l'IaC
- Elle voit les **ressources déclarées**, pas l'**usage** : egress, transactions de stockage, DBU consommés, requêtes serverless exigent des hypothèses d'usage.
- Elle part des **prix publics** par défaut, pas forcément des remises négociées.
- Elle ignore ce qui n'est pas en IaC (création manuelle, SaaS, Marketplace).
- Elle ne dit rien de la **valeur** : un +500 €/mois peut être le bon choix.
- Ce n'est **pas une prévision** : la prévision part des données réelles amorties et des drivers ([Prévision](04-prevision.md)).

### Calcul : diff de PR
Le premier commit d'une PR ajoute **+2 000 €/mois** (cluster sur-dimensionné et disques Premium). Après revue, le développeur passe à une taille inférieure et à des disques Standard SSD : delta final **+500 €/mois**.
- Avoidance = 2 000 − 500 = **1 500 €/mois**, soit **18 000 €/an**, à documenter avec la baseline de 2 000 € (capturée **avant** l'action) et à valider après coup.
- La facture existante n'a pas baissé : ce n'est **ni** une réduction du run rate **ni** une économie.

## Infracost en pratique (approfondissement)
Outil de référence du marché pour le diff de coût en PR.

| Élément | Doc Infracost (déc. 2026) |
|---|---|
| Formats | **Terraform**, Terragrunt, CloudFormation, AWS CDK, plan JSON Terraform (`terraform show -json`) ; **Bicep et ARM non listés** |
| Clouds | AWS, Azure, Google Cloud |
| Commandes | `infracost setup` (authentification, éditeur, CI), `infracost scan` (analyse d'un projet), `infracost inspect` (requêtes sur le dernier scan), `infracost price` (prix d'un extrait IaC) ; Infracost **2.0** a refondu la CLI |
| Identifiants cloud | Aucun : l'outil parse le code, aucun secret envoyé à l'API |
| CI | Guides pour GitHub Actions, GitLab CI, Azure DevOps ; commentaire automatique de PR |
| Usage | Coûts à l'usage marqués `*` ; valeurs par défaut prévues pour afficher environ **5 $/mois** par coût d'usage ; surcharge via `infracost-usage.yml` (référencé dans `infracost.yml` par `usage_file`) ou via Infracost Cloud (payant) |

Workflow historique (CLI 0.10, encore très présent dans les tutoriels et pipelines) :
```bash
# Branche principale : baseline
infracost breakdown --path . --format json --out-file infracost-base.json
# Branche de travail : diff par rapport à la baseline
infracost diff --path . --compare-to infracost-base.json
```

Fichier d'usage (extrait) :
```yaml
# infracost-usage.yml
version: 0.1
resource_type_default_usage:
  azurerm_storage_account:
    storage_gb: 2000
    monthly_data_retrieval_gb: 500
resource_usage:
  azurerm_storage_account.landing:
    storage_gb: 8000
```
Les clés d'usage diffèrent selon le type de ressource : la page *Usage-based resources* de la doc Infracost les liste.

## Trial run mesuré

### Méthode
1. Créer l'environnement en **IaC** (aussi un test des scripts de déploiement).
2. Le faire tourner brièvement (le Framework cite **1 à 3 jours** comme exemple) avec une charge représentative (rejouer un échantillon de données réelles).
3. Taguer toutes les ressources (`trial=orders-v2`) pour isoler le coût.
4. Attendre la clôture des données de coût (Azure : en général 8 à 24 h, jusqu'à 72 h en pay-as-you-go), puis lire le coût par compteur.
5. **Détruire** l'environnement et extrapoler.
- Financement : R&D ou budget existant ; un petit coût est engagé.

### Calcul d'extrapolation
Trial de 3 jours : **180 €** au total, dont 30 € de mise en place le jour 1 (chargement initial).
- Coût récurrent = (180 − 30) ÷ 3 = **50 €/jour** → **1 500 €/mois** (30 jours).
- Volume traité pendant le trial : 1,5 To/jour → coût unitaire = 50 ÷ 1,5 ≈ **33,3 €/To**.
- Volume prévu en prod : 2 To/jour → 2 × 33,3 × 30 ≈ **2 000 €/mois**, à confronter au cost model (et au constat que certaines parts sont fixes).
- Le trial révèle aussi les compteurs inattendus (transactions de stockage, logs) que le calculateur ne montrait pas : c'est l'objet de WAF CO:06.

## Comparer l'estimé au réel

### Boucle de feedback
- Run : estimations reliées à une **source unique de vérité** avec flux automatisés ; elles alimentent les prévisions rolling et driver-based ; la **même estimation** suit la décision de gate en gate.
- Walk : estimations au niveau service, couvrant l'optimisation tarifaire et le carbone, **revues régulièrement pour leur exactitude**.
- Registre d'estimations : id, date, scénario, fourchette, confiance, hypothèses, réel à M+1 et M+3, écart.

### Calcul d'écart
Estimation : 4 500 à 5 500 €/mois (centre 5 000 €, confiance haute). Réel à M+3 : **5 600 €**.
1. Écart au centre (convention de la KPI Library, référence au dénominateur) : (5 000 − 5 600) ÷ 5 000 = **−12 %**.
2. Hors fourchette : analyser les hypothèses. Volume réel 175 To au lieu de 160 : effet volume = 15 × 31,25 = **469 €** ; reste ≈ 131 € d'effet tarif ou efficacité.
3. CPI à M+3 : coût unitaire attendu 31,25 €/To, réel 5 600 ÷ 175 = 32 €/To → % Complete = 31,25 ÷ 32 = 97,7 % → Earned Value = 5 000 × 0,977 ≈ 4 883 € → CPI = 4 883 ÷ 5 600 ≈ **0,87** (formule CPI : [Unit economics](01-unit-economics.md)).
4. Action : recalibrer le modèle (volume et coût unitaire), documenter dans le decision record.

### Maturité Planning & Estimating

| Niveau | Estimation |
|---|---|
| **Crawl** | Patterns simples ; un seul propriétaire produit une estimation **ponctuelle**, grossière, sans méthode ni registre partagé ; surtout manuelle ; carbone via les outils fournisseurs |
| **Walk** | Patterns et techniques variés ; **modèle commun par gate**, mais refait à chaque gate ; niveau service ; optimisation tarifaire et cibles carbone incluses ; revue régulière de l'exactitude |
| **Run** | Méthode partagée et registre léger portant **une** estimation de gate en gate, avec **fourchette et confiance** ; coûts partagés, plateforme, support et durabilité inclus ; alimente les prévisions rolling et driver-based ; flux automatisés |

## Tableaux de comparaison et de décision

| Besoin | Outil ou technique |
|---|---|
| Remplacer un SKU de base de données par un autre | Calculateur |
| Nouvelle application, architecture standard de l'entreprise | Application similaire |
| Ajouter un index ou un cache dans un gros système existant | Extrapolation des coûts passés |
| Lancement progressif sur 3 mois | Phasage |
| Gros poste de coût mal compris (compteurs) | Trial run / PoC |
| Changement d'infrastructure dans un dépôt Terraform | Diff de coût en PR |
| Estimer une facture complète avec engagements (AWS) | Bill estimate |

| Estimation IaC | Prévision |
|---|---|
| Ressources déclarées | Usage réel et drivers |
| Prix publics par défaut | Coûts amortis et remisés (Run) |
| Avant le merge | En continu sur une période |
| Sert à décider | Sert de base au budget |

## Pièges d'examen
- Shift-left = chiffrer **pendant la conception et la PR**, pas analyser la facture après coup.
- Shift-Left FinOps n'est **pas une capability** : c'est un pattern qui applique les capabilities plus tôt.
- Le calculateur ne convient pas à un environnement entier qui n'existe pas encore ; l'extrapolation ne convient pas à un système neuf.
- Une estimation Infracost n'est pas une prévision : elle ignore l'usage réel et les remises négociées.
- Infracost ne lit pas Bicep/ARM (formats listés : Terraform, Terragrunt, CloudFormation, CDK).
- Le delta évité en PR est de l'**avoidance**, pas des savings ni une réduction du run rate.
- Run ≠ « plus d'estimations » : c'est **une** estimation qui suit la décision, avec fourchette et confiance.
- Oublier egress, licences, environnements hors prod et services de support (monitoring, sécurité) dans le cost model.
- Bloquer une PR sans seuil clair ni explication : effet contre-productif (moment de blocage mal choisi).

## Questions flash
1. Qui porte *Planning & Estimating* ?
<details><summary>Réponse</summary>

Surtout les personas Engineering, soutenues par le FinOps ; Product, Finance ou Leadership s'ajoutent pour les estimations importantes ou complexes.
</details>

2. Shift-Left FinOps est-il une capability ?
<details><summary>Réponse</summary>

Non : un pattern pour appliquer plus tôt les capabilities existantes (Planning & Estimating, Governance, Automation).
</details>

3. Technique adaptée à un changement isolé dans un gros système existant ?
<details><summary>Réponse</summary>

Extrapolation des coûts passés.
</details>

4. Durée de trial run suggérée par le Framework ?
<details><summary>Réponse</summary>

Brièvement, « peut-être 1 à 3 jours » (exemple du Framework), puis destruction ; souvent en IaC.
</details>

5. Trois composantes d'un cost model selon WAF CO:02 ?
<details><summary>Réponse</summary>

Coût initial, run rates, coûts récurrents ; plus une marge pour l'imprévu dans le budget.
</details>

6. Formats IaC supportés par Infracost ?
<details><summary>Réponse</summary>

Terraform, Terragrunt, CloudFormation, AWS CDK (et plan JSON Terraform) ; pas Bicep.
</details>

7. Deux limites d'une estimation IaC ?
<details><summary>Réponse</summary>

Ne voit pas l'usage (egress, transactions, DBU) et part des prix publics ; ignore aussi ce qui n'est pas en IaC et la valeur.
</details>

8. PR passée de +2 000 à +500 €/mois avant merge : comment reporter 1 500 € ?
<details><summary>Réponse</summary>

Cost avoidance, avec la baseline de 2 000 € documentée avant l'action et une validation après coup.
</details>

9. Walk vs Run en estimation ?
<details><summary>Réponse</summary>

Walk : modèle commun par gate mais refait à chaque gate ; Run : une seule estimation suit la décision, avec fourchette et confiance, comparée au réel.
</details>

10. Coût d'un *bill estimate* AWS ?
<details><summary>Réponse</summary>

5 gratuits par mois, puis 2 $ l'estimation ; les workload estimates sont gratuits.
</details>

## Sources
- https://www.finops.org/framework/capabilities/planning-estimating/ — définition, techniques, maturité, responsabilités Engineering, CPI
- https://www.finops.org/topic/shift-left-finops/ — définition, pattern et non capability, point de départ unique, mauvais moment de blocage
- https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/checklist — CO:02, CO:03, CO:04, CO:06
- https://learn.microsoft.com/en-us/azure/well-architected/cost-optimization/cost-model — contenu du cost model, exemple 1 000 visiteurs
- https://docs.aws.amazon.com/cost-management/latest/userguide/pc-concepts.html — workload estimate, bill estimate, taux
- https://aws.amazon.com/aws-cost-management/aws-pricing-calculator/pricing — 5 bill estimates gratuits, 2 $ ensuite
- https://www.infracost.io/docs/ — formats, `setup`, `scan`, CI, commentaires de PR
- https://github.com/infracost/infracost — Infracost 2.0, `inspect`, formats
- https://www.infracost.io/docs/features/usage_based_resources/ — coûts d'usage, `infracost-usage.yml`, défaut ~5 $/mois
- https://www.infracost.io/blog/infracost-diff — workflow historique `breakdown` / `diff --compare-to`
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/understand-cost-mgt-data — délais des données de coût

Contenu paraphrasé du FinOps Framework (FinOps Foundation, CC BY 4.0).
