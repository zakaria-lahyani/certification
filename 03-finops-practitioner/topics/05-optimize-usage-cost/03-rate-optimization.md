# Rate Optimization — FinOps Certified Practitioner
> Fiche détaillée du sujet « Rate Optimization » de la mind map de [05 — Optimize Usage & Cost](../05-optimize-usage-cost.md). Domaine officiel : **Optimize Usage & Cost** (capability **Rate Optimization**).

## L'essentiel en 5 lignes
- **Rate Optimization** : gérer les **taux payés** pour les ressources de chaque catégorie technologique : **remises négociées**, engagements **resource-based** (Reserved Instances, Committed Use Discounts) et **spend-based** (Savings Plans), remises d'usage et programmes, ressources **interruptibles** (spot) ; ancien nom **Managing Commitment Based Discounts**.
- Un engagement est un **coupon** qui *peut couvrir* certaines ressources en cours d'exécution, **pas une ressource** : s'il n'y a rien à couvrir, on paie quand même (**vacancy**). **Plus c'est restrictif, plus c'est remisé** ; plus c'est long, plus c'est remisé.
- **Coverage** = part de l'usage éligible couverte par des engagements ; **Utilization** = part de l'engagement réellement utilisée ; **ESR** = **1 − (dépense réelle ÷ dépense équivalente on-demand)**.
- **Break-even** ≈ **durée × (1 − remise) ÷ utilisation** (exemple officiel : 12 mois, 33 % de remise → 8 mois à 100 %, 8,9 à 90 %, 10 à 80 %).
- Repères officiels : utilisation resource-based **~80 %** (upper waterline) pour l'usage stable, **break-even < 9 mois**, **ROI > 10 %**, vacancy détectée **au jour près**, achats **étalés sur l'année** ; portefeuille géré **en central** (principe 5).

## Pay less per unit
### Définition et périmètre
- Rate Optimization agit sur le **taux** ; Usage Optimization agit sur la **quantité** ([02](02-usage-optimization.md)). Coût = quantité × taux.
- Périmètre : cloud, IA, SaaS, licences, data cloud platforms, data centers (pas seulement le cloud public).
- **Remises négociées** : en général gérées par **Procurement**, avec les données d'usage fournies par FinOps.
- L'équipe **FinOps centrale coordonne** les achats d'engagements, **même ceux achetés par d'autres équipes**.

### Les 4 blocs d'activités officielles
| Bloc | Contenu |
|---|---|
| **Create a commitment discount strategy** | S'aligner avec Engineering sur les besoins en ressources et la flexibilité ; fixer une **remise cible par catégorie technologique** |
| **Support negotiated discounts** | Fournir à Procurement la consommation **historique et prévue** et les principaux **cost drivers** |
| **Manage Commitment Discounts** | Choisir les types de remise ; calculer **bénéfice, impact et capacité inutilisée** ; rapporter **coverage et vacancy** ; évaluer les modèles resource-based et spend-based des fournisseurs |
| **Use other mechanisms to optimize rate** | **Spot**, offres **marketplace**, promotions ; comparer les approches ; envisager une autre technologie ou un autre lieu ; architecturer pour des services rentables |

### Les mécanismes
| Mécanisme | Engagement | Remise | Flexibilité | Qui |
|---|---|---|---|---|
| **On-demand** (tarif par défaut) | Aucun | 0 | Totale | — |
| **Resource-based** (RI, CUD, réservations) | Une **quantité d'usage** (type, région, taille) | Plus forte | Faible | FinOps central |
| **Spend-based** (Savings Plans, Flex CUDs) | Un **montant de dépense** horaire | Un peu moindre | Forte (familles, régions) | FinOps central |
| **Negotiated discount** (accord d'entreprise) | Objectifs de dépense ou d'usage sur une durée | Variable, souvent sous **NDA** | Contractuelle | **Procurement** |
| **Spot / preemptible** | Aucun | Très forte | Capacité **récupérable** | Engineering (architecture) |
| **Marketplace, promotions, programmes** | Variable | Variable | Variable | FinOps + Procurement |

### Séquencement usage / rate
- Idéalement l'usage d'abord, **mais** « attendre que l'usage soit entièrement optimisé avant d'envisager la rate optimization **mènera presque toujours à payer plus qu'une approche équilibrée** ».
- **Conflits** : un engagement peut entrer en conflit avec le rightsizing → économies **comptées deux fois**, ou paiement de ressources qui **n'existent plus** sous leur forme d'origine.
- Durabilité : ne pas payer des réservations pour de la **capacité inutile** (un engagement peut décourager la réduction de taille, voir [05](05-sustainability.md)).
- **Shift left** : comparer prix et options d'engagement **avant** l'achat, pas renégocier après.
- **FOCUS** inclut les engagements contractuels dans un **jeu de données séparé** (*Contract Commitment*, colonnes ContractCommitmentId, ContractCommitmentCost, etc.) pour comparer et suivre les engagements entre fournisseurs ([FOCUS](../03-understand-usage-cost/02-focus.md)).

## Resource based
- **Définition** (Commitment Discounts Overview) : remise en échange d'un engagement sur une **quantité d'usage** ; exemples : AWS et Azure **Reservations**, GCP **CUDs**.
- **Avantage** : remises plus élevées. **Risque** : sous-utilisation quand les besoins techniques changent (rightsizing, modernisation, migration).
- Règle : **plus l'engagement est spécifique, plus la remise est forte**.

### Vocabulaire officiel (terminologie)
| Terme | Définition | Effet |
|---|---|---|
| **Standard vs Convertible** (AWS) | Standard : rien ne change pendant toute la durée ; Convertible : on peut changer de caractéristiques | La flexibilité **réduit la remise** |
| **Instance Size Flexibility** | La remise s'applique **automatiquement** à d'autres **tailles de la même famille** ; elle va d'abord aux **plus petites** ressources éligibles | Limite la vacancy après un rightsizing |
| **Zone flexibility** | Couvrir l'usage correspondant dans **toutes les zones** d'une région | Plus flexible qu'un engagement zonal |
| **Commitment scope** | Granularité **régionale ou zonale** de l'engagement | À choisir selon le besoin |
| **Capacity Reservation** | **Garantir** de la capacité dans une région ou une zone quand elle est contrainte ; disponible en réservation de capacité **on-demand** ou via **certains types** d'engagements | But premier : la capacité, pas la remise |
| **Tenancy** | Matériel **dédié** à une organisation ou **partagé** | Le dédié coûte en général plus cher **(à vérifier)** |

## Spend based
- **Définition** : remise en échange d'un engagement sur un **montant de dépense** ; exemples : AWS Savings Plans, Azure Savings Plans, GCP Flexible CUDs.
- **Avantages** : plus **flexibles** (plusieurs familles, régions, parfois services), moins de surveillance et de cycles d'achat.
- **Risque** : **sur-engagement** si l'usage baisse (le playbook ESR suggère alors des instruments plus flexibles ou de laisser expirer).
- Repère de la page Rate Optimization pour le spend-based : acheter des engagements offrant **au moins 90 % d'économies par dollar d'engagement**, dimensionnés par rapport à un **seuil établi du pic d'usage variable** (formulation de la page peu explicite, méthode de calcul non donnée : **à vérifier**).
- Dans **FOCUS** : `CommitmentDiscountCategory` = **Usage** (resource-based, quantité en heures d'instance par exemple) ou **Spend** (spend-based, quantité en devise) ; la colonne ne concerne que les engagements, **pas les remises négociées**.

### Paramètres communs aux deux familles
| Terme | Définition | À retenir |
|---|---|---|
| **Commitment Length** | Durée de l'engagement, en général **1 ou 3 ans** | 3 ans = plus remisé |
| **Payment Option** : **AURI / PURI / NURI** | All / Partial / No Upfront Reserved Instance | Chaque option a un impact de trésorerie et un taux d'économie différents |
| **Discount scope** | Contexte de facturation où la remise s'applique (compte de facturation ou projet GCP, organisation ou compte AWS) | Partage entre comptes ou non |
| **Queueing purchase** | Planifier un achat à l'avance (date, ressource) | Renouveler **avant** l'expiration, sans trou de couverture ; pas supporté partout |
| **Commitment renewal mechanism** | Renouvellement manuel, automatique ou planifié | Selon le fournisseur |
| **Commitment volume discounts** | Remise supplémentaire pour un gros portefeuille, souvent au-delà d'un seuil de dépense dans une région | Argument pour l'achat central |

### Options de paiement : nuances par fournisseur (Commitment Discounts Overview)
| Fournisseur | Options | Effet sur la remise |
|---|---|---|
| AWS | All Upfront, Partial Upfront (**au moins 50 %** d'avance), No Upfront | All Upfront = économie la plus forte, No Upfront = la plus faible |
| Azure | Tout d'avance ou mensuel | **Pas de remise supplémentaire** pour le paiement d'avance |
| GCP (CUD, Flex CUD) | Mensuel uniquement | — |

### Amortissement : exemple chiffré
Réservation 3 ans payée **36 000 €** d'avance (AURI).
- **Coût facturé** (*billed*) : 36 000 € le mois de l'achat, 0 ensuite → la vision de l'équipe est faussée.
- **Coût amorti** (*amortized*, EffectiveCost dans FOCUS) : 36 000 ÷ 36 = **1 000 €/mois** pendant 36 mois.
- PURI fictif : 18 000 € d'avance + 450 €/mois → coût amorti = 18 000 ÷ 36 + 450 = **950 €/mois**.
- L'allocation de l'amorti aux équipes relève d'[Allocation](../03-understand-usage-cost/03-allocation.md).

## Negotiated discounts
- **Définition (terminologie)** : contrat où le client s'engage sur des **objectifs de dépense ou d'usage** pendant une durée, contre des taux remisés sur une liste de SKUs ; **personnalisé** au compte du client, souvent sous **non-disclosure**.
- **Procurement** négocie ; **FinOps** fournit l'historique, la prévision et les cost drivers ; Finance et Leadership valident.
- Dans FOCUS, l'effet de la remise négociée se voit dans **ContractedCost** (prix contractuel) par rapport à **ListCost** (prix catalogue).

## Spot needs architecture
- **Définition (terminologie)** : instances **pre-emptible / spot**, remisées, que le fournisseur peut **arrêter** quand il a besoin de la capacité (AWS Spot, Azure Spot…).
- Spot peut aussi être compté comme **usage optimization**, car il faut **modifier le workload** pour l'utiliser.
- Bons candidats : batch **idempotent, relançable, sans état**, CI, rendu, entraînement avec checkpoints, nœuds de calcul élastiques.
- Mauvais candidats : base de données à états, API cœur à SLA strict, application licenciée liée à un hôte.
- Maturité : **Crawl** spot situationnel → **Walk** recommandations spot régulières → **Run** spot intégré aux patterns d'usage, l'automatisation identifie les candidats.
- **Product** identifie les services critiques et coordonne avec Engineering l'usage du spot ou du scaling.

## Coverage vs Utilization
### Définitions officielles
| Métrique | Définition (terminologie) | Formule | Ce qu'un mauvais chiffre signifie |
|---|---|---|---|
| **Coverage** | Part des workloads **éligibles** couverte par des engagements actifs sur la période | Usage éligible couvert ÷ usage éligible total | Basse = on paie l'**on-demand** |
| **Commitment Utilization** | Part des engagements actifs **utilisée** sur la période | Engagement utilisé ÷ engagement total | Basse = on paie du **vide** |
| **Vacancy** | Portion d'un engagement **inutilisée** sur une période | 1 − utilization | Coût perdu |

- **Commitment Utilization Score** (KPI officiel) = **(Used Commitment ÷ Total Commitment) × 100** ; proche de 100 % = bonne prévision ; bien plus bas = engagements inutilisés (*shelfware*) ; la page ajoute que des valeurs **au-delà de 100 %** révèlent une **exposition aux tarifs on-demand** (besoin supérieur à l'engagement).
- **Percentage of Commitment Discount Waste** = **(coût de l'engagement inutilisé ÷ coût total de l'engagement) × 100**.
- **Consumption versus Commitment** (SaaS) = unités consommées ÷ unités engagées ; > 1 = **risque de dépassement** (overage) ; nettement < 1 = sous-usage, ajuster les engagements.
- Dans FOCUS : `CommitmentDiscountStatus` = **Used** (charge qui consomme l'engagement) ou **Unused** (partie inutilisée).

### Exemple chiffré
Usage de compute éligible : **50 000 €/mois** en équivalent on-demand (ODE). Engagement acheté : **35 000 € ODE/mois** à **30 %** de remise (coût 24 500 €/mois). Le mois dernier, **31 500 € ODE** d'usage ont consommé l'engagement (des pics tombaient hors des familles couvertes).
1. Coverage = 31 500 ÷ 50 000 = **63 %**.
2. Utilization = 31 500 ÷ 35 000 = **90 %** ; vacancy = **10 %**.
3. Coût de la vacancy = 3 500 × 0,70 = **2 450 €** ; waste % = 2 450 ÷ 24 500 = **10 %**.
4. Dépense réelle = 24 500 (engagement) + 18 500 (usage non couvert à l'on-demand) = **43 000 €**.
5. ESR = 1 − 43 000 ÷ 50 000 = **14 %** (remise affichée : 30 %).

### Coverage trop haute : l'Optimal Coverage Point
Profil horaire simplifié : **16 h/jour à 100 unités ODE/h** et **8 h/jour à 60**. Remise **30 %** (une unité engagée coûte 0,70).
| Engagement (unités/h) | Coût engagement / jour | On-demand restant | Dépense / jour | ESR | Coverage | Utilization |
|---|---|---|---|---|---|---|
| 0 | 0 | 2 080 | 2 080 | 0 % | 0 % | — |
| **60** (le creux) | 60 × 0,70 × 24 = 1 008 | 16 × 40 = 640 | **1 648** | **20,8 %** | 1 440 ÷ 2 080 = 69,2 % | **100 %** |
| 100 (le pic) | 100 × 0,70 × 24 = 1 680 | 0 | **1 680** | **19,2 %** | **100 %** | 2 080 ÷ 2 400 = 86,7 % |

- On-demand total : 16 × 100 + 8 × 60 = **2 080** unités/jour.
- Couvrir le pic donne **100 % de coverage mais un ESR plus bas** : la vacancy (8 h × 40 × 0,70 = 224/jour) dépasse les économies supplémentaires (16 × 40 × 0,30 = 192/jour).
- **Règle marginale** : une unité engagée de plus vaut le coup si elle est utilisée une fraction du temps **f > 1 − remise**. Ici f = 16 ÷ 24 = 66,7 % < 70 % → non. Avec **40 %** de remise, 66,7 % > 60 % → oui : une **remise plus forte éloigne l'optimal coverage point du creux** (Commitment Discounts Overview).
- **Optimal Coverage Point** : le niveau où le **gaspillage ajouté** par l'engagement inutilisé **dépasse les économies supplémentaires**.

## ESR and break even
### Effective Savings Rate (ESR)
| Version | Formule | Usage |
|---|---|---|
| Option 2 (page Rate Optimization) | **1 − (Actual spend with discounts ÷ Equivalent spend at on-demand rates)** | Calcul de tête |
| Option 1 | (Commitment discount savings − cost to achieve those savings) ÷ compute on-demand equivalent spend | Inclut outils, temps, prestations |
| Playbook ESR | Cloud Savings Generated ÷ ODE Spend ; ex. 5 000 $ ÷ 10 000 $ = **50 %** | ESR = ROI des instruments de remise |
| FOCUS (use case, v1.3 à v1.5) | **(ContractedCost − EffectiveCost) ÷ ContractedCost** | Données FOCUS ; exclut les lignes d'achat (`ChargeCategory = 'Purchase'` avec `BilledCost > 0` et `EffectiveCost = 0`) |
| Modèle mental (playbook) | Utilization × Coverage × Discount ; ex. 90 % × 100 % × 50 % = **45 %** | **Approximation** |

- **Exemple FOCUS** : ListCost 120 000 €, ContractedCost 100 000 € (remise négociée), EffectiveCost 78 000 € → ESR FOCUS = (100 000 − 78 000) ÷ 100 000 = **22 %** ; l'économie totale vs catalogue est 1 − 78 000 ÷ 120 000 = **35 %**. L'ESR FOCUS mesure l'effet des **engagements** au-dessus du prix contractuel.
- **Limite du modèle mental** : dans l'exemple d'Optimal Coverage Point (engagement 100), U × C × D = 86,7 % × 100 % × 30 % = **26 %**, alors que l'ESR réel est **19,2 %** : le produit ignore le coût de la vacancy.
- **Benchmarks du playbook** (données AWS d'un éditeur) : médiane **0 %**, 75e percentile **23 %**, 98e percentile **46 %** ; ordre de grandeur, pas une cible officielle.
- **ESR négatif** : on paie plus que l'on-demand → **sur-engagement** ou engagements sous-utilisés ; laisser expirer ou ajuster.
- La **sous-utilisation** et un **usage non couvert élevé** font **tous deux** baisser l'ESR. Un ESR élevé dû à une baisse d'usage peut être temporaire.
- L'ESR est presque toujours **inférieur** au taux de remise affiché.

### Break-even point
- **Définition (terminologie, Commitment Break Even Point)** : temps estimé pour **récupérer le coût total** d'un engagement (avance + mensualités) grâce aux économies qu'il génère ; après ce point, l'engagement **ne perd plus d'argent** globalement.
- **Formule officielle** (Commitment Discounts Overview) : **Commitment Term × (coût total de l'engagement ÷ coût d'origine de l'usage remisé)**.
- Forme pratique : avec une remise d et une utilisation u, **BEP = durée × (1 − d) ÷ u**.

**Exemple officiel** : on-demand **1,50 $/h**, engagé **1,00 $/h** (33 % de remise), durée **12 mois** (8 760 h ; 730 h/mois).
| Utilisation | Calcul | Break-even |
|---|---|---|
| 100 % | 12 × 1,00 ÷ 1,50 = 12 × 0,667 | **8 mois** |
| 90 % | 8 ÷ 0,90 | **≈ 8,9 mois** |
| 80 % | 8 ÷ 0,80 | **10 mois** |

Vérification cumulée (tableau de la page) : engagement 730 $/mois ; valeur on-demand consommée à 100 % = 1 095 $/mois. Au mois 8 : 8 × 730 = **5 840 $** payés vs 8 × 1 095 = **8 760 $** = coût total de l'engagement (12 × 730) → remboursé.

**Autres calculs types**
| Durée | Remise | Utilisation | Break-even | Conforme au repère < 9 mois ? |
|---|---|---|---|---|
| 12 mois | 35 % | 100 % | 12 × 0,65 = **7,8 mois** | Oui |
| 12 mois | 40 % | 100 % | 12 × 0,60 = **7,2 mois** | Oui |
| 12 mois | 35 % | 87,5 % | 7,8 ÷ 0,875 = **8,9 mois** | Limite |
| 36 mois | 55 % | 100 % | 36 × 0,45 = **16,2 mois** | Non : un 3 ans dépasse en général le repère, d'où un risque plus élevé |

- Piège de calcul : multiplier par la **remise** (12 × 0,40 = 4,8) au lieu du **taux payé** (12 × 0,60 = 7,2).

## Centralized portfolio
- **Principe 5** (*FinOps should be enabled centrally*) : la rate, commitment and discount optimization est mieux **centralisée** (économies d'échelle) et laisse les ingénieurs se concentrer sur l'usage ([principes](../01-principes-scopes-personas/02-six-principes.md)).
- Gérer les engagements **centralement sur tout le parc**, pas par sous-compte ; intégrer les changements de capacité prévus et les remises d'entreprise négociées.

| | Centralisé (recommandé) | Décentralisé |
|---|---|---|
| Avantages | Portefeuille unique, moins de risque d'achats en silo ; utilization, coverage et coût du capital pilotés et rapportés équitablement ; bénéfice maximal pour l'organisation | L'équipe qui porte le gaspillage est **plus motivée** à valider ses prévisions |
| Difficulté | Il faut de la visibilité sur la consommation et la stratégie d'Engineering | Supervision difficile, achats ad hoc (caractéristique **Crawl**) |

### Repères officiels (Measures of success)
| Repère | Valeur |
|---|---|
| Utilisation des engagements resource-based, usage stable | **~80 %** (*upper waterline*) |
| Break-even | **dans les 9 mois** |
| Retour sur investissement | **> 10 %** |
| Spend-based | **≥ 90 %** d'économies par dollar engagé, face à un seuil de pic d'usage variable **(à vérifier)** |
| Détection des engagements inutilisés | **Résolution journalière** |
| Expirations | Prévenir assez tôt pour planifier les renouvellements |
| Calendrier d'achat | **Étaler sur l'année** pour que certains engagements expirent toujours |
| Mesure globale | ESR pour resource-based **et** spend-based |

- Traiter les engagements comme des **investissements** : coût sur toute la durée vs économies livrées ; aligner les durées sur les cycles de vie des ressources.
- Le Commitment Discounts Overview cite **60 à 90 jours** de données d'usage pour un renouvellement et une **revue mensuelle** de l'utilisation.

### Exemple chiffré : l'échelle d'achats (laddering)
Besoin stable estimé à **40 000 € ODE/mois**.
- Option 1 : un seul achat 1 an en janvier → en décembre, **100 %** du portefeuille expire d'un coup ; une seule fenêtre de réajustement par an.
- Option 2 (en régime établi) : **4 tranches de 10 000 € ODE** d'1 an, qui expirent fin mars, fin juin, fin septembre et fin décembre → chaque trimestre, **25 %** du portefeuille expire et peut être réajusté (baisse après rightsizing, passage au spend-based).
- Si Engineering réduit l'usage stable à 30 000 € à partir de mai : avec l'option 2, on ne renouvelle pas la tranche qui expire fin juin → vacancy de **2 mois** (mai-juin) sur 10 000 € ODE, soit 2 × 10 000 × (1 − remise) ; avec l'option 1, vacancy de **8 mois** (mai-décembre) sur le même montant.

## Maturité Crawl / Walk / Run
| Niveau | Critères officiels (paraphrase) |
|---|---|
| **Crawl** | Stratégie de base ; **on-demand ou tarif habituel par défaut**, sans comparaison ; Procurement gère les contrats avec peu d'apport FinOps ; **équipes qui achètent seules, ad hoc**, souvent lors d'un pic de dépense ; coverage et remises effectives **très basses** ; spot situationnel |
| **Walk** | Stratégie plus élaborée ; prix, engagement, **marketplace** et **BYOL** comparés à une **demande validée** avant achat ; Procurement et FinOps coordonnés sur les prévisions ; **FinOps central** analyse et rapporte ; engagements surtout sur le compute ; **cadence d'achat régulière** avec Engineering et Finance ; **alertes de baisse d'utilisation** ; recommandations spot régulières |
| **Run** | Stratégie **automatisée** avec seuils et KPIs ; portefeuille **rééquilibré en continu** (true-up ou échange automatiques) ; cycles d'achat fréquents déclenchés par l'automatisation ; **allocation automatique des remises** ; lien avec rightsizing, utilisation, refactoring ; spot intégré ; licences, durabilité et architecture pris en compte |

## Personas
| Persona | Rôle |
|---|---|
| **FinOps Practitioner** | Pilote la rate optimization **centrale** et les achats ; connaît tous les mécanismes ; construit la stratégie |
| **Engineering** | Partage l'usage actuel et prévu et les **gros changements** ; intègre les coûts remisés au reporting |
| **Finance** | Fixe les règles ; valide demande et flexibilité ; modélise **prépaiement, niveaux d'achat, approbations**, impact sur les centres de coût |
| **Procurement** | Compare les options, **négocie** avec les fournisseurs |
| **Product** | Identifie les **services critiques** ; coordonne spot et scaling avec Engineering |
| **Leadership** | Fixe stratégie et **politique** avec Finance et FinOps ; soutient l'**achat central** |
| **Allied (ITAM)** | Coordonne l'impact des licences sur les mécanismes de taux |

- Entrées officielles : recommandations de Usage Optimization, Rate Optimization, Architecting & Workload Placement, Sustainability. Sorties : **stratégie** et **recommandations** de rate optimization.

## Tableaux de comparaison / de décision
| Situation | Choix |
|---|---|
| Base stable 24/7, architecture figée pour 3 ans | **Resource-based**, durée longue |
| Base stable mais familles et régions qui vont changer | **Spend-based** |
| Rightsizing prévu dans la même famille | Resource-based avec **instance size flexibility**, ou spend-based |
| Batch interruptible | **Spot** |
| Workload nouveau, imprévisible ou court | **On-demand** |
| Gros volume pluriannuel avec un fournisseur | **Negotiated discount** (Procurement) |
| Remplacer un engagement qui expire sans trou | **Queueing purchase** |
| Garantir de la capacité pour un événement | **Capacity reservation** |

| Signal | Diagnostic | Action |
|---|---|---|
| Coverage basse, utilization 100 % | Sous-engagé | Acheter sur la base stable |
| Coverage 100 %, utilization 80 % | Sur-engagé sur les pics | Ne pas renouveler la part du pic |
| Utilization en baisse après rightsizing | Vacancy | Échange, convertible, flexibilité de taille |
| ESR négatif | Engagements et usage mal alignés | Laisser expirer, ajuster |

## Pièges d'examen
- Confondre **coverage** (côté usage) et **utilization** (côté engagement).
- Viser **100 % de coverage** : au-delà de l'optimal coverage point, l'ESR baisse.
- Croire que le **spend-based** est le plus remisé : il est plus **flexible**, en général moins remisé.
- Croire qu'un **convertible** est plus remisé qu'un standard : la flexibilité se paie.
- Calculer le break-even avec la remise (12 × 0,40) au lieu du taux payé (12 × 0,60).
- Confondre **ESR** et **taux de remise** : l'ESR est presque toujours plus bas.
- Attendre la fin du rightsizing pour acheter : le framework dit que cela coûte presque toujours plus cher.
- Faire négocier l'accord d'entreprise par FinOps seul : c'est **Procurement**, avec les données FinOps.
- Laisser chaque équipe acheter ses réservations : **Crawl** ; cible = portefeuille **central**.
- Croire qu'une utilisation de 80 % est un échec : c'est le repère pour le resource-based stable.

## Questions flash
1. Usage éligible 50 000 $, couvert 35 000 $ : coverage ?
<details><summary>Réponse</summary>

35 000 ÷ 50 000 = **70 %**.
</details>

2. Engagement 10 000 $/mois, 8 500 $ appliqués : utilization et waste % ?
<details><summary>Réponse</summary>

Utilization **85 %**, waste **15 %** (vacancy payée).
</details>

3. Dépense ODE 100 000 $, dépense réelle 78 000 $ : ESR ?
<details><summary>Réponse</summary>

1 − 0,78 = **22 %**.
</details>

4. Engagement 1 an, 40 % de remise, utilisation 100 % : break-even ?
<details><summary>Réponse</summary>

12 × 0,60 = **7,2 mois**, sous le repère de 9 mois.
</details>

5. Break-even de l'exemple officiel (1,50 $ vs 1,00 $/h, 12 mois) à 80 % d'utilisation ?
<details><summary>Réponse</summary>

8 ÷ 0,80 = **10 mois**.
</details>

6. Quels sont les trois repères chiffrés « 80 / 9 / 10 » ?
<details><summary>Réponse</summary>

Utilisation resource-based **~80 %** sur l'usage stable, break-even **dans les 9 mois**, ROI **> 10 %**.
</details>

7. Pourquoi le spot peut-il compter comme usage optimization ?
<details><summary>Réponse</summary>

Parce qu'il faut **modifier le workload** pour le supporter (capacité récupérable par le fournisseur).
</details>

8. Formule ESR en colonnes FOCUS ?
<details><summary>Réponse</summary>

**(ContractedCost − EffectiveCost) ÷ ContractedCost**.
</details>

9. Qu'est-ce que l'instance size flexibility et à quelles ressources la remise va-t-elle d'abord ?
<details><summary>Réponse</summary>

La remise s'applique automatiquement aux autres tailles de la même famille ; elle va d'abord aux **plus petites** ressources éligibles.
</details>

10. Pourquoi étaler les achats d'engagements sur l'année ?
<details><summary>Réponse</summary>

Pour que **certains expirent toujours** et permettent une **réévaluation régulière** du portefeuille.
</details>

## Sources
- https://www.finops.org/framework/capabilities/rate-optimization/ — définition, coupons, séquencement, activités, maturité, personas, repères 80 % / 9 mois / 10 % / 90 % spend-based, résolution journalière, KPIs (Commitment Utilization Score, Consumption vs Commitment, ESR options 1 et 2, Commitment Discount Waste), dataset FOCUS des engagements
- https://www.finops.org/assets/terminology/ — Coverage, Commitment Utilization, Commitment Break Even Point, Vacancy, Negotiated discount, AURI/PURI/NURI, Standard/Convertible, Instance Size Flexibility, Zone flexibility, Commitment/Discount scope, Capacity Reservation, Queueing purchase, Renewal mechanism, Volume discounts, Tenancy, Spot, Amortization, Commitment Length, Payment Option
- https://www.finops.org/wg/commitment-based-discounts-overview/ — formule et exemple de break-even (8 / 8,88 / 10 mois), optimal coverage point, centralisé vs décentralisé, options de paiement par fournisseur, 60-90 jours de données
- https://www.finops.org/wg/how-to-calculate-effective-savings-rate-esr/ — formules ESR, modèle mental 90 × 100 × 50 = 45 %, benchmarks 0 / 23 / 46 %, ESR négatif
- https://focus.finops.org/docs/use-cases/v1-5/determine-effective-savings-rate — ESR en colonnes FOCUS et requête
- https://focus.finops.org/docs/specification/v1-5/ — colonnes CommitmentDiscount*, dataset Contract Commitment
- https://focus.finops.org/docs/specification/v1-4/columns/cost-and-usage/commitment-discount-status/ — valeurs Used / Unused
- https://www.finops.org/framework/principles/ — principe 5

Contenu paraphrasé du FinOps Framework (FinOps Foundation, licence CC BY 4.0). Les montants hors exemples officiels sont fictifs.
