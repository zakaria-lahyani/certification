# Règles et argent : Governance, Policy & Risk et Invoicing & Chargeback — FinOps Certified Practitioner
> Fiche détaillée du sujet « Rules and Money » de la mind map de [06 — Manage the FinOps Practice](../06-manage-finops-practice.md). Domaine officiel : **Manage the FinOps Practice** (capabilities **Governance, Policy & Risk** et **Invoicing & Chargeback**).

## L'essentiel en 5 lignes
- **Governance, Policy & Risk** (ex-*Cloud Policy & Governance*, puis *Policy & Governance*) : politiques, contrôles et gouvernance pour que l'usage technologique **s'aligne sur les objectifs business**, **respecte la réglementation** et reste dans les **tolérances de risque** financier et opérationnel, sur **tous les Scopes**.
- La gouvernance met en œuvre la politique par **3 mécanismes** : **guidelines** (conseil, quand le contexte varie), **guardrails** (chemins obligatoires qui réduisent le jugement humain), **automation** (policy-as-code, part qui **croît avec la maturité**).
- Risque : risques documentés avec un **propriétaire**, **seuils et tolérances** fixés avec Finance et Leadership, **surveillance continue** ; 11 catégories (financier, prévision, contrôle, conformité, contractuel…) ; FinOps **participe**, ne possède pas seul.
- **Invoicing & Chargeback** (ex-*Chargeback & Finance Integration*) : rapprochement des **factures** fournisseurs et **chargeback** dans les systèmes financiers avec Finance et Accounting ; factures reçues **3 à 12 jours** après la fin du mois → **estimations** puis écritures de **true-up**.
- *« Showback is always required in any FinOps practice »* ; le chargeback dépend de la **politique comptable** ; *« Neither type of reporting should be considered more mature than the other »* ; coûts partagés gardés au central ou répartis à la consommation, décidé par **Finance + FinOps**.

## Vue d'ensemble : la paire « Règles et argent »
| | Governance, Policy & Risk | Invoicing & Chargeback |
|---|---|---|
| Question | Quelles règles, comment les faire respecter, quels risques accepter ? | Comment payer les fournisseurs et imputer les coûts aux budgets ? |
| Partenaires clés | Leadership, Engineering, Security, Risk, Procurement | **Finance et Accounting**, Procurement |
| Livrable typique | Politiques par Scope, guardrails, registre de risques | Factures rapprochées, **fichier de chargeback** aligné sur le GL |
| Signe de Run | Politique dans les outils de build et de déploiement | Rapprochement et chargeback **simultanés**, Finance autonome |

| Ancien nom | Nom actuel |
|---|---|
| *Cloud Policy & Governance* (2024) → *Policy & Governance* (2025) | **Governance, Policy & Risk** (2026) |
| *Chargeback & Finance Integration* | **Invoicing & Chargeback** |

## Governance, Policy & Risk

### Définition et pourquoi
- **Définition (paraphrase)** : établir et faire évoluer les politiques, contrôles et mécanismes de gouvernance pour que l'usage technologique s'aligne sur les objectifs, respecte les exigences réglementaires et reste dans les tolérances de risque financier et opérationnel. S'applique à **tous les Scopes** : cloud, SaaS, on-premises, IA/ML, hybride.
- Son importance croît avec la maturité, quand le FinOps s'étend :
  - vers la planification ingénierie et produit (**shift left**) ;
  - vers la stratégie de direction et du conseil (**shift up**) ;
  - vers d'autres catégories technologiques (**expansion horizontale**).
- Intersections : ITAM, ITFM, IT Security, **CCoE**, équipes plateforme DevOps, risque d'entreprise, audit et conformité. Les practitioners y **participent activement sans les posséder**.
- **Sans** cette capability : dépense incontrôlée, **shadow IT**, pratiques incohérentes, exposition réglementaire, **lock-in**, prévisions peu fiables. **Avec** : décisions alignées, options à faible valeur retirées, conformité automatisée, transparence, risque traité avant l'incident.

### Gouvernance, politique, risque : trois notions distinctes
| Notion | Définition (paraphrase) |
|---|---|
| **Governance** | Les mécanismes (instances, processus, responsabilités, contrôles) pour fixer la direction et surveiller la conformité ; la page cite **COBIT** et en fait une responsabilité du **conseil d'administration** |
| **Policy** | Traduit la direction de gouvernance en **règles précises et applicables** ; une bonne politique est **proportionnée, actionnable et adossée à une autorité** ; une politique faible crée du **« compliance theater »** |
| **Risk management** | Identifier, évaluer et traiter les risques créés ou réduits par l'usage technologique ; FinOps les **fait apparaître et les contextualise** sans les posséder seul |

Exemples de politiques donnés par la page : cible de **couverture** par les engagements ; **décommissionnement** des ressources à utilisation nulle sauf justification ; **revue d'architecture** pour tout service hors catalogue approuvé.

### Guidelines, guardrails, automation
| Mécanisme | Nature | Exemples | Quand |
|---|---|---|---|
| **Guidelines** | Bonnes pratiques **recommandées** (*advisory*), non obligatoires | Méthode conseillée de dimensionnement des environnements hors production | Quand la bonne approche **dépend du contexte** |
| **Guardrails** | Processus et contrôles **obligatoires** | Workflow d'approbation, application de configuration, contrôle d'accès, **blocage automatique** d'un provisionnement non conforme | Pour **réduire les décisions au jugement** en retirant les options non conformes (décisions répétitives à faible valeur) |
| **Automation** | Conformité **intégrée aux systèmes** : policy-as-code, gestion de configuration, plateformes FinOps qui détectent, alertent, corrigent, rapportent | Tag obligatoire vérifié au déploiement, arrêt planifié | Sa part doit **croître avec la maturité** |

- **Exemple officiel combiné** : avis **mensuel** des ressources à utilisation nulle, puis **décommissionnement automatique la semaine suivante** sauf justification documentée. Il réunit **détection, communication, action par défaut et voie d'exception**.
- Progression type d'une politique de tagging (pratique courante) :
  1. **guideline** au mois 1 (dictionnaire de tags publié) ;
  2. **guardrail** au mois 4 (refus de création d'une ressource sans tag `cost-center`, une fois les équipes formées) ;
  3. **automation** (rapport de conformité, correction ou notification automatiques).
- Garde-fou vs barrière (pratique courante) : préférer des garde-fous qui **ne freinent pas l'innovation** (tagging appliqué au déploiement, alertes, arrêts planifiés) à des approbations manuelles systématiques ; réserver les blocages durs aux **risques majeurs** ou aux décisions à faible valeur.
- Cheat code : **« Guide, Garde-fou, Code »**.

### Shift left de la politique
| Niveau | Où s'applique la politique |
|---|---|
| **Crawl** | Contrôle **manuel**, par exemple un standard de tagging vérifié en **revue de conception** |
| **Walk** | Politique intégrée aux **pipelines de livraison** et vérifiée automatiquement |
| **Run** | Application jusqu'au **runtime** : seuils, chemins d'escalade, **registres d'exceptions** réinjectés dans le cycle de conception suivant |

- La persona **Product** applique les politiques FinOps **dès la planification et le développement**.
- Nuance : les critères de maturité de la page placent encore en Walk une **checklist** de revue de conception avec contrôle manuel, et réservent l'application **avant merge ou déploiement** au Run. Retenir la direction : manuel → outillé → automatique au plus tôt.

### Les 3 volets officiels
| Volet | Activités |
|---|---|
| **Establish Technology Policy** | Services **préférés, requis ou interdits** pour tous les Scopes, communiqués à toutes les personas ; cycle de vie et **rétention des données** (coût, performance, conformité, sustainability) ; **modernisation** et **décommissionnement** ; politiques d'**engagements** (garde-fous pour engager et évaluer les investissements) |
| **Establish Technology Governance** | Exigences d'**outils et d'automatisation** de gouvernance ; procédures de responsabilité, **escalade** et décision sur la dépense et l'usage ; **cadences** et reporting de conformité vers Leadership |
| **Identify and Manage Technology Risk** | Risques financiers et opérationnels **documentés, visibles, avec propriétaire** ; **seuils et tolérances** fixés avec Finance, Leadership et les autres personas (critères d'escalade, de remédiation ou d'**acceptation**) ; **surveillance continue** (risques émergents, efficacité des contrôles, obligations réglementaires) |

### Risk thresholds (seuils de risque) et catégories
| # | Catégorie | Exemple de risque |
|---|---|---|
| 1 | **Financial** | Dépense imprévue qui dépasse une autorité ou crée une exposition matérielle |
| 2 | **Forecasting & Planning** | Écart de prévision qui fragilise budget, capacité ou investissement |
| 3 | **Governance & Control** | Activité hors processus : **shadow IT**, achats non autorisés |
| 4 | **Compliance** | Non-respect d'exigences réglementaires, d'audit, de licences |
| 5 | **Contractual & Vendor** | Engagements mal négociés ou non suivis, obligations non tenues |
| 6 | **Business Alignment** | Dépense qui ne sert pas la stratégie ou rapporte peu |
| 7 | **Operational** | Décision qui dégrade performance, fiabilité, scalabilité |
| 8 | **Security** | Usage incohérent avec la posture de sécurité |
| 9 | **Cultural** | Résistance aux changements qui amélioreraient la responsabilité |
| 10 | **Reputational** | Mauvaise gestion qui nuit à l'image publique ou réglementaire |
| 11 | **Decision Transparency** | Visibilité insuffisante sur plans, dépense, engagements |

- Toute décision **crée** certains risques et en **réduit** d'autres : une pratique mature anticipe ces effets (ex. un engagement de 3 ans réduit le risque financier de prix mais crée un risque contractuel si l'usage baisse).
- **Exemple de seuils** (illustratif) : budget mensuel de 100 k€ ; tolérance ±5 % acceptée par le propriétaire ; écart de 5 à 15 % → escalade au directeur de BU ; > 15 % → escalade au sponsor et plan de remédiation sous 5 jours ouvrés. Un dépassement de 112 k€ (+12 %) part donc vers le directeur de BU.
- En Run, les risques FinOps alimentent les **registres de risques de l'entreprise** et le reporting de direction.

### Maturité Governance, Policy & Risk
| Niveau | Critères officiels (paraphrase) |
|---|---|
| **Crawl** | Politiques et gouvernance **réactives et manuelles** ; centrées sur les risques les plus visibles (**dépassements de coûts**, quelques obligations de conformité) ; création ad hoc ; gouvernance **informelle**, sans cadence ; risque reconnu mais non géré systématiquement ; documentation **statique** ; FinOps connaît les structures de gouvernance sans y être intégré ; conformité vérifiée **à la main en revue de conception** |
| **Walk** | Politiques **élargies et standardisées** entre catégories ; **cadence de revue** régulière ; conception **proactive** ; collaboration Finance, Engineering, Procurement, Security, Risk ; formation aux politiques dans l'**onboarding** ; outils tiers pour automatiser le monitoring là où c'est possible ; catégories de risque documentées et suivies ; **checklist** de revue de conception, contrôle encore manuel |
| **Run** | Intégration complète à la stratégie technologique ; tous les niveaux opèrent selon la gouvernance ; conformité surveillée **automatiquement** avec analyse de tendance ; frameworks reconnus reliant FinOps à la gouvernance IT du conseil ; risques FinOps dans les **registres de risques** d'entreprise ; guardrails et automation couvrent **la plupart des décisions de routine** ; FinOps reconnu dans la GRC ; politique **dans les outils de build et de déploiement** (avant merge ou deploy), exceptions réinjectées |

### Activités par persona (Governance)
| Persona | Activités |
|---|---|
| **FinOps Practitioner** | Définir, maintenir et communiquer les politiques ; identifier les catégories de risque ; coordonner guardrails et automation ; KPIs de conformité et de risque ; relier la gouvernance FinOps à la GRC de l'entreprise |
| **Engineering** | Mettre en œuvre et opérer les contrôles techniques ; recommander des mises à jour ; **remonter les signaux de risque** ; corriger les écarts ; exigences d'allocation, télémétrie, cycle de vie |
| **Finance** | KPIs de risque financier et d'adhérence ; aligner avec la gouvernance financière ; scénarios (écart de prévision, exposition aux engagements) |
| **Procurement** | Aligner gestion des contrats et politique ; remonter le **risque contractuel** ; faire passer tout nouvel achat en revue de gouvernance |
| **Product** | **Shift left** : appliquer les politiques dès la planification ; participer aux revues d'architecture et d'investissement |
| **Leadership** | Fixer les principes de gouvernance ; soutenir visiblement la conformité ; représenter le FinOps dans les instances ; **accepter la responsabilité des décisions de risque** dans son autorité |

### KPIs Governance, Policy & Risk
| KPI | Mesure |
|---|---|
| *Policy Adherence Rate* | Part de la dépense couverte par des ressources **conformes** |
| *Commitment Coverage* | % d'usage optimisé couvert par des engagements |
| *Guardrail Effectiveness* | Volume et tendance des exceptions, dérogations, provisionnements non conformes |
| *Risk Register Currency* | Part des catégories de risque avec plan de mitigation **revu activement** |
| *Zero-Utilization Remediation Rate* | % de ressources inutilisées traitées dans la fenêtre de gouvernance |
| *Governance Automation Coverage* | Part des politiques appliquées **automatiquement** vs manuellement |
| *Time to Policy Response* | Délai moyen entre la détection d'un manque et la mise en place d'un contrôle |
| *Violations Prevented* | Violations bloquées avant mise en œuvre, et taux d'exception |
| *Breach Rate* | % de déploiements ou changements non conformes au contrôle |
| *False Positive Rate* | Part des violations signalées qui n'en étaient pas |
| *Service Impact* | Taux d'actions d'application (blocage, throttling, rollback) qui ont gêné un travail légitime |

**Exemples de calcul** : 2,4 M€ de dépense mensuelle dont 2,04 M€ sur des ressources conformes → *Policy Adherence Rate* = 2,04 / 2,4 = **85 %**. 20 politiques actives dont 7 appliquées par du code → *Governance Automation Coverage* = 7 / 20 = **35 %**. 50 ressources signalées, 10 légitimes après revue → *False Positive Rate* = 10 / 50 = **20 %**.

### Entrées et sorties (Governance)
- **Entrées** : stratégie et priorités d'investissement (Leadership) ; obligations réglementaires et contractuelles (Legal, Compliance, Procurement) ; évaluation des risques (fonctions risque) ; données d'usage et de dépense ([05-reporting-analytics](../03-understand-usage-cost/05-reporting-analytics.md)) ; standards d'architecture (Engineering, CCoE) ; bonnes pratiques FinOps Foundation.
- **Sorties** : politiques de référence par Scope ; guidelines, guardrails, automation ; entrées du registre de risques ; **cibles d'automatisation** pour [Automation, Tools & Services](04-tools-and-neighbors.md) ; KPIs et dashboards de conformité ; supports de formation pour [Education & Enablement](02-team.md) ; escalades et gestion des exceptions.

### Ancien : Onboarding Workloads
- Ancienne capability du domaine (2024) : un **processus formel et évolutif** pour amener de nouveaux workloads (migration, nouveau produit) sous la gouvernance FinOps : estimation et budget avant migration, politiques appliquées dès le départ (**tagging**), suivi des phases de transition (**parallel runs** = double coût temporaire), visibilité pour le chargeback.
- Aujourd'hui, plus de page dédiée : la page **Architecting & Workload Placement** définit l'onboarding comme l'exécution de la décision de placement, et le practitioner y apporte l'aide à la décision *« during design, intake, and onboarding »* (voir [01-architecting-placement](../05-optimize-usage-cost/01-architecting-placement.md)). Date et forme exactes du retrait (à vérifier).

## Invoicing & Chargeback

### Définition et volets
- **Définition (paraphrase)** : comment la pratique FinOps et **Finance & Accounting** traitent les **factures** des fournisseurs technologiques et créent les **chargebacks officiels** dans les systèmes financiers. Accounting doit comprendre, rapprocher et payer ; Finance a besoin de données de coût **cohérentes, à temps et exactes** pour que chaque propriétaire de P&L porte ce qu'il consomme.
- But : aider Finance à imputer les coûts facturés aux **centres de coût qu'elle définit**, dans le format et au calendrier de sa comptabilité.
- Couvre aussi l'entretien : contrôles de qualité, intégrité des données (ex. **SOC** si requis), éléments de coût à inclure, **corrections après clôture**.
- Granularité du chargeback, choix du grand livre et calendrier de clôture s'alignent sur les objectifs FinOps **et ITFM/TBM**.

| Volet officiel | Activités |
|---|---|
| **Manage invoicing financial interactions** | Gérer les **bons de commande (PO)** avec les fournisseurs ; comprendre le **format** et les procédures de facture de chacun ; définir la procédure et la politique de **rapprochement** |
| **Manage chargeback financial interactions** | Décisions, coordination et intégrations finance/comptabilité ; reporter les chargebacks aux **propriétaires de budget** ; traiter la **clôture comptable** avec Accounting ; **ajustements et corrections** dans les systèmes comptables |

### Invoice 3 to 12 days (la facture arrive tard)
- Les factures arrivent en général **3 à 12 jours après la fin du mois**, alors que les données d'usage arrivent en continu, parfois même après la fin du mois.
- Autres difficultés officielles :
  - **exactitude et alignement** : les factures résument les coûts au niveau **sous-compte**, ce qui complique l'imputation aux centres de coût ; tags et coûts partagés sont difficiles à valider contre la facture ;
  - **remises d'engagement** (remises négociées, Savings Plans, Reserved Instances) parfois **absentes** de la facture sous la forme attendue ;
  - **volume** : factures séparées pour prépaiements, usage, **marketplace**, **avoirs** (*credit memos*), multipliées par le nombre de fournisseurs.
- Atténuation : s'appuyer sur [Data Ingestion](../03-understand-usage-cost/01-data-ingestion.md), [Allocation](../03-understand-usage-cost/03-allocation.md) et Reporting & Analytics, et utiliser **FOCUS** pour bâtir un jeu de données intégré pour showback, rapprochement et chargeback (voir [02-focus](../03-understand-usage-cost/02-focus.md)).

### Estimates then true up (estimer puis régulariser)
- La clôture ne peut pas attendre : on passe des **estimations**, puis des **écritures de true-up** une fois factures et données finales.
- **Exemple chiffré** : clôture au **jour ouvré 3**, facture attendue au jour 9.
  1. Au J3, la donnée d'usage disponible donne 480 k€ pour la BU Logistique sur le mois ; on impute **480 k€** (estimation).
  2. Au J9, la facture et les données finales donnent **498 k€** (consommation tardive, avoir appliqué, remise répartie).
  3. On passe un **true-up de +18 k€** sur la période suivante.
  4. KPI *% Variance in Chargeback Estimates vs. Actuals* = (498 − 480) / 498 ≈ **3,6 %**.
- Maturité : **Crawl** = estimations sur données incomplètes, **jamais régularisées** ; **Walk** = régularisations fréquentes ; **Run** = estimations assez proches pour que les écritures supplémentaires soient **rares**, et rapidement corrigées.

### Showback always required (showback toujours requis)
| | Showback | Chargeback |
|---|---|---|
| Définition (terminologie FinOps) | Rapporter la consommation réelle aux BU *« for awareness and visibility »* ; en général **pas** saisi dans les systèmes financiers | Imputer la consommation réelle aux **budgets et P&L** des BU ; exige une **intégration avec la finance IT** |
| Granularité | Toute granularité | Celle du plan de comptes et des centres de coût |
| Obligation | *« Showback is always required in any FinOps practice »* | Dépend de la **politique comptable** ; *« not always required in every organization »* |
| Maturité | *« Neither type of reporting should be considered more mature than the other »* | idem |

- Si les coûts se rattachent facilement à **un ou quelques centres de coût**, le surcoût d'un chargeback formel peut ne pas se justifier.
- Le showback suppose une **allocation fiable** ; le détail est dans [04-showback-chargeback](../03-understand-usage-cost/04-showback-chargeback.md).
- Cheat code : **« Show toujours, Charge si la compta le veut »**.

### Coûts partagés et engagements
- Les choix de tagging et d'allocation déterminent la précision du chargeback. Si les coûts partagés ne sont pas identifiés dans Allocation, le chargeback se limite à certains types (**support entreprise**, **remises d'engagement**).
- **Finance et l'équipe FinOps décident ensemble** si les coûts partagés sont **gardés au central** ou **répartis selon la consommation** (cheat code : « Coûts partagés = FinOps + Finance ensemble »).
- Engagements : en **Crawl**, un achat dans un sous-compte est imputé au propriétaire de ce sous-compte (pas au consommateur de la remise) et un achat central reste au central ; en **Walk**, la **plupart** sont imputés selon la consommation de la remise ; en **Run**, **tous**.
- **Exemple** : support entreprise 60 k€/mois, répartition au prorata de la consommation. BU A 1,2 M€, BU B 0,6 M€, BU C 0,2 M€ (total 2 M€) → A = 60 × 1,2 / 2 = **36 k€**, B = **18 k€**, C = **6 k€**.

### Entrées Finance et sorties officielles
- **Entrées** : standards de tagging (Allocation) ; données d'allocation des outils FinOps ; **modèle de coûts partagés** (FinOps + Finance) ; reporting interne d'allocation ; **politiques financières** (seuils d'approbation, **amortissement et dépréciation**, **capitalisation**) ; **hiérarchie des centres de coût** ; **conditions de paiement** du fournisseur (Procurement) ; exigences du **grand livre** (plan de comptes, centres de coût, codes BU, codes de budget d'investissement, codes de site).
- **Sorties** : écritures passées dans les systèmes financiers ; outil central = **source de vérité** du fichier de chargeback ; feedback vers Allocation, Data Ingestion, Reporting & Analytics et Intersecting Disciplines ; terminologie de facture et de chargeback ; documentation de clôture et de traitement des factures ; **fichier de chargeback dans la devise prédéterminée, aligné sur le grand livre**.

### Maturité Invoicing & Chargeback
| Niveau | Critères officiels (paraphrase) |
|---|---|
| **Crawl** | Chargeback sur **dépense mensuelle estimée**, écart important ; pas de true-up ; coûts partagés (support) **au central** ; engagements imputés au propriétaire du sous-compte ou gardés au central ; rapprochement **macro** (total attendu vs total facturé par fournisseur) ; paiement et chargeback à des **jours ou semaines** d'écart ; **tableurs et écritures manuelles** ; fichier très agrégé ; hiérarchie de centres de coût **plate** |
| **Walk** | Estimations avec un certain écart ; écritures provisoires et erreurs fréquentes ; true-ups fréquents ; **stratégie initiale** sur les coûts partagés ; **la plupart** des engagements imputés à la consommation ; **outillage central** mais fichier **retouché à la main** ; paiement et chargeback sur quelques jours dans la clôture ; contrôle manuel des avoirs, taux et frais ponctuels ; hiérarchie plus fine ; **conversion de devises** dans le processus mensuel ; collaboration active Finance, FinOps, Accounting |
| **Run** | Chaque équipe connaît coûts directs + part des coûts partagés **à la consommation réelle** ; **tous** les engagements à la consommation ; showback et chargeback **intégrés automatiquement** aux outils financiers ; rapprochement et chargeback **simultanés** ; **Finance autonome** pour rapprocher et répondre ; estimations rarement corrigées ; chargement mensuel automatique (charges, marges, allocations, à l'avance ou à terme échu) ; chaque type de charge séparé ; conversion de devises **automatisée et isolée** pour analyser les variations sans lien avec l'usage |

### Activités par persona (Invoicing & Chargeback)
| Persona | Activités clés |
|---|---|
| **FinOps Practitioner** | Recevoir et **router** les factures ; connaître le processus de PO ; **valider mensuellement** les factures avec Finance (coûts attendus, remises, taxes, avoirs) ; valider les factures marketplace ; maintenir données et outils d'allocation ; vérifier que le chargeback colle à la facture ; aider à la clôture et fournir les données de true-up |
| **Finance** | Aider les équipes sur budgets et prévisions ; expliquer les écarts ; poster les chargebacks ; fixer les critères de conformité ; fournir les **codes du GL** ; suivre l'effet **change vs usage** ; régler avec FinOps les coûts partagés et engagements ; **passer les true-ups** |
| **Procurement** | Fournir les **conditions de facturation et de paiement** ; PO nécessaires (ex. achats marketplace) |
| **Engineering** | Respecter tagging et comptes ; revoir ses coûts alloués ; valider le chargeback des services partagés qu'elle possède |
| **Product** | Revoir chaque mois ses coûts ; comprendre l'impact budget et la politique de coûts partagés ; prioriser l'optimisation |
| **Leadership** | Revoir la dépense de son périmètre ; **fixer les métriques de succès du chargeback** ; faire évoluer la politique |

### KPIs Invoicing & Chargeback
| KPI | Mesure |
|---|---|
| *Chargeback Processing Time* | Délai entre le coût engagé et son imputation aux départements, projets ou produits |
| *% of Invoices Paid On-Time* | Respect des conditions de paiement |
| *General Ledger Recharge Rate* | Dépense cloud passée en écriture au GL / dépense cloud totale du mois (total et **par centre de coût**) |
| *% Accuracy of Chargebacks* | Part des charges imputées au **bon** centre de coût |
| *% Variance in Chargeback Estimates vs. Actuals* | Écart entre estimations et réel |

- **Exemples officiels du GL Recharge Rate** : 1 000 000 $ de dépense mensuelle, entièrement passée au grand livre → **100 %** ; centre de coût Finance : 200 000 $ de dépense, 180 000 $ au grand livre → 180 / 200 = **90 %**.
- Mesures de succès : factures rapprochées périodiquement (taux, remises, avoirs) ; budgets et prévisions non faussés ; relation établie Finance-Accounting-FinOps ; propriétaires de budget plus responsables ; **cycle facture → chargeback raccourci**.

### Rapprochement d'une facture pas à pas (exemple chiffré)
Le practitioner valide chaque mois la facture **avec Finance** : coûts attendus, remises, taxes, avoirs.

| Ligne | Données FinOps (attendu) | Facture | Écart | Explication |
|---|---|---|---|---|
| Usage à la demande | 812 000 € | 812 000 € | 0 | — |
| Engagement mensuel (Savings Plan) | 150 000 € | 150 000 € | 0 | Prépaiement facturé à part |
| Marketplace (SaaS acheté via le cloud) | 0 € | 24 000 € | +24 000 € | Abonnement hors périmètre des exports d'usage : router vers le propriétaire, vérifier le PO |
| Avoir commercial | −10 000 € | 0 € | +10 000 € | Avoir non appliqué : réclamer au fournisseur |
| Taxes | 0 € (HT) | 197 200 € | — | Traitement comptable séparé |
| **Total HT** | **952 000 €** | **986 000 €** | **+34 000 €** | Deux causes identifiées |

- En **Crawl**, on aurait seulement comparé 952 k€ et 986 k€ (rapprochement macro) sans trouver les causes.
- En **Walk**, contrôle **manuel** des avoirs, taux et frais ponctuels ; en **Run**, rapprochement et chargeback **simultanés** et automatisés.
- KPI *% of Invoices Paid On-Time* : une facture bloquée par l'avoir manquant doit rester dans les **conditions de paiement** transmises par Procurement.

### Isoler l'effet change (exemple chiffré)
- BU américaine facturée en USD, chargeback en EUR (« devise prédéterminée »).
- Mois 1 : 100 000 $ à 1,10 $/€ → 90 909 €. Mois 2 : 100 000 $ (usage identique) à 1,05 $/€ → 95 238 €.
- Hausse de **4 329 €** sans aucune variation d'usage : en **Run**, la conversion est **automatisée et isolée** dans le fichier, pour que la BU ne la confonde pas avec une dérive de consommation ; Finance suit séparément l'effet **change vs usage**.

### Calendrier type d'une clôture mensuelle
| Jour | Étape | Qui |
|---|---|---|
| J-5 à J0 | Showback provisoire envoyé aux propriétaires de budget | FinOps |
| J+1 à J+3 | **Estimation** imputée, clôture comptable | FinOps + Accounting |
| J+3 à J+12 | Réception des factures, **rapprochement** | FinOps + Finance |
| Mois suivant | Écritures de **true-up**, explication des écarts aux BU | Finance |

### Cas : litige de chargeback
La BU Logistique conteste 210 k€ : elle reçoit **30 %** du support entreprise et des économies de réservations « non demandées », et son mois de juillet a changé après coup (**+18 k€**).
1. **Isoler les causes** : (a) coûts partagés, (b) remises d'engagement redistribuées, (c) true-up.
2. **(a) et (b)** : montrer la règle **documentée** décidée par **FinOps + Finance** et la clé (consommation réelle) ; recevoir sa part des remises **est à son avantage** (taux effectif réel). Si la clé est jugée injuste, la réviser **via le modèle de décision**, pour **toutes** les BU et pour le cycle suivant.
3. **(c)** : expliquer **estimation puis true-up** ; réduire l'écart et annoncer les true-ups.
4. **Escalade** : CFO et sponsor tranchent selon les **droits de décision** ; FinOps facilite.
5. **Prévenir** : FAQ, showback détaillé **avant** la clôture, viser une Finance autonome (Run).
- Mauvaises réponses : annuler la charge pour cette BU, tout garder au central, laisser chaque BU choisir sa clé, arrêter le showback.

## Tableaux de comparaison / de décision
| Situation | Réponse |
|---|---|
| L'approche correcte varie selon les équipes | **Guideline** |
| Décision répétitive à faible valeur, non-conformité inacceptable | **Guardrail** |
| Contrôle fréquent qu'on veut sans effort humain | **Automation** (policy-as-code) |
| Nouvelle politique, équipes non formées | Commencer en **guideline**, durcir ensuite |
| Facture attendue après la clôture | **Estimer puis true-up** |
| Finance veut refacturer | Vérifier la **politique comptable** ; le showback reste requis |
| Coûts partagés à traiter | Décision **FinOps + Finance** (central ou consommation) |
| Variation de coût due au change | Conversion de devises **isolée** dans le fichier (Run) |
| Question sur PO, format de facture, rapprochement, GL, clôture | **Invoicing & Chargeback** |
| Question sur shadow IT, seuil d'escalade, registre de risques | **Governance, Policy & Risk** |

### Cheat codes de la paire
- **« Guide, Garde-fou, Code »** : guidelines → guardrails → automation.
- **« Facture en retard → estimer puis true-up »** : 3 à 12 jours après la fin du mois.
- **« Show toujours, Charge si la compta le veut »** : aucun n'est plus mature.
- **« Coûts partagés = FinOps + Finance ensemble »** : central ou à la consommation.
- **« Rapprochement macro = Crawl, simultané = Run »**.
- Question sur **« rapprochement facture, GL, clôture »** → Invoicing & Chargeback ; sur **« seuil, escalade, registre de risques, shadow IT »** → Governance, Policy & Risk.

## Pièges d'examen
- « Tout doit être un guardrail bloquant » → **faux** : guidelines quand le contexte varie ; trop de blocages freinent l'innovation.
- « FinOps possède la gestion des risques » → **faux** : il fait apparaître et contextualise ; les seuils se fixent avec Finance et Leadership, et Leadership accepte les risques.
- « La gouvernance FinOps ne concerne que le cloud public » → **faux** : **tous les Scopes** (SaaS, on-prem, IA/ML, hybride).
- « Le chargeback est le niveau de maturité après le showback » → **faux** : aucun des deux n'est plus mature ; le showback est **toujours** requis.
- « Attendre la facture définitive avant de clôturer » → **faux** : estimations puis **true-up**.
- « Les coûts partagés restent au central » → signe de **Crawl** ; la règle se décide **FinOps + Finance**.
- « La remise d'engagement est imputée au propriétaire du sous-compte acheteur » → **Crawl** ; en Run, à la **consommation** de la remise.
- « Une BU qui conteste obtient une exception » → **faux** : révision de la règle pour toutes via le modèle de décision.
- « Le rapprochement se fait au total par fournisseur » → c'est du **Crawl** (macro) ; on contrôle aussi avoirs, remises, taxes, frais ponctuels.
- Ancien nom *Chargeback & Finance Integration* ou *Cloud Policy & Governance* → traduire avec le tableau.

## Questions flash
1. Quels sont les 3 mécanismes par lesquels la gouvernance met en œuvre la politique ?
<details><summary>Réponse</summary>

Guidelines (conseil), guardrails (obligatoires), automation (policy-as-code, croît avec la maturité).
</details>

2. Quand préférer une guideline à un guardrail ?
<details><summary>Réponse</summary>

Quand la bonne approche **dépend du contexte** ; le guardrail sert à retirer les options non conformes sur des décisions à faible valeur.
</details>

3. Quels sont les 3 volets de Governance, Policy & Risk ?
<details><summary>Réponse</summary>

Establish Technology Policy, Establish Technology Governance, Identify and Manage Technology Risk.
</details>

4. Avec qui fixe-t-on les seuils et tolérances de risque ?
<details><summary>Réponse</summary>

Avec **Finance, Leadership** et les autres personas ; ils définissent les critères d'escalade, de remédiation ou d'acceptation.
</details>

5. Où s'applique la politique en Run ?
<details><summary>Réponse</summary>

Dans les **outils de build et de déploiement** (avant merge ou deploy) et au runtime, avec exceptions réinjectées dans le cycle suivant.
</details>

6. Combien de jours après la fin du mois arrivent les factures ?
<details><summary>Réponse</summary>

En général **3 à 12 jours**.
</details>

7. Que dit le framework sur showback et chargeback ?
<details><summary>Réponse</summary>

Le showback est toujours requis ; le chargeback dépend de la politique comptable ; aucun n'est plus mature que l'autre.
</details>

8. Formule du General Ledger Recharge Rate ?
<details><summary>Réponse</summary>

Dépense cloud passée en écriture au grand livre / dépense cloud totale du mois (aussi par centre de coût). Ex. 180 k / 200 k = 90 %.
</details>

9. Qu'est-ce qui caractérise le Run d'Invoicing & Chargeback ?
<details><summary>Réponse</summary>

Coûts directs et partagés à la consommation réelle, chargeback intégré automatiquement aux outils financiers, rapprochement et chargeback simultanés, Finance autonome, conversion de devises automatisée et isolée.
</details>

10. Quels sont les 2 volets officiels d'Invoicing & Chargeback ?
<details><summary>Réponse</summary>

Manage invoicing financial interactions (PO, formats, rapprochement) et Manage chargeback financial interactions (coordination, reporting aux propriétaires de budget, clôture, corrections).
</details>

## Sources
Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé.
- https://www.finops.org/framework/capabilities/policy-governance/ — définition, governance/policy/risk, guidelines/guardrails/automation, shift left, 3 volets, 11 catégories de risque, maturité, personas, KPIs, entrées/sorties, ancien nom
- https://www.finops.org/framework/capabilities/invoicing-chargeback/ — définition, 2 volets, factures 3 à 12 jours, true-up, showback vs chargeback, coûts partagés, maturité, personas, KPIs et exemples GL, entrées/sorties, ancien nom
- https://www.finops.org/assets/terminology/ — définitions de showback, chargeback, shared costs
- https://www.finops.org/framework/capabilities/architecting-workload-placement/ — onboarding des workloads
- https://www.finops.org/insights/2026-finops-framework/ — renommage Policy & Governance → Governance, Policy & Risk
