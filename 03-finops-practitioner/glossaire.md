# Glossaire — FinOps Certified Practitioner

Les termes officiels du FinOps Framework (finops.org, version 2026) et de FOCUS. Le numéro renvoie à la [fiche topic](README.md#fiches-par-topic). La correspondance entre anciens et nouveaux noms est dans la section 5 de la [fiche de synthèse](fiche-synthese.md).

## Framework

| Terme | Définition courte | Fiche |
|---|---|---|
| **FinOps** | *Operational framework and cultural practice* qui maximise la valeur business de la technologie, permet des décisions rapides fondées sur les données et crée une responsabilité financière par la collaboration engineering, finance et business | 01 |
| **Principles** | Les 6 principes, qui forment un tout (pas d'ordre d'importance) | 01 |
| **FinOps Scope** | *A defined segment of spending across technology categories, aligned to business constructs* ; suit une décision business et peut chevaucher d'autres scopes | 01 |
| **Technology Categories** | Types de technologie consommée : Public Cloud, Private Cloud, Data Center, SaaS, Licenses, Data Platform, AI (liste ouverte) | 01 |
| **Persona** | Groupe de parties prenantes, pas un poste ; une personne peut cumuler plusieurs personas | 01 |
| **Core personas** | FinOps Practitioner, Engineering, Finance, Product, Procurement, Leadership | 01 |
| **Allied personas** | ITAM, ITFM, ITSM, Security, Sustainability : disciplines voisines qui se coordonnent avec le FinOps | 01 |
| **FinOps Champion** | Relais à temps partiel dans une équipe, en ligne pointillée vers l'équipe FinOps | 01, 06 |
| **Hub and spoke** | Équipe centrale + membres intégrés dans les équipes métier, rattachés au hub en ligne pointillée | 01, 06 |
| **CCoE / Cloud (Technology) Business Office** | Autres noms de l'équipe FinOps ou de la structure qui l'héberge | 01, 06 |
| **Phases** (ex-*Lifecycle*) | Inform (Visibility & Allocation) · Optimize (Rates & Usage) · Operate (Continuous Improvement & Usage) ; un cycle itératif | 02 |
| **Maturity model** | Crawl · Walk · Run, évalué capability par capability ; la cible dépend de la valeur business | 02 |
| **Informed ignoring** | Décider en connaissance de cause d'ignorer certains cas limites ; marqueur de Walk | 02 |
| **Domain** | Grand résultat visé par la pratique ; 4 domaines | 02 |
| **Capability** | Activité FinOps précise ; 22 au total (4-5-5-8) | 02 |
| **Lenses (assessment)** | Knowledge, Process, Metrics, Automation, Outcomes, notées de 0 à 4 (ancienne lens : Adoption) | 02 |
| **Target group** | Périmètre d'organisation évalué lors d'un FinOps Assessment | 02, 06 |

## Données et allocation

| Terme | Définition courte | Fiche |
|---|---|---|
| **FOCUS** | *FinOps Open Cost and Usage Specification* : spécification ouverte qui normalise les données de facturation de tous les fournisseurs (v1.5) | 03 |
| **ListCost** | Coût au prix public | 03 |
| **ContractedCost** | Coût au prix négocié, avant engagements | 03 |
| **BilledCost** | Coût facturé ; la somme par facture égale le montant à payer. Sert au rapprochement avec la facture | 03 |
| **EffectiveCost** | Coût amorti, après engagements ; sert à l'allocation et aux tendances (synthèse, pas une règle FOCUS) | 03 |
| **Amortized cost** | Paiement initial étalé sur la durée de bénéfice et attribué à l'usage couvert | 03 |
| **ChargeCategory** | Usage · Purchase · Tax · Credit · Adjustment | 03 |
| **ChargeClass = Correction** | Ligne qui corrige une période déjà facturée | 03 |
| **ServiceProviderName** | Fournisseur du service (remplace ProviderName depuis FOCUS 1.3) ; à distinguer de HostProviderName et InvoiceIssuerName | 03 |
| **Allocation** | Attribuer les coûts à des propriétaires via la hiérarchie de comptes, les tags et les règles de coûts partagés | 03 |
| **Shared cost** | Coût commun à plusieurs équipes (support, plateforme) ; réparti en proportional, even split ou fixed, ou financé au central | 03 |
| **Untaggable / unallocated** | Coût qu'on ne peut pas porter par tag ; il reste visible comme « non alloué » | 03 |
| **Shift left** | Agir au plus tôt, par exemple des tags obligatoires au provisioning ou une estimation de coût dès la conception | 03, 04, 06 |
| **Showback** | Montrer à chaque équipe sa consommation, sans imputation comptable ; toujours requis | 03, 06 |
| **Chargeback** | Imputer formellement les coûts aux budgets des équipes ; dépend de la politique comptable et n'est pas plus mature que le showback | 03, 06 |
| **Anomaly** | Écart inattendu par rapport au coût attendu, pas forcément mauvais ; géré en Detect · Enable · Manage | 03 |
| **Data freshness / Cost Visibility Delay** | Délai entre l'usage et sa visibilité dans les données | 03 |
| **Blended / Unblended rate** | Taux moyen lissé sur un groupe de ressources / coût réellement facturé à chaque ressource | 03 |
| **Severity / Timescale (anomalie)** | Classement low-medium-high-critical / détection au jour, contre un budget suivi au mois ou plus | 03 |

## Valeur business

| Terme | Définition courte | Fiche |
|---|---|---|
| **Planning & Estimating** | Estimer le coût de scénarios avant une décision (« et si ») | 04 |
| **Forecast** | Modèle de la dépense future du travail prévu ; la promesse des propriétaires | 04 |
| **Trend-based / Driver-based / Rolling forecast** | Prévision fondée sur l'historique / sur un indicateur métier / révisée en continu | 04 |
| **Budget** | Engagement de financement, construit à partir des prévisions | 04 |
| **Holdback** | Financement accordé au propriétaire du budget au-delà du périmètre documenté, réduit quand la charge se stabilise | 04 |
| **Forecast accuracy** | (Forecast − Actual) ÷ Forecast | 04 |
| **Budget variance** | (Budget − Actual) ÷ Budget ; 20/15/12 % au maximum en Crawl, Walk et Run | 04 |
| **Unit economics** | Coût rapporté à une unité de valeur (client, transaction, commande) | 04 |
| **Unit cost / Cost to serve** | Coût ÷ unités du driver business | 04 |
| **Cost savings** | Dépense inférieure au budget fixé par la Finance | 04 |
| **Run rate reduction** | Baisse de la dépense récurrente due à une action directe | 04 |
| **Cost avoidance** | Dépense future évitée ; ce n'est pas une baisse du run rate, et elle exige une baseline et une validation | 04 |
| **KPI Library** | Bibliothèque de KPIs de la FinOps Foundation | 04, 06 |
| **Benchmarking** | Comparaison interne (entre équipes, pour célébrer les réussites) ou externe (avec données protégées) | 04 |
| **TCO** | Coût total de possession | 04 |
| **Cost to produce / Cost to serve** | Coût des workloads hors production / de production | 04 |
| **Direct / Indirect cost** | Attribuable à une ressource précise / quote-part d'une dépense générale | 04 |
| **CapEx / OpEx / COGS** | Dépense capitalisée (actif) / dépense de la période / coûts directement liés au revenu | 04 |
| **Demand driver** | Facteur qui influence fortement l'usage ; base de la prévision driver-based | 04 |

## Optimisation

| Terme | Définition courte | Fiche |
|---|---|---|
| **Usage Optimization** | Réduire la quantité : bonne sélection, bonne taille, allumé seulement si besoin | 05 |
| **Rightsizing** | Ajuster la taille d'une ressource à son usage réel ; pratique de Usage Optimization, pas une capability | 05 |
| **Rate Optimization** | Réduire le prix unitaire : engagements, remises négociées, spot ; plutôt centralisée | 05 |
| **Commitment-based discount** | Remise contre un engagement de durée : resource-based (réservation) ou spend-based (savings plan) | 05 |
| **Coverage** | Usage couvert ÷ usage éligible | 05 |
| **Utilization** | Engagement utilisé ÷ engagement acheté ; repère ~80 % pour le resource-based stable | 05 |
| **Vacancy / commitment waste** | Part de l'engagement payée mais non utilisée | 05 |
| **ESR** (Effective Savings Rate) | 1 − (dépense réelle ÷ équivalent on-demand) ; presque toujours inférieur à la remise affichée | 05 |
| **Break-even** | Mois au bout duquel l'engagement devient rentable : durée × (1 − remise) ÷ utilisation ; repère < 9 mois | 05 |
| **Spot / preemptible** | Capacité très remisée, récupérable à tout moment ; pour les workloads sans état et tolérants aux interruptions | 05 |
| **Negotiated discount / EDP** | Remise contractuelle sur un volume engagé, négociée par Procurement | 05 |
| **Shelfware** | Licences achetées et inutilisées | 05 |
| **True-up** | Régularisation à la hausse d'un contrat de licences ou d'une estimation | 05, 06 |
| **BYOL** | *Bring Your Own License* : réutiliser une licence existante dans le cloud | 05 |
| **Transition states** | Coûts doublés pendant une migration (*parallel runs*) | 05, 06 |
| **Workload placement** | Choisir la catégorie technologique et l'emplacement d'un workload | 05 |
| **Carbon efficiency / Carbon waste** | KPIs de Sustainability : carbone de la ressource optimisée ÷ carbone actuel (la terminologie parle aussi de bénéfice économique par unité de carbone) / carbone actuel − carbone optimisé | 05 |
| **AURI / PURI / NURI** | Options de paiement d'un engagement : All, Partial, No Upfront | 05 |
| **Standard / Convertible** | Engagement non modifiable / modifiable pendant la durée (plus flexible, moins remisé) | 05 |
| **Instance size flexibility** | La remise s'applique aux autres tailles de la même famille | 05 |
| **PUE** | Power Usage Effectiveness : énergie totale du data center ÷ énergie IT ; 1,0 = idéal | 05 |

## Pratique

| Terme | Définition courte | Fiche |
|---|---|---|
| **Executive sponsor** | Dirigeant qui fixe les objectifs, finance l'équipe FinOps et arbitre ; c'est la première étape d'une pratique | 06 |
| **Executive Strategy Alignment** | Relier la dépense, l'usage et l'adoption technologiques à la stratégie business (nouvelle en 2026) | 06 |
| **FinOps Practice Operations** | Structure d'équipe, culture, modèle de décision, cadence | 06 |
| **Guideline / Guardrail** | Conseil adapté au contexte / règle obligatoire pour les décisions à faible valeur | 06 |
| **Invoicing & Chargeback** | Rapprochement des factures, écritures comptables, chargeback | 06 |
| **FinOps Assessment** | Évaluation de la maturité sur un sous-ensemble de capabilities et un target group : annuelle en Crawl, trimestrielle en Run | 02, 06 |
| **FinOps Tool** | Outil logiciel qui soutient une ou plusieurs capabilities ; build, buy ou natif selon des critères documentés | 06 |
| **Intersecting Disciplines** | Coordination avec ITAM, ITSM, ITFM, Security, Sustainability là où ces disciplines existent | 06 |
| **TBM** | Technology Business Management : modèle d'ITFM avec une taxonomie standard des coûts IT | 06 |
| **State of FinOps** | Enquête annuelle de la FinOps Foundation | 01, 06 |
