# Partnerships : travailler avec les partenaires — FinOps Certified Engineer
> Fiche détaillée du sujet « Partnerships » de la mind map de [03 — Optimiser le tarif](../03-optimisation-tarif.md). Domaine officiel : **Partnerships** (thème du cours) ; capabilities **Rate Optimization** (bloc *Support negotiated discounts*, domaine *Optimize Usage & Cost*) et **Intersecting Disciplines** (domaine *Manage the FinOps Practice*).

## L'essentiel en 5 lignes
- **Principe** : l'engineer ne signe pas les contrats, il les rend **crédibles** : prévisions, roadmap et contraintes que Procurement transforme en engagement sans shortfall.
- Partenaires externes : **account team**, **TAM / support**, **éditeurs d'outils**, **MSP / CSP** ; partenaire communautaire : la **FinOps Foundation** (Framework, FOCUS, certifications).
- Partenaires internes : **Procurement**, **Finance** et les disciplines d'*Intersecting Disciplines* (ITFM, ITAM, ITSM, sécurité, architecture, plateforme, SRE, portefeuille).
- Le fournisseur est un **partenaire, pas un arbitre neutre** : valider ses recommandations (quantité, terme, montant de commit) avec ses données et sa roadmap.
- Contrats : **AWS Private Pricing** (dès 500 000 $/an), **MACC**, commit Google ; les achats **Marketplace** éligibles comptent dans l'engagement ; les **crédits** expirent.

## Vue d'ensemble

| Partenaire | Apporte | Ce que l'engineer lui fournit / en attend |
|---|---|---|
| **Account team** du fournisseur | Roadmap produits (souvent sous NDA), revues d'architecture, programmes de migration et crédits, prix privés | Plans d'architecture, vagues de migration, besoins de capacité ; challenger les recommandations |
| **TAM / support** | Escalade, revues de coût et d'opérations, accès aux équipes produit | Incidents, demandes de quotas, retours produit |
| **Éditeurs d'outils FinOps** | Visibilité multi-cloud, recommandations, automatisation des achats d'engagements | Données (exports FOCUS), tags, intégration CI/CD ; vérifier le modèle de prix |
| **MSP / revendeurs / CSP** | Gestion déléguée, facturation, achat d'engagements pour le client | Accès aux données de facturation ; en CSP, échanges et remboursements via le partenaire |
| **Procurement** | Négociation, commits d'entreprise, renouvellements | Prévisions, croissance, flexibilité requise, risques |
| **Finance** | Budget, approbations, capex / opex, allocation des remises | Prévisions par produit, scénarios d'engagement |
| **ITAM / SAM** | Positions de licences (SA, BYOL, Hybrid Benefit) | Inventaire VMs et cœurs |
| **FinOps Foundation** | Framework, FOCUS, communauté, certifications | Retours d'expérience, contributions |

## Account team et TAM : les partenaires chez le fournisseur
### L'account team du fournisseur
- **Account manager** : relation commerciale, contrats, prix privés, programmes (migration, crédits) ; point d'entrée pour AWS Private Pricing (*« Reach out to your AWS Account Manager or AWS Resell Partner »*).
- **Solution architects** : revues d'architecture (piliers *Cost Optimization* des cadres *Well-Architected* AWS et Azure, et cadre d'architecture Google), choix de services, plans de migration.
- **Roadmap produits** : nouvelles générations d'instances, nouveaux savings plans (ex. Database Savings Plans AWS en décembre 2025, élargis à OpenSearch et Neptune Analytics en mars 2026), fins de vie. Information souvent sous **NDA** : elle change la décision 1 an / 3 ans.

### TAM et support
- Les plans de support avancés (AWS Enterprise Support, Microsoft Unified, Google Cloud Premium Support) donnent un interlocuteur technique dédié (**TAM**, *Technical Account Manager*), des revues périodiques et l'escalade ; le périmètre exact se lit dans le contrat de support.
- Demandes typiques de l'engineer : **quotas** (y compris quotas Spot séparés chez Azure), capacité GPU, retours sur un produit, incident de facturation.

### Challenger le fournisseur

| Recommandation du fournisseur | Vérification de l'engineer |
|---|---|
| « Achetez 6 reservations 3 ans » (Advisor) | Scope (une seule subscription), terme par défaut **3 ans**, roadmap, achats récents (attendre 3 jours) |
| « Engagez 10 M$ sur 3 ans » | Prévision propre, scénarios de baisse, marge contre le shortfall |
| « Migrez vers ce service » | TCO complet (développement, exploitation, licences), pas seulement le prix unitaire |
| « Prenez du provisioned throughput » (IA) | Utilisation de rentabilité modélisée, dimensionnement sur le plancher |

## Procurement et Finance : négocier et financer
### Procurement : la négociation
- Le Framework : les remises négociées sont **gérées par Procurement**, en collaboration avec les autres personas ; FinOps suit la consommation **historique et projetée**.
- Types de contrats : **AWS Private Pricing** (ex-EDP, souvent appelé PPA) dès **500 000 $/an**, remise sur plus de 200 services, qui croît avec l'engagement ; **Azure MACC** ; commit Google (*Minimum Commitment* du contrat).
- Ce qui compte dans l'engagement : AWS = services éligibles, **Savings Plans**, **Support**, Marketplace qualifié ; Azure = services Azure + Marketplace *Azure benefit eligible* acheté via le portail Azure sur une subscription du contrat (**100 %** du montant hors taxes) ; **pas** les achats Marketplace par carte, **ni** ceux payés par Azure Prepayment, **ni** les licences utilisées en hybride ou on-premises.
- Détail par fournisseur : [Marketplaces](#marketplaces--faire-compter-les-achats-tiers-dans-lengagement).

### Les leviers d'une négociation
Une remise négociée n'est pas qu'un pourcentage. Points que Procurement négocie, à partir des données de l'ingénierie :

| Levier | Question à poser | Apport de l'engineer |
|---|---|---|
| **Montant engagé** | Quel volume est sûr, scénario de baisse compris ? | Baseline, prévision, scénarios de risque |
| **Durée** | 1, 3 ou 5 ans ? | Durée de vie probable des charges (roadmap) |
| **Profil annuel** | Engagement constant ou croissant par année ? | Calendrier des migrations |
| **Ce qui compte** | Marketplace, support, savings plans comptent-ils ? | Achats tiers prévus (outils, SaaS) |
| **Shortfall** | Que se passe-t-il si l'engagement n'est pas atteint ? | Marge de sécurité calculée |
| **Programmes** | Crédits de migration, revues d'architecture, accès aux équipes produit ? | Plan de migration, besoins de capacité (GPU) |

Règle : le commit se dimensionne sur la **prévision prudente**, pas sur l'objectif de croissance ; la remise supplémentaire d'un commit plus gros ne compense pas un shortfall.

### Les données que l'engineer prépare
1. **Historique d'usage** par service, région, compte, sur 12 mois ou plus.
2. **Baseline** et saisonnalité (plancher horaire, pics de fin de mois, effets calendaires).
3. **Prévision 1 à 3 ans** liée à la roadmap : nouveaux produits, vagues de migration, **décommissionnements**, changements d'architecture (VM → serverless).
4. Services qui vont **croître** ou **disparaître** (un engagement sur un service en déclin est un risque).
5. **Contraintes** : souveraineté, régions, capacité GPU, exigences de support.
6. **Flexibilité** requise : part de la dépense susceptible de changer de fournisseur ou de modèle.

Détail des méthodes de prévision : [Prévision](../04-valeur-prevision/04-prevision.md).

### Calcul : dimensionner un commit sans shortfall
Dépense actuelle 2,4 M$/an, croissance prévue 15 %/an : 2,40 + 2,76 + 3,17 = **8,33 M$** sur 3 ans.
- Procurement propose d'engager **85 %** de la prévision : **7,08 M$**.
- Scénario de risque fourni par l'ingénierie : une migration vers une plateforme mutualisée réduit la consommation de 20 % dès l'an 2 → 2,40 + 2,21 + 2,54 = **7,15 M$**.
- Marge = 7,15 − 7,08 ≈ **+0,06 M$** (calcul non arrondi : 7,147 − 7,084) : pas de shortfall, mais la marge est mince. Options : engager 80 % (6,67 M$), négocier une clause de report, ou faire passer un achat SaaS prévu par le Marketplace (300 k$/an éligibles = +0,9 M$ de consommation sur 3 ans).

### Finance
- Choix **upfront ou mensuel** : même coût total chez Azure (reservations, savings plans) ; remise plus forte avec l'upfront chez AWS (All / Partial / No Upfront).
- Traitement de l'**amortissement** (coût facturé vs amorti), approbation des achats, budget de l'équipe FinOps (parfois financée par les économies).
- Règle d'**allocation** des remises et du vide, décidée avec Finance (voir [Portefeuille](04-portefeuille.md)).
- Bases FOCP : [Rules and money](../../../03-finops-practitioner/topics/06-manage-finops-practice/03-rules-and-money.md).

### Crédits
- Crédits de migration, startups, programmes partenaires : réduisent le coût facturé mais **expirent**.
- FOCUS : `ChargeCategory = Credit` (*« charges granted by the service provider for various scenarios e.g., promotional credits »*) ; les tracer à part.
- Calcul : ODE 500 000 $, dépense avec engagements 420 000 $ (ESR 16 %), crédits 50 000 $. Inclure les crédits donnerait 1 − 370 000 ÷ 500 000 = **26 %** : un ESR gonflé qui disparaîtra à l'expiration. Rapporter l'ESR **hors crédits** et les crédits séparément.

## Marketplaces : faire compter les achats tiers dans l'engagement
Acheter un logiciel tiers via la **marketplace du fournisseur** peut faire compter la dépense dans le commit, et donc réduire le risque de shortfall. Trois conditions : offre **éligible**, **bon canal** d'achat, règle du **contrat**.

| Fournisseur | Ce qui compte | Pièges |
|---|---|---|
| AWS (Private Pricing) | Achats Marketplace **qualifiés** | Part éligible fixée par le contrat |
| Azure (MACC) | Offres *Azure benefit eligible* (badge), achetées **via le portail Azure** sur une subscription du contrat : **100 %** du montant hors taxes | Pas par carte, pas via Azure Prepayment, pas les licences utilisées en hybride ou on-premises |
| Google Cloud (Minimum Commitment) | **100 %** des achats Cloud Marketplace, sauf exclusions | Exclus : Google Maps, Google Ads, services hors Google Cloud, revendeur sans *opt-in* de l'éditeur, services du client lui-même, services professionnels |

- Réflexe d'examen : avant un achat tiers sous commit, vérifier l'**éligibilité** et le **canal** ; ne pas acheter un outil inutile pour combler un shortfall.
- Exemple chiffré : [Calcul : poids du Marketplace dans un MACC](#calcul--poids-du-marketplace-dans-un-macc).

## Éditeurs d'outils, MSP et CSP
### Éditeurs d'outils FinOps
- Apportent : agrégation multi-cloud, normalisation (FOCUS), recommandations de rightsizing et d'engagements, **achat automatisé** d'engagements, rapports d'allocation.
- Modèle de prix à lire dans le contrat : abonnement, pourcentage de la dépense ou **pourcentage des économies** ; un outil payé sur les économies a intérêt à maximiser la couverture, pas forcément l'ESR.
- **FinOps Certified Platform** : certification des outils construits par des membres de la Foundation ; évaluation sur preuves publiques et démo enregistrée, points par capability du Framework (ex. Rate Optimization : 5 points), seuil de **90 %** des points ; critère supplémentaire **FOCUS Adoption** (10 points) ; exigence de personnes certifiées (ex. moins de 100 salariés : 5 FinOps Certified Practitioners, 1 FinOps Certified Professional, 2 FinOps Certified FOCUS Analysts).
- Ce que l'engineer fournit à l'outil : exports de coûts (idéalement **FOCUS**), tags conformes, accès en lecture, intégration aux pipelines CI/CD et aux tickets.
- Bases FOCP : [Tools and neighbors](../../../03-finops-practitioner/topics/06-manage-finops-practice/04-tools-and-neighbors.md) ; outillage d'ingénierie : [Outillage](../05-automatisation-gouvernance/07-outillage.md).

### MSP, revendeurs, CSP
- **FinOps Certified Service Provider** : programme de la Foundation pour les prestataires (exigences de personnes certifiées).
- **Azure CSP** : le client ne peut ni échanger, ni annuler, ni renouveler, ni rembourser une reservation lui-même ; il le **demande au partenaire** ; le plafond de 50 000 USD s'applique **par client** ; le partenaire peut acheter des reservations dans Partner Center pour le client, ou autoriser le client (rôle Reservation Purchaser).
- AWS : *AWS Resell Partners* peuvent porter le contrat Private Pricing.
- Points de vigilance : accès aux **données de facturation détaillées** (sinon pas d'allocation ni d'ESR fiables), propriété des engagements, marge du revendeur dans les prix affichés.

### Choisir le bon partenaire

| Besoin | Partenaire |
|---|---|
| Comprendre une hausse de prix ou un nouveau produit | Account team |
| Débloquer un quota GPU | Support / TAM |
| Vue multi-cloud et automatisation des achats | Éditeur d'outil (certifié si possible) |
| Externaliser l'exploitation et la facturation | MSP / CSP |
| Renégocier le contrat | Procurement, avec les données d'ingénierie |
| Positions de licences avant d'activer Hybrid Benefit | ITAM / SAM |

## FinOps Foundation : le partenaire communautaire
- **FinOps Framework** : principes, personas, capabilities, maturité ; licence **CC BY 4.0**.
- **FOCUS** (*FinOps Open Cost and Usage Specification*), projet de la Linux Foundation : version **1.5** listée comme la plus récente sur focus.finops.org (déc. 2026) ; jeux de données *Cost and Usage*, *Billing Period*, *Contract Commitment* (depuis 1.3), *Invoice Detail*, *SKU Price* ; colonne `ContractApplied` qui relie une charge aux engagements contractuels. Détail : [FOCUS](../01-comprendre-couts-allocation/04-focus.md).
- **Groupes de travail** (*working groups*) : publications comme *Commitment Discounts Overview*, *How to calculate ESR*, *FinOps for AI Overview*, utilisées dans ces fiches.
- **Certifications** de personnes (Practitioner, Engineer, Professional, FOCUS Analyst…) et d'organisations (Certified Platform, Certified Service Provider).
- Communauté : retours d'expérience, benchmarks, contributions au Framework.

## Intersecting Disciplines : les partenaires internes
### Définition
*« Coordinating FinOps activities with other interconnected disciplines or Allied Personas »* ; domaine *Manage the FinOps Practice* ; ancien nom : *FinOps & Intersecting Frameworks*. FinOps se coordonne avec ces disciplines **sans leur dicter** leur fonctionnement.

| Discipline | Lien avec le tarif |
|---|---|
| **ITFM** (IT Financial Management) | Budget global IT, traitement des engagements |
| **ITAM / SAM** | Licences détenues (SA, BYOL), Hybrid Benefit |
| **ITSM** | Processus de changement pour achats, rescopes, décommissionnements |
| **IT Security** | Contraintes de région, de tenancy dédiée (qui réduisent la flexibilité des engagements) |
| **Enterprise Architecture** | Standards (familles, régions) qui rendent l'usage plus stable et plus engageable |
| **Platform Engineering** | Plateformes mutualisées : baseline concentrée, plus facile à couvrir |
| **DevOps / SRE** | Autoscaling, Spot, fiabilité |
| **Portfolio Management** | Roadmap des produits : quelles charges dureront 1 ou 3 ans |

### Responsabilités de l'Engineering (Framework)
- Prendre en compte le contexte des autres disciplines, **pas seulement le coût** : licences détenues, plateformes disponibles, modèles d'architecture.
- **Taguer** correctement pour que l'impact sur les autres disciplines soit mesurable.
- Comprendre le **TCO** (implémentation, développement, exploitation) avec FinOps et les *allied personas*.
- **Répartir les coûts** par application, produit, *business capability* ou autre taxonomie.

### KPIs de la capability
- % / nombre de licences disponibles par catégorie technologique ; % d'applications migrées vers un environnement ; réduction des coûts de support des licences on-premises.
- **Tag compliance**, % de coûts conformes à la politique de tags, % de coûts non alloués ou non tagués.

## Mise en pratique : qui fait quoi dans un achat d'engagement

| Étape | Engineering | FinOps central | Finance | Procurement | Account team |
|---|---|---|---|---|---|
| Mesurer la baseline horaire | Contribue (contexte des charges) | **Responsable** | Informée | — | Peut fournir des analyses |
| Confronter à la roadmap | **Responsable** (migrations, fin de vie) | Consulté | — | — | Roadmap produits (NDA) |
| Choisir type, terme, quantité | Consulté | **Responsable** | Consultée (upfront / mensuel) | — | Consultée |
| Approuver la dépense | — | Propose | **Approuve** | — | — |
| Acheter | — | **Exécute** (rôle d'achat restreint) | — | — | — |
| Négocier le commit global | Fournit prévisions et scénarios | Fournit consommation historique | Fixe l'appétit au risque | **Responsable** | Contrepartie |
| Allouer bénéfice et vide | Informée | **Responsable** | **Valide la règle** | — | — |
| Suivre et alerter | Corrige l'usage (rescope, réorientation) | **Responsable** | Informée | — | — |

### Préparer une revue avec l'account team
1. Envoyer en amont : dépense par service et région, utilisation et couverture des engagements, ESR, achats prévus.
2. Lister les **questions de roadmap** : nouvelles générations d'instances, fins de vie, nouveaux types de savings plans, évolution des prix.
3. Demander les **programmes** applicables (migration, crédits, revue *Well-Architected*) et leurs conditions d'expiration.
4. Exposer les **besoins de capacité** (GPU, régions) et les contraintes de souveraineté.
5. Après la réunion : consigner les engagements pris, vérifier les chiffres communiqués avec ses propres données, partager avec FinOps et Procurement.

### Calcul : poids du Marketplace dans un MACC
MACC de 3 M$ sur 3 ans ; consommation Azure prévue 2,8 M$ ; achat prévu d'une solution d'observabilité à 120 k$/an.
- Achetée via le portail Azure, offre *Azure benefit eligible*, sur une subscription du contrat : +360 k$ comptés à 100 % → 3,16 M$ : **engagement atteint**.
- Achetée par carte sur le site Marketplace, ou directement chez l'éditeur : 2,8 M$ → **shortfall de 200 k$** à payer.

## Tableaux de comparaison / de décision

| Situation | Avec qui | Livrable de l'engineer |
|---|---|---|
| Renouvellement du commit d'entreprise | Procurement + Finance | Historique, baseline, prévision 3 ans, scénarios de risque |
| Achat d'un outil tiers sous commit | Procurement | Vérifier l'éligibilité Marketplace (badge, canal d'achat) |
| Activation massive de Hybrid Benefit | ITAM / SAM | Inventaire VMs et cœurs (8 licences minimum par VM) |
| Pénurie de GPU pour un entraînement | Account team / TAM | Calendrier, volume, flexibilité de région |
| Client CSP qui veut échanger une reservation | Partenaire CSP | Demande d'échange documentée |
| Choix d'un outil FinOps | FinOps central | Critères : FOCUS, multi-cloud, modèle de prix |

## Pièges d'examen
- Accepter tel quel le montant d'engagement proposé par le fournisseur : il a intérêt à un engagement élevé.
- Croire que Procurement peut négocier seul : sans prévision d'ingénierie, le risque de **shortfall** augmente.
- Penser que tout achat Marketplace compte dans le commit : seulement les offres **éligibles**, achetées par le **bon canal** (Azure : portail Azure, subscription du contrat ; pas par carte ni Azure Prepayment).
- Inclure les **crédits** dans l'ESR : ils expirent et faussent la tendance.
- Oublier qu'en **CSP** les échanges et remboursements passent par le partenaire.
- Confondre *Intersecting Disciplines* (coordination) et prise de contrôle des autres disciplines.
- Choisir un outil payé au pourcentage des économies sans regarder l'**ESR** réel.
- Ignorer la roadmap sous NDA du fournisseur au moment de choisir un terme de 3 ans.
- Compter les crédits d'un programme de migration comme une économie durable dans le business case : ils sont **ponctuels**.
- Croire que l'ingénierie n'a aucun rôle dans les contrats : elle est **consultée** à chaque étape (prévisions, roadmap, scénarios de risque).

## Questions flash
1. Quelle est la contribution la plus précieuse de l'ingénierie à une négociation de commit ?
<details><summary>Réponse</summary>

**Historique, baseline et prévisions liées à la roadmap** (migrations, nouveaux produits, décommissionnements).
</details>

2. Qui négocie les remises selon le Framework ?
<details><summary>Réponse</summary>

**Procurement**, avec les données de consommation historique et projetée suivies par FinOps.
</details>

3. Engagement minimal d'AWS Private Pricing ?
<details><summary>Réponse</summary>

**500 000 $ par an**.
</details>

4. Un achat Marketplace par carte bancaire compte-t-il dans le MACC ?
<details><summary>Réponse</summary>

**Non** : il faut une offre *Azure benefit eligible* achetée via le **portail Azure** sur une subscription du contrat (et pas via Azure Prepayment).
</details>

5. Citer quatre disciplines de la capability Intersecting Disciplines.
<details><summary>Réponse</summary>

Parmi : **ITFM, ITAM / SAM, ITSM, IT Security, Enterprise Architecture, Platform Engineering, DevOps / SRE, Portfolio Management**.
</details>

6. Comment traiter des crédits de migration dans le reporting ?
<details><summary>Réponse</summary>

À part (FOCUS `ChargeCategory = Credit`), sans les inclure dans l'ESR : ils **expirent**.
</details>

7. Un client CSP peut-il rembourser lui-même une reservation Azure ?
<details><summary>Réponse</summary>

**Non** : il le demande à son **partenaire** ; plafond de 50 000 USD par client.
</details>

8. Seuil de points pour la certification FinOps Certified Platform ?
<details><summary>Réponse</summary>

**90 %** des points possibles (critères requis et supplémentaires).
</details>

9. Un achat Google Cloud Marketplace d'un service qui ne tourne pas sur Google Cloud compte-t-il dans le *Minimum Commitment* ?
<details><summary>Réponse</summary>

**Non** : les services hors Google Cloud font partie des exclusions (comme Google Maps, Google Ads et les services professionnels).
</details>

10. Pourquoi challenger une recommandation du fournisseur ?
<details><summary>Réponse</summary>

Parce qu'il **vend aussi** : la recommandation ignore souvent la roadmap, le bon scope ou le terme adapté.
</details>

11. Quel jeu de données FOCUS décrit les termes des contrats d'engagement ?
<details><summary>Réponse</summary>

**Contract Commitment** (depuis FOCUS 1.3), relié aux charges par `ContractApplied`.
</details>

## Points non confirmés
- Plafond de la part Marketplace dans un contrat AWS Private Pricing (souvent cité ~25 %) et resserrement de l'éligibilité aux logiciels déployés sur AWS : sources secondaires seulement.

## Sources
- https://www.finops.org/framework/capabilities/rate-optimization/ — Support negotiated discounts, Procurement, personas
- https://www.finops.org/framework/capabilities/intersecting-disciplines/ — définition, disciplines, responsabilités Engineering, KPIs
- https://www.finops.org/certification-for-organizations/finops-certified-platform/ — critères, 90 %, FOCUS Adoption, personnes certifiées
- https://www.finops.org/wg/finops-for-ai-overview/ — provisioned capacity, modéliser la rentabilité
- https://focus.finops.org/docs/specification/v1-5/ — version 1.5, jeux de données
- https://focus.finops.org/docs/specification/v1-5/datasets/contract-commitment/ — Contract Commitment depuis 1.3, jointure via ContractApplied
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/charge-category/ — valeur Credit
- https://d1.awsstatic.com/onedam/marketing-channels/website/aws/en_US/pricing/approved/pdfs/aws-private-pricing-overview-2026.pdf — AWS Private Pricing, 500 K$/an, ce qui compte dans l'engagement
- https://learn.microsoft.com/en-us/marketplace/azure-consumption-commitment-benefit — MACC, Marketplace à 100 %, exclusions
- https://docs.cloud.google.com/marketplace/docs/commit-drawdown — Google Cloud Marketplace : 100 % comptés dans le Minimum Commitment, exclusions
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/exchange-and-refund-azure-reservations — CSP via partenaire, 50 000 USD par client
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepare-buy-reservation — achat CSP via Partner Center
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/reserved-instance-purchase-recommendations — limites d'Advisor
- https://aws.amazon.com/about-aws/whats-new/2026/03/dbsp-opensearch-service-neptune-analytics — Database SP élargi (mars 2026)
