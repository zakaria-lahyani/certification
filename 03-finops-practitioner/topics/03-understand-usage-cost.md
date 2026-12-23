# Domaine 1 : Understand Usage & Cost
> FinOps Certified Practitioner · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-03)

## Le principe
- **En une phrase :** avant d'optimiser, il faut voir : collecter et normaliser les coûts, les rattacher à un propriétaire, les rendre lisibles, repérer l'inattendu.
- **L'image à retenir :** les comptes d'une colocation. On rassemble les relevés de toutes les banques (ingestion), on les met au même format (FOCUS), on attribue chaque dépense à un colocataire (allocation), on affiche le tableau sur le frigo (reporting), et l'alarme sonne si la facture d'électricité triple (anomalie).
- **La question à se poser à l'examen :** cette donnée sert-elle à **payer la facture** (BilledCost) ou à **responsabiliser une équipe** (coût amorti, EffectiveCost) ? Et la réponse est-elle proportionnée à la **maturité actuelle** ?

### Arbre de décision

| L'énoncé dit… | Réponse |
|---|---|
| Rapprocher avec la facture, montant payable | **BilledCost** (seule base égale à la facture) |
| Allouer aux équipes, showback, forecast, unit economics | **EffectiveCost**, vision amortie (pas de pic d'achat) |
| Normaliser plusieurs fournisseurs (cloud, SaaS, data platform) | **Data Ingestion + FOCUS** en priorité |
| Tout ingérer, au grain le plus fin, en temps réel, dès le départ | **Faux** : la donnée utile à la maturité actuelle |
| Montrer les coûts, sans écriture comptable | **Showback** (toujours requis) |
| Imputer la dépense aux budgets P&L | **Chargeback**, capability *Invoicing & Chargeback*, si la compta l'exige |
| Coût partagé gardé au central, par décision explicite | **Informed ignore** |
| Équipes de tailles très différentes | **Proportional** (pas even split) |
| Plateforme partagée mesurable (vCPU, requêtes, Go) | **Proxy-based (variable)** |
| Des ressources sans tag chaque mois | **Shift left** (Run : création bloquée sans tags) |
| Ligne qui corrige une période déjà close | **ChargeClass = Correction** |
| Pic de coût dû à un lancement prévu | **Documenter et ajuster le coût attendu** ; Engineering prévient |
| Alertes budget mensuelles comme seule détection | Marque **Crawl** d'Anomaly Management |
| Ancien nom *Data Analysis and Showback* | **Reporting & Analytics** |

## Anatomie d'une facture cloud
Module du cours « Anatomy of a Cloud Bill » : ce qu'on trouve dans les données de facturation, avant de les ingérer et de les allouer.

| Composant | Ce que c'est | Où le retrouver en FOCUS |
|---|---|---|
| **Usage × taux** | Dépense = quantité consommée × prix unitaire. Deux leviers : consommer moins (**usage**) ou payer moins par unité (**taux**) | `ConsumedQuantity`, `PricingQuantity`, prix unitaires |
| **Prix de liste / on-demand** | Prix public par unité, sans remise ni engagement | `ListUnitPrice`, **ListCost** |
| **Remises** | Négociées (contrat), d'engagement (réservations, savings plans), paliers de volume | **ContractedCost**, `CommitmentDiscount*` |
| **Crédits** | Accordés par le fournisseur : promotion, violation de SLA, programme de migration | ChargeCategory **Credit** |
| **Amortissement** | Un achat payé d'avance, étalé sur la durée d'usage | **EffectiveCost** (l'achat vaut 0, l'usage couvert porte sa part) |
| **Taxes** | TVA et autres taxes des autorités | ChargeCategory **Tax** |
| **Granularité** | Une ligne par ressource, période (heure, parfois seconde), SKU et taux : des millions de lignes. Une même ressource peut avoir une ligne réservée et une ligne on-demand | `ChargePeriodStart/End`, `ResourceId`, `SkuId` |

- **Facture** (*invoice*) : document mensuel agrégé, montant payable. **Données de facturation** (*billing data*, ex. AWS CUR, exports Azure, FOCUS) : le détail ligne à ligne de ces coûts, mis à jour en cours de mois (cible FinOps : au moins une fois par jour). **Données d'usage** : les quantités consommées ; les métriques d'**utilisation** (CPU, mémoire) viennent du monitoring, pas de la facture.
- **Qui agit sur quel levier** : le **taux** se gère au **central** (l'équipe FinOps mène, avec Procurement et Leadership) ; l'**usage** se gère de façon **décentralisée** (Engineering, au plus près des ressources).
- Détail des colonnes : [FOCUS](03-understand-usage-cost/02-focus.md) ; blended vs unblended : plus bas, section *Billing data*.

## Fiches détaillées par sujet
- [Data Ingestion](03-understand-usage-cost/01-data-ingestion.md) — définition, 3 blocs, données obligatoires vs optionnelles, dimensionnement, KPIs de fraîcheur (Cost Visibility Delay, ETL), source unique de vérité
- [FOCUS](03-understand-usage-cost/02-focus.md) — spec ouverte v1.5, datasets, 4 colonnes de coût, billed vs amorti, règles EffectiveCost, ChargeCategory, ChargeClass, fournisseurs
- [Allocation](03-understand-usage-cost/03-allocation.md) — 3 stratégies + validation, hiérarchie et tags, méthodes de partage chiffrées, non alloué, shift left, KPIs (AAI)
- [Showback vs Chargeback](03-understand-usage-cost/04-showback-chargeback.md) — formalité, showback toujours requis, Invoicing & Chargeback (personas, maturité, KPIs), exemple de bout en bout
- [Reporting & Analytics](03-understand-usage-cost/05-reporting-analytics.md) — 3 blocs, taxonomie commune, projeté vs réel, self-service, 11 mesures de succès dont tags > 90 %
- [Anomaly Management](03-understand-usage-cost/06-anomaly-management.md) — Detect / Enable / Manage, corriger ou ajuster, personas, maturité, MTTD, cost avoidance, Anomaly Detection Rate

## Ce qu'il faut maîtriser

**Le domaine** a pour résultat de mieux comprendre comment l'organisation utilise la technologie, et ce dans **tous les FinOps Scopes**. Concrètement :
- collecter coûts, usage et métriques associées (utilisation, carbone) ;
- les **normaliser** entre sources (**FOCUS en priorité**) ;
- définir comment les **allouer** aux cost centers et aux utilisateurs internes ;
- mettre en place un **reporting** utilisable par toutes les personas.

Ses sorties **alimentent les autres domaines** et doivent être **adaptées à la maturité actuelle**.
4 capabilities, dans l'ordre logique : **Data Ingestion → Allocation → Reporting & Analytics → Anomaly Management**.

### Ancien nom → nom actuel (la banque de questions peut utiliser les anciens)

| Ancien nom (framework avant 2024-2025) | Nom actuel | Statut |
|---|---|---|
| Understand Cloud Usage & Cost (domaine) | **Understand Usage & Cost** | Confirmé : l'ancien slug `understand-cloud-usage-cost` redirige vers le domaine actuel |
| Data Ingestion & Normalization | **Data Ingestion** | Confirmé (lien « former page » sur finops.org) |
| Cost Allocation (Metadata & Hierarchy) | **Allocation** | Confirmé |
| Managing Shared Cost | fusionné dans **Allocation** (shared cost strategy) | Confirmé |
| Data Analysis and Showback | **Reporting & Analytics** | Confirmé |
| Managing Anomalies | **Anomaly Management** | Confirmé |
| Chargeback & Finance Integration | **Invoicing & Chargeback**, domaine *Manage the FinOps Practice* | Confirmé |
| Measuring Unit Costs | **Unit Economics**, domaine *Quantify Business Value* | Confirmé |

> Conséquence : **chargeback n'est plus une capability de ce domaine**. L'Allocation *prépare* le showback et le chargeback, mais la capability qui imputera formellement les coûts au système financier s'appelle **Invoicing & Chargeback** (*Manage the FinOps Practice*).

### Data Ingestion (ingestion des données)
- **Définition** : *collect, transfer, store, and normalize data from various sources*. Le but est d'obtenir un dépôt **interrogeable et contextualisé**, avec la granularité, l'accessibilité et la complétude dont toutes les capabilities et personas ont besoin.
- **Activités officielles (3 blocs)** : **Manage data sources** (identifier les sources internes et externes, leur granularité, garder le contact avec les fournisseurs de données) · **Ensure data quality** (données cohérentes et normalisées, alertes en cas de problème) · **Maintain data timeliness and availability** (concevoir le dépôt, définir la normalisation, publier les métriques d'ingestion).
- **Obligatoire** : les données de coût et d'usage des fournisseurs (cloud et autres services facturés à l'usage). **Optionnel** : facturation modifiée (prix ajustés, majorés), carbone, utilisation et performance, observabilité, on-prem, hybride et private cloud, CMDB ou ITSM, ITAM (licences, éditeurs), outils spécialisés (Kubernetes), données business (revenu, clients, transactions).
- **Qui définit le besoin ?** Allocation, Reporting & Analytics et Unit Economics fixent les sources, la granularité et la normalisation nécessaires.
- **Normalisation** : faire correspondre les champs des sources entre eux dans un modèle de données → **FOCUS** est l'approche mise en avant. **Corrélation** : tags et métadonnées d'allocation servent de clés entre jeux de données.
- **Dimensionner l'effort** : l'objectif n'est **pas** d'accumuler le jeu le plus gros et le plus granulaire en temps réel, mais la donnée qui apporte de la valeur **maintenant**. Une organisation mono-fournisseur peut n'avoir besoin d'aucune ingestion.
- **Personas** : Practitioner (sources, granularité, modèle de données, valide les données de façon proactive) · Product (données business pour les KPIs) · Finance (rapproche usage et factures, évite les retouches hors des systèmes sources) · Procurement (inscrit les exigences de données dans les contrats) · Engineering (fournit les données de monitoring, signale les écarts) · Leadership (soutient une **source unique de vérité**).

| Crawl | Walk | Run |
|---|---|---|
| Outils natifs du fournisseur, chaque source analysée séparément | Plusieurs fournisseurs ingérés au niveau ressource, métriques **normalisées** (outil tiers ou FOCUS) | Dépôt unifié (usage, coût, performance, durabilité), dimensions normalisées sur **toutes** les sources |
| Transformations manuelles en plusieurs étapes | Ajout de l'utilisation et du carbone, contrôles de complétude | Tout l'historique, contrôles qualité automatisés |

- **KPIs** :
  - données fournisseurs reçues **au moins une fois par jour** (exports AWS CUR, Azure, Google Cloud) ;
  - contrôles qualité et **FOCUS validator** réussis ;
  - incident de données analysé sous **1 jour ouvré** et résolu sous **3** ; même règle **1 / 3 jours** pour repérer puis intégrer un **changement dans une source de données** ;
  - % du coût disponible au format normalisé ;
  - **Cost Visibility Delay** = moment d'affichage du coût − moment où il est généré (Crawl ≈ un mois ; Run = au rythme du fournisseur) ;
  - **Data Update Frequency** ;
  - **ETL Processing Time**, qui doit rester plus court que l'intervalle entre deux mises à jour.

### FOCUS (FinOps Open Cost & Usage Specification)
- **Spécification ouverte** qui normalise les jeux de données de facturation des fournisseurs **IA, cloud, SaaS, data center** et autres. Ce n'est **ni un outil ni un produit**.
- Pour qui : les **fournisseurs** produisent les données au format FOCUS, les **praticiens** les consomment. Fournisseurs listés : AWS, Microsoft, Google Cloud, Oracle, Databricks, Snowflake, MongoDB, Alibaba… **Version publiée la plus récente : v1.5.**
- **Les 4 colonnes de coût** :

| Colonne | Définition FOCUS | Usage typique |
|---|---|---|
| **ListCost** | Coût au prix **suggéré par le fournisseur**, avant conditions négociées et engagements | Base pour mesurer les économies totales |
| **ContractedCost** | Coût aux **conditions négociées**, avant engagements ; **= ListCost** sans négociation | Mesurer le gain dû à la négociation |
| **BilledCost** | Coût **tel que facturé** par l'invoice issuer sur la période ; la somme par facture = **montant payable** | **Rapprochement des factures**, vision trésorerie |
| **EffectiveCost** | Coût après engagements : l'usage couvert porte **sa part de l'achat** ; la ligne d'achat porte **0** | Vision **amortie** : allocation, showback, unit economics, prévisions *(synthèse, voir plus bas)* |

- Règles FOCUS clés : usage couvert → **BilledCost = 0**, EffectiveCost = sa part de l'achat. Ligne *Purchase* d'un engagement → **EffectiveCost = 0**. Pour *Tax* et *Credit* → EffectiveCost = BilledCost. Sur la période, la somme des EffectiveCost (achat et usage couvert) = la somme des BilledCost.
- **ChargeCategory** (5 valeurs) : **Usage** (consommation) · **Purchase** (achat initial ou récurrent) · **Tax** · **Credit** (accordé par le fournisseur, ex. promo) · **Adjustment** (le reste). Un **remboursement** n'est pas une catégorie : c'est un montant **négatif** dans sa catégorie d'origine (Usage, Purchase ou Tax).
- **ChargeClass** : vide, ou **Correction** quand la ligne corrige une période **déjà close** (refund, modification de crédit).
- Autres colonnes à reconnaître : `CommitmentDiscountId/Type/Category/Status` · `PricingCategory`, `PricingUnit`, `ListUnitPrice`, `ContractedUnitPrice` · `ServiceCategory`, `ServiceName` · **ServiceProviderName** (qui vend le service ; remplace **ProviderName** depuis la v1.3) · **HostProviderName** (qui fournit l'infra sous-jacente) · **InvoiceIssuerName** (qui émet la facture, ex. une marketplace ou un revendeur).

### Billing data : billed vs amortized (facturé vs amorti)
- **Billed** : ce qui est facturé sur la période. Un engagement payé d'avance (*upfront*) tombe **en une seule fois** sur la facture du mois d'achat.
- **Amortized** : la terminologie FinOps définit l'amortissement comme le fait d'étaler un paiement **dans le temps, au rythme des bénéfices qu'il procure** (l'ancienne page *Managing Shared Cost* citait déjà en entrée des données *« adjusted and amortized »*). Le coût amorti d'une ressource **répartit le paiement initial selon l'usage**. En FOCUS, c'est ce que porte **EffectiveCost**.
- **Règle de travail** (synthèse cohérente avec Forecasting, *« discount-adjusted, amortized usage data »*, avec FOCUS, *billed basis* vs *accrual basis*, et avec Reporting, qui exige d'afficher la *cost basis* ; pas une phrase officielle, sources détaillées dans [FOCUS](03-understand-usage-cost/02-focus.md)) :

| Besoin | Base de coût | Pourquoi |
|---|---|---|
| Rapprocher avec la facture, payer, suivre la trésorerie | **Billed** | Seule base qui correspond au montant payable |
| Showback et allocation aux équipes, unit economics | **Amortized / Effective** | Évite qu'une équipe porte tout l'achat d'un mois ; reflète la consommation réelle |
| Forecast et budget | **Amortized** (discount-adjusted) | Cité tel quel par la page Forecasting |
| Mesurer les économies | List ou Contracted vs Effective | Écart prix public ou négocié vs coût réel |

- **Blended vs unblended** (terminologie, vocabulaire AWS que la banque de questions peut reprendre) :
  - **Blended rate** : taux **moyen** affiché pour un groupe de ressources similaires ; il « lisse » l'effet des réservations et des paliers sur l'ensemble des comptes ;
  - **Unblended rate / cost** : le taux et le coût **réellement facturés** à chaque ressource. Certains services ont des **taux dégressifs** avec le volume : le taux unblended varie alors selon l'usage et le moment.
  - Pour savoir **qui consomme quoi** et allouer, on part de l'unblended (ou de l'amorti) ; le blended masque les écarts entre équipes *(synthèse personnelle)*.
- **Credits et refunds** : un *Credit* vient d'un fournisseur (violation de SLA, erreur de facturation, programme de migration comme AWS MAP). Il réduit le coût (EffectiveCost = BilledCost). Un refund apparaît en montant négatif, et en *Correction* s'il porte sur une période close. Si le reporting a déjà été communiqué, il faut le rapprocher.

### Allocation (répartition des coûts)
- **Définition** : *define strategies to assign and share cost and usage using accounts, tags, labels, and other metadata*. Met en œuvre le principe **« Everyone takes ownership for their technology usage »**.
- **3 stratégies obligatoires** :
  1. **Allocation strategy** : comment les coûts sont rattachés à l'organisation (showback aux équipes, chargeback à la finance, cost centers). Plusieurs vues peuvent coexister : la finance par cost center, l'engineering par application, les opérations par environnement.
  2. **Tagging / metadata strategy** : découpage et regroupement des comptes, conventions de nommage, tags ou labels, gestion des **coûts non taggables**. Ownership : COE, Data Platform ou DevOps.
  3. **Shared cost strategy** : financer ou répartir les coûts partagés (support, réseau, plateformes communes, licences, services sans support des tags).
- **4e activité, de contrôle : Validate allocation compliance** : des mécanismes vérifient que les coûts sont bien rattachés aux regroupements de l'organisation, avec une **taxonomie** des catégories d'usage tenue à jour et une stratégie de partage documentée (et son effet sur les cibles d'allocation).
- **Entrées / sorties officielles** : l'Allocation renvoie ses besoins à **Data Ingestion** (boucle de feedback), reçoit ceux de **Reporting & Analytics**, rattache les regroupements P&L à **Invoicing & Chargeback**, s'aligne sur **Governance, Policy & Risk**, et publie un rapport de la dépense **non allouée**.
- **Re-Allocation** (terminologie) : corriger une allocation erronée pour que les bons propriétaires agissent ; c'est souvent la **première étape** pour tirer de la valeur du cloud et du SaaS.
- **Hiérarchie** (comptes, projets, folders, subscriptions, OU) = **structure**. **Tags et labels** = **granularité** et métadonnées. Les deux alimentent la correspondance. Enrichissement possible depuis CMDB, observabilité ou utilisation.
- **Informed ignore** : décision business **explicite** de budgéter un coût partagé au central sans le répartir (fréquent en début de pratique). La plupart des organisations combinent financement central et répartition.
- **Unallocatable** : coût qui *cannot be categorized and allocated directly* → **enquête manuelle** ou estimation, et KPI de suivi.
- **Shift left** : imposer propriétaire et métadonnées **à la création** plutôt que nettoyer les tags après coup.
- **Personas** : Practitioner (standards de nommage, conformité, conseille sur la granularité) · Finance (unités budgétaires, **règles de partage**) · Engineering (applique et automatise les métadonnées, respecte la stratégie) · Product (retour sur ses allocations) · Leadership (approuve, décide quand monter en granularité ou en maturité).

| Crawl | Walk | Run |
|---|---|---|
| Comptes, projets ou abonnements rattachés aux BU | Stratégie documentée à plusieurs mécanismes ; conformité bonne sur les zones clés | Allocation à **n'importe quelle granularité** |
| Nommage existant mais peu respecté ; métadonnées ajoutées à la main après déploiement | Conformité vérifiée périodiquement ; allocation possible par application | Métadonnées **préalables au provisioning** ; quasi temps réel avec correction automatique ; KPIs automatisés |
| Coûts partagés au central, sans chargeback | Coûts partagés répartis par des modèles définis (**proportionnel, fixe, égal**) ; remises réparties au prorata | Récupération des coûts partagés **intégrant les remises** ; coûts partagés distingués des coûts dédiés |

- **KPIs** : % de coûts alloués directement · % non catégorisables · % avec métadonnées correctes · délai moyen de résolution des coûts non alloués · % de déploiements sans métadonnées · **Allocation Accuracy Index** = coûts attribués directement / coût total × 100 · validation : coûts partagés répartis / coûts partagés totaux = **100 %**.

#### Décision : méthodes de répartition des coûts partagés

| Méthode | Principe | Quand | Limite |
|---|---|---|---|
| **Proportional** | Au prorata de la dépense directe (ou d'une métrique) de chaque équipe | Le défaut le plus « juste » ; la grosse équipe paie plus | Nécessite une allocation directe fiable |
| **Even split** | Total ÷ nombre d'équipes | Petites équipes comparables, coûts faibles | Injuste si les tailles diffèrent beaucoup |
| **Fixed** | Pourcentages convenus (clé fixe, ex. trafic, tickets) | Clé stable et négociée, revue périodiquement | Vieillit si l'usage évolue |
| **Proxy-based (variable)** | Part variable via une métrique proxy (requêtes, Go, vCPU) | Plateformes partagées (Kubernetes, logs) | Plus complexe à mesurer |
| **Central / informed ignore** | Budget central, pas de répartition | Crawl, montants faibles | Pas d'accountability des équipes |

#### Décision : hiérarchie vs tags

| Critère | Hiérarchie (comptes, subscriptions, projets) | Tags / labels |
|---|---|---|
| Granularité | Grosse (compte, BU, environnement) | Fine (application, service, owner) |
| Fiabilité | Élevée : chaque coût appartient à un compte | Dépend de la **conformité** |
| Ressources non taggables | Couvertes par le compte | Non couvertes → coût partagé ou non alloué |
| Quand | Socle **Crawl**, séparation forte (prod / dev, BU) | Walk/Run, plusieurs vues métiers |

> Pratique courante : on combine les deux, la hiérarchie pour la structure et les tags pour le détail.

### Showback vs chargeback
- **Règle :** le showback **montre** la consommation réelle (toujours requis) ; le chargeback l'**impute** aux budgets P&L (seulement si la politique comptable l'exige). La différence officielle est la **formalité**, et **aucun n'est plus mature** que l'autre.
- Le showback vient d'Allocation + Reporting & Analytics ; le chargeback relève d'**Invoicing & Chargeback** (*Manage the FinOps Practice*).
- Fiche de référence (définitions, personas, maturité, KPIs, exemple de bout en bout) : [Showback vs Chargeback](03-understand-usage-cost/04-showback-chargeback.md).

### Reporting & Analytics
- **Définition** : *the ability to gain insights into data by creating reporting mechanisms* pour les personas, via rapports, **dashboards, flux de données personnalisés ou API**. C'est l'une des capabilities **les plus critiques**, car presque toutes les autres en dépendent.
- Alimente : Invoicing & Chargeback, Forecasting, Budgeting, Sustainability, domaine Optimize.
- **Activités officielles (3 blocs)** : **Access data and contextual information** (périmètre et exigences, **vocabulaire et taxonomie communs**, sources et modes d'accès) · **Reporting use-cases** (rapports **ad hoc, d'investigation, showback, récurrents et formels**) · **Support reporting and analytics needs across personas** (former les personas, règles de **sensibilité des données** et droits d'accès, documentation, diffusion).
- **Sorties officielles** : prévisions avec seuils d'écart, rapports de couverture **alloué / non alloué**, rapports de rate optimization, rapports d'utilisation avec benchmarks, analyses par persona, exports pour les allied personas, **dépôt FinOps central = source de vérité**.
- **Shift left** : le rapport qui montre le réel montre aussi **l'estimation** à laquelle il est comparé.
- **Personas** : Practitioner (métriques officielles, self-service, enrichissement) · Engineering (intègre le coût à ses choix, injecte les données dans ses dashboards et files de travail) · Finance (choisit comment le coût est représenté) · Procurement, Product et Allied (expriment leurs besoins, utilisent les rapports) · Leadership (priorités coût et carbone).

| Crawl | Walk | Run |
|---|---|---|
| Dépense **réelle et tendance** seulement | Vue **estimé vs réel** | Écart estimé vs réel remonté **automatiquement** dès qu'un seuil est franchi |
| Rapports standards, filtres basiques | Vues sur mesure, showback granulaire, enrichissement (tags synthétiques), forecasts, détection d'anomalies | Données combinées (FOCUS) ; analyses intégrées aux outils d'Engineering (*data in the path*) |
| Forte dépendance à l'équipe centrale | Début de self-service | **Self-service** pour la plupart des équipes |

- ***Data in the path*** (titre du module 8 du cours) : les données de coût arrivent **là où les équipes travaillent** (dashboards d'observabilité, backlog, tickets d'Engineering) au lieu d'un portail FinOps séparé. Détail : [Reporting & Analytics](03-understand-usage-cost/05-reporting-analytics.md#data-in-the-path).

- **KPIs** :
  - **Overall Tagging Compliance > 90 %** ;
  - données de coût utiles disponibles pour toutes les core personas ;
  - produits qui publient leurs unit economics ;
  - niveau cible de couverture et d'utilisation des engagements défini ;
  - temps d'investigation réduit ;
  - suivi des dates de renouvellement (engagements, marketplace, SaaS) ;
  - les rapports indiquent **périmètre, devise, base de coût et dernier rafraîchissement**, et signalent les périodes **périmées ou incomplètes**.

### Anomaly Management (gestion des anomalies)
- **Définition** : détecter, identifier, clarifier, alerter et gérer **à temps** les événements de coût **inattendus**.
- **Anomalie** : niveau de dépense **généralement supérieur** à la dépense historique ou attendue. La terminologie parle de *« unpredicted variations resulting in increases »*. Une **baisse inattendue** peut aussi être une anomalie à investiguer (panne, service arrêté par erreur, données manquantes).
- La détection compare l'usage actuel au passé : un **lancement prévu** peut donc déclencher une alerte. Il faut le prévoir et le documenter. Analyser les **sous-catégories**, pas seulement le total. Les **métadonnées d'allocation** permettent de trouver le bon propriétaire.
- **Activités officielles (3 blocs)** :
  1. **Detect** : outils, création, journalisation et **routage** des alertes vers les responsables.
  2. **Enable** : définir les données nécessaires (retour vers Data Ingestion) et les **politiques**.
  3. **Manage** : analyser, catégoriser, traiter les **faux positifs**, enquêter, documenter anomalie et résolution.
- **Termes officiels** (terminologie *Anomaly Management*) :
  - **Severity** : classer chaque anomalie en **low / medium / high / critical** selon son impact ; idéalement, ce sont les **utilisateurs métier** qui contrôlent ces seuils ;
  - **Timescale** : un budget se suit au mois, au trimestre ou à l'année ; une anomalie se détecte **au jour** (ou sur quelques jours consécutifs). C'est pourquoi une alerte budget mensuelle ne remplace pas la détection ;
  - **Historical patterns** : la dépense passée sert de baseline ;
  - **False positive** = alerte sans anomalie réelle · **False negative** = anomalie réelle non détectée.
- **Entrées / sorties officielles** : données de **Data Ingestion**, outil de détection (fournisseur, éditeur ou maison), métadonnées et stratégie d'**Allocation** pour router vers le bon propriétaire → notifications aux parties prenantes, processus documentés, et **usage optimization** pour traiter les causes (ou éteindre les ressources inutiles).
- **Résolution** : **corriger l'environnement**, **ou ajuster le coût attendu** du périmètre, ou simplement **reconnaître l'anomalie et documenter** sa cause.
- **Personas** : Practitioner (exigences outils, seuils et fréquence convenus, lien avec les métadonnées) · **Engineering** (reçoit les alertes, enquête, documente les faux positifs, corrige, **prévient des dépenses prévues**) · Product (surveille son périmètre) · Finance (seuils de revue budget vs réel, **réserve dans les forecasts**) · Leadership (seuils d'action, politiques liées aux OKRs).

| Crawl | Walk | Run |
|---|---|---|
| Vérifs manuelles, réaction souvent **après plus d'une semaine** | Détection automatisée pour la plupart des équipes | Détection intégrée partout, automatisation (détecte, suggère, résout) |
| **Alertes budget** au lieu d'un service de détection ; niveau compte ou projet | Seuils contextuels (%, plafond, dépassement de forecast) | **Ticketing** ; seuils par composant de service et par persona |
| Équipe centrale qui route à la main | **Routage automatique** grâce aux métadonnées ; KPIs suivis | **Post-mortems** ; les résolutions passées améliorent les alertes |

- **KPIs** : nombre d'anomalies · précision (manquées, faux positifs) · coût concerné · **MTTD** · délai de notification du propriétaire · durée de résolution · coût évité **avant l'arrivée de la facture** · nombre d'alertes **suspendues** (repère les équipes non conformes) · anomalies *non actionnables* justifiées (nouveau service, test de charge, pic client) · taux d'automatisation · % d'équipes formées.

## Mind map
```mermaid
mindmap
  root((Understand Usage and Cost))
    Data Ingestion
      Collecter stocker normaliser
      Données fournisseurs obligatoires
      Livraison au moins quotidienne
      Cost Visibility Delay
      Source unique de vérité
    FOCUS
      Spec ouverte pas un outil
      BilledCost pour la facture
      EffectiveCost vision amortie
      Usage Purchase Tax Credit Adjustment
      Correction si période close
    Allocation
      Trois stratégies plus contrôle
      Hiérarchie structure tags détail
      Répartir le partagé
        Proportional au prorata
        Even split parts égales
        Fixed clé convenue
        Proxy métrique mesurée
        Informed ignore budget central
      Non allouable visible
      Shift left dès la création
    Showback vs Chargeback
      Showback toujours requis
      Chargeback si la compta l'exige
      Aucun plus mature
    Reporting and Analytics
      Taxonomie commune
      Projeté vs réel
      Self service en Run
      Tags conformes plus de 90 pour cent
    Anomaly Management
      Detect Enable Manage
      Corriger ou ajuster l'attendu
      Engineering enquête et prévient
      MTTD et coût évité
```

## Cheat codes
- **« Étiquette → Contrat → Facture → Réalité »** → les 4 colonnes de coût FOCUS dans l'ordre.
  Prix de l'étiquette (**ListCost**), prix du contrat négocié (**ContractedCost**), ce que dit la facture (**BilledCost**), ce que l'usage a vraiment coûté, engagements étalés (**EffectiveCost**).
- **« Le miroir de l'engagement : l'achat vaut 0 en Effective, l'usage couvert vaut 0 en Billed »**.
  Le montant passe d'une ligne à l'autre selon la vue : la facture le met sur l'achat, la vision amortie sur l'usage.
- **« Un Petit Taxi Coûte Assez »** → ChargeCategory : **U**sage, **P**urchase, **T**ax, **C**redit, **A**djustment.
  L'ordre suit la spec FOCUS. Et **ChargeClass = Correction** seulement si la ligne corrige une période close.
- **« Show montre, Charge impute »**.
  La différence est la **formalité** (écriture dans les budgets) : showback toujours, chargeback si la compta l'exige, aucun n'est plus mature.
- **« Hiérarchie = squelette, Tags = détails »**.
  Les comptes donnent la structure et couvrent les ressources non taggables ; les tags donnent la granularité. On combine les deux.
- **« Le gâteau partagé »** → parts égales (**even split**), selon la taille de chacun (**proportional**), selon un barème convenu (**fixed**), selon ce que chacun a mangé, mesuré (**proxy**), ou la maison paie (**informed ignore**).
  Les 5 façons de traiter un coût partagé ; informed ignore est légitime s'il est explicite.
- **« Budget au mois, anomalie au jour »**.
  C'est la notion de *timescale* : une alerte budget mensuelle arrive trop tard et ne remplace pas la détection (marque Crawl).
- **« Anomalie = inattendu, pas forcément mauvais »**.
  D'où les issues possibles : corriger l'environnement, **ajuster le coût attendu**, ou reconnaître et documenter.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 4 | Capabilities du domaine : Data Ingestion, Allocation, Reporting & Analytics, Anomaly Management | Ingérer → Allouer → Rapporter → Alerter |
| 3 + 1 | Stratégies d'Allocation (allocation, tagging, coûts partagés) + activité *Validate allocation compliance* | Trois stratégies, un contrôle |
| 3 | Blocs d'activités de Data Ingestion, de Reporting & Analytics et d'Anomaly Management (Detect, Enable, Manage) | — |
| 1 / jour | Livraison minimale des données fournisseurs (AWS CUR, exports Azure et Google Cloud) | — |
| 1 et 3 jours ouvrés | Incident de données analysé sous 1, résolu sous 3 ; changement de source repéré sous 1, intégré sous 3 | — |
| ≈ 1 mois | Cost Visibility Delay en Crawl (la donnée arrive avec la facture) ; Run = au rythme du fournisseur | — |
| > 90 % | Overall Tagging Compliance (KPI de Reporting & Analytics) | Pas 100 % |
| 100 % | Validation de la répartition : coûts partagés répartis / coûts partagés totaux | Tout le partagé est réparti |
| × 100 | Allocation Accuracy Index = coûts attribués directement / coût total × 100 | — |
| 4 | Colonnes de coût FOCUS : List, Contracted, Billed, Effective | Étiquette → Réalité |
| 5 | Valeurs de ChargeCategory | Un Petit Taxi Coûte Assez |
| 1 | Valeur possible de ChargeClass : Correction (sinon null) | — |
| 1.5 | Version FOCUS publiée la plus récente (ratifiée le 3 décembre 2026) | — |
| 1.3 | Version où ServiceProviderName remplace ProviderName | — |
| 4 | Niveaux de sévérité d'une anomalie : low, medium, high, critical | — |
| > 1 semaine | Délai de réaction aux anomalies en Crawl (on attend la facture) | — |
| < 2 / 2–7 / > 7 % | Anomaly Detection Rate (dépense IA) = coût total des pics anormaux ÷ dépense IA totale : vert, jaune, rouge | Voir la fiche Anomaly Management |

## Pièges d'examen
- « Le chargeback est plus mature que le showback » → **faux**. Le showback est **toujours requis**, le chargeback dépend de la politique comptable.
- « Le chargeback est une capability d'Understand Usage & Cost » → **faux** dans le framework actuel : c'est **Invoicing & Chargeback** (*Manage the FinOps Practice*). Une ancienne question peut citer *Data Analysis and Showback* : c'est aujourd'hui **Reporting & Analytics**.
- « Il faut la donnée la plus granulaire et la plus temps réel possible dès le départ » → **faux** : la donnée se dimensionne à la **valeur actuelle et à la maturité**.
- « Toute anomalie doit être corrigée dans l'environnement » → **faux** : on peut aussi **ajuster le coût attendu** ou simplement documenter.
- « Les alertes budgétaires suffisent comme détection d'anomalies » → caractéristique **Crawl**.
- « Un lancement prévu ne peut pas déclencher d'alerte » → **faux** : la détection compare au passé. Engineering **prévient** à l'avance.
- « Pour allouer aux équipes, utiliser le coût facturé » → **à éviter** : un achat d'engagement facturé en une fois fausse la vision. On alloue en coût amorti (EffectiveCost).
- « Pour rapprocher avec la facture, utiliser EffectiveCost » → **faux** : c'est **BilledCost**.
- « Les coûts partagés doivent toujours être répartis » → **non** : le financement central (*informed ignore*) est un choix légitime, surtout en Crawl, s'il est **explicite**.
- « Even split = proportionnel » → **non** : even = parts égales ; proportional = au prorata de la dépense ou d'une métrique.
- « FOCUS est un outil ou un produit » → **faux** : c'est une **spécification** ouverte.
- « ProviderName » dans une question récente → en FOCUS 1.3+, la colonne est **ServiceProviderName**.
- « Le blended rate est le coût réel de chaque ressource » → **faux** : c'est une **moyenne** sur un groupe de ressources ; le coût réellement facturé à la ressource est l'**unblended**.
- « Allocation = 3 stratégies, point final » → il existe aussi une activité de contrôle, **Validate allocation compliance**.
- « Une campagne mensuelle de nettoyage des tags = Run » → **non** : Run = **shift left**, métadonnées obligatoires au provisioning, création bloquée sinon.
- « Le framework fixe les montants de chaque niveau de sévérité » → **non** : il nomme 4 niveaux (**low, medium, high, critical**) ; il est préférable que les **utilisateurs métier** aient une part de contrôle sur ce classement.

## Exercice pratique
**Durée : 45 min.** Facture fictive de **mars** (EUR) pour 3 équipes : **web**, **data**, **ml**. Le 1er mars, l'équipe centrale a acheté une **réservation 1 an payée d'avance (12 000 €)** qui couvre les VM de l'équipe web, avec une **utilisation de 100 %**. Historique des GPU de ml : **≈ 1 200 €/mois**.

| # | Ligne | ChargeCategory | Tag `team` | BilledCost | EffectiveCost |
|---|---|---|---|---|---|
| 1 | VM web à la demande | Usage | web | 2 000 | 2 000 |
| 2 | VM web couvertes par la réservation | Usage | web | 0 | 1 000 |
| 3 | Réservation 1 an, upfront | Purchase | *(central)* | 12 000 | 0 |
| 4 | Compute data platform (DBU) | Usage | data | 5 000 | 5 000 |
| 5 | Stockage data lake | Usage | data | 1 500 | 1 500 |
| 6 | Entraînement GPU | Usage | ml | 3 600 | 3 600 |
| 7 | Support entreprise (forfait mensuel) | Purchase | *(partagé)* | 1 800 | 1 800 |
| 8 | Stockage sans tag | Usage | — | 700 | 700 |
| 9 | Egress réseau sans tag | Usage | — | 300 | 300 |
| 10 | Crédit promotionnel, compte ml | Credit | ml | −600 | −600 |

**Travail demandé**
1. Totaux Billed et Effective ; expliquer l'écart.
2. Coût direct par équipe, en billed puis en amorti.
3. Répartir le support (1 800 €) de 3 façons : **even split**, **proportional** (au prorata du coût direct amorti), **fixed** (clé convenue data 50 % / web 30 % / ml 20 %).
4. Calculer le **% alloué directement** (en amorti et en billed) et le % alloué après répartition du support.
5. Repérer l'anomalie et rédiger les étapes de réponse selon le framework.
6. Que faire des 1 000 € sans tag ?

<details><summary>Solution détaillée</summary>

**1. Totaux**
- Billed = 2 000 + 0 + 12 000 + 5 000 + 1 500 + 3 600 + 1 800 + 700 + 300 − 600 = **26 300 €** (= montant payable de la facture).
- Effective = 2 000 + 1 000 + 0 + 5 000 + 1 500 + 3 600 + 1 800 + 700 + 300 − 600 = **15 300 €**.
- Écart = **11 000 €** = 12 000 € d'achat facturés en mars − 1 000 € amortis ce mois-ci (12 000 / 12). Les 11 000 € restants seront amortis d'avril à février. Sur 12 mois, les deux totaux se rejoignent.

**2. Coût direct par équipe**

| Équipe | Billed | Amorti (Effective) |
|---|---|---|
| web | 2 000 | 2 000 + 1 000 = **3 000** |
| data | 6 500 | **6 500** |
| ml | 3 600 − 600 = 3 000 | **3 000** |
| Central (réservation) | 12 000 | 0 |
| Partagé (support) | 1 800 | 1 800 |
| Non alloué (sans tag) | 1 000 | 1 000 |
| **Total** | **26 300** | **15 300** |

En billed, web semble ne coûter que 2 000 € alors que ses VM consomment 3 000 € de valeur. La réservation reste « au central ». Pour le showback, on utilise donc la vision **amortie**.

**3. Répartition du support (1 800 €)**

| Équipe | Even split | Proportional (base 12 500) | Fixed (50/30/20) |
|---|---|---|---|
| web | 600 | 3 000 / 12 500 = 24 % → **432** | 30 % → 540 |
| data | 600 | 6 500 / 12 500 = 52 % → **936** | 50 % → 900 |
| ml | 600 | 24 % → **432** | 20 % → 360 |
| **Total** | 1 800 | 1 800 | 1 800 |

Contrôle : coûts partagés répartis / coûts partagés = **100 %**.
Totaux amortis avec la méthode proportionnelle : web **3 432** · data **7 436** · ml **3 432** · non alloué **1 000** → 15 300 ✓.

**4. % alloué**
- Directement, en amorti : 12 500 / 15 300 = **81,7 %**.
- Après répartition du support : 14 300 / 15 300 = **93,5 %** ; non alloué = **6,5 %**.
- En billed : directement 11 500 / 26 300 = **43,7 %** seulement. L'achat upfront écrase l'indicateur, d'où l'intérêt de suivre ce KPI en amorti.

**5. Anomalie : GPU de ml à 3 600 € contre ≈ 1 200 € (+200 %)**
- Piège : en **net**, ml affiche 3 000 € à cause du crédit de −600 €. Il faut détecter **par sous-catégorie** (la ligne GPU), pas sur le total net.
- Réponse selon le framework :
  1. **Detect** : alerte sur la ligne GPU, routée automatiquement au propriétaire ml grâce au tag `team` (Walk).
  2. **Triage** : faux positif ? Entraînement **prévu** que l'équipe aurait dû annoncer ?
  3. **Investigate** : ml engineering cherche la cause (ex. cluster GPU resté allumé, boucle d'expériences, mauvais type d'instance).
  4. **Resolve** : si c'est un gaspillage, **corriger l'environnement** (arrêt, auto-terminaison, quotas). Si c'est légitime, **ajuster le coût attendu** (forecast, budget, seuil) avec la Finance.
  5. **Document** : cause, action, coût évité ; mettre à jour les seuils ; post-mortem si l'impact est important (Run).
  6. **KPIs** : MTTD, délai de notification, durée de résolution, coût évité.

**6. Les 1 000 € sans tag**
Les garder **visibles** comme « non alloué » dans les rapports, et suivre le KPI % non catégorisable. **Enquête manuelle** : propriétaire du compte, logs de création. Correction à court terme : tag ou rattachement par la hiérarchie de comptes. Correction durable : **shift left** avec une politique qui bloque la création sans tag `team` (Run). Si la ressource **n'est pas taggable**, la traiter comme un coût partagé avec une règle explicite.
</details>

## Questions d'entraînement

**Q1. [Invoicing & Chargeback / Allocation]** Which statement about showback and chargeback is consistent with the FinOps Framework?
- A) Chargeback is more mature than showback and should replace it at the Run stage.
- B) Showback is always required; chargeback depends on organizational accounting policies.
- C) Showback requires posting costs to the general ledger.
- D) Chargeback must be in place before any allocation strategy is defined.

<details><summary>Réponse</summary><b>B.</b> Le framework dit : showback toujours requis, chargeback seulement si la politique comptable l'exige. A : aucun des deux n'est plus mature. C : c'est le chargeback qui passe en comptabilité, pas le showback. D : c'est l'inverse, l'allocation vient d'abord et sert de base au chargeback.</details>

**Q2. [Data Ingestion / FOCUS]** A finance analyst must reconcile the FinOps dataset with the provider's invoice. Which FOCUS column should be summed?
- A) EffectiveCost
- B) ListCost
- C) BilledCost
- D) ContractedCost

<details><summary>Réponse</summary><b>C.</b> La somme de BilledCost par facture doit correspondre au montant payable. A : EffectiveCost étale les achats, donc ne correspond pas à la facture du mois. B : prix public suggéré, avant remises. D : prix négocié avant engagements, pas le montant facturé.</details>

**Q3. [Data Ingestion / FOCUS]** A company buys a one-year commitment paid upfront to cover future usage. In a FOCUS dataset, what is the EffectiveCost of the Purchase row?
- A) The full upfront amount
- B) Zero
- C) One twelfth of the upfront amount
- D) Equal to its ListCost

<details><summary>Réponse</summary><b>B.</b> FOCUS impose EffectiveCost = 0 pour un achat destiné à couvrir d'autres charges : sa valeur est portée par les lignes d'usage couvertes. A : c'est le BilledCost de l'achat. C : la part mensuelle apparaît sur l'usage couvert, pas sur la ligne d'achat. D : ListCost est le prix suggéré, sans rapport avec la règle d'amortissement.</details>

**Q4. [Allocation]** Early in its FinOps journey, an organization explicitly decides to fund enterprise support centrally and not distribute it to teams for now. What is this approach called?
- A) Even split
- B) Informed ignore
- C) Chargeback
- D) Fixed allocation

<details><summary>Réponse</summary><b>B.</b> Le framework nomme « informed ignore » la décision explicite de budgéter un coût partagé au central. A et D : ce sont des méthodes de répartition, alors qu'ici rien n'est réparti. C : le chargeback impute aux budgets des équipes, ce qui est l'inverse.</details>

**Q5. [Reporting & Analytics]** A product team's monthly showback shows a huge spike in March equal to a commitment purchased upfront that month, although usage was flat. What is the most likely issue?
- A) An anomaly that must be fixed in the environment
- B) The report uses a billed (invoice) cost basis instead of an amortized cost basis
- C) Missing tags on the team's resources
- D) The FOCUS ChargeCategory was set to Credit

<details><summary>Réponse</summary><b>B.</b> En coût facturé, l'achat upfront tombe en une fois. Pour le showback, une vision amortie (EffectiveCost) reflète la consommation. Les rapports doivent d'ailleurs indiquer leur cost basis. A : l'usage n'a pas bougé, donc rien à corriger. C : des tags manquants feraient <i>baisser</i> le coût de l'équipe. D : un Credit réduirait le coût au lieu de créer un pic.</details>

**Q6. [Data Ingestion]** Which characteristic indicates Walk maturity for Data Ingestion?
- A) Each provider's data is analyzed separately in native tools
- B) Cost metrics are normalized across sources (e.g., with FOCUS) and data completeness checks exist
- C) A unified repository with all historical, performance and sustainability data and automated quality checks
- D) Manual multi-step transforms are needed to aggregate data

<details><summary>Réponse</summary><b>B.</b> Normalisation entre sources et contrôles de complétude, c'est Walk. A et D : c'est Crawl. C : c'est Run.</details>

**Q7. [Anomaly Management]** After an alert, engineering finds the cost spike was caused by a planned product launch. What is the appropriate resolution?
- A) Roll back the launch to restore the baseline
- B) Acknowledge it, document the cause and adjust the expected cost
- C) Disable anomaly detection for that account
- D) Ask procurement to renegotiate rates immediately

<details><summary>Réponse</summary><b>B.</b> Une résolution peut consister à ajuster le coût attendu ou à documenter la cause. A : on ne détruit pas de la valeur business pour un écart prévu. C : on garde la détection et on ajuste les seuils. D : le prix n'est pas la cause.</details>

**Q8. [Anomaly Management]** Which is a Crawl characteristic of Anomaly Management?
- A) Alerts integrated with ticketing systems
- B) Relying on budget alerts instead of anomaly detection, reacting more than a week later
- C) Thresholds linked to service components and personas
- D) Root-cause post-mortems for each anomaly

<details><summary>Réponse</summary><b>B.</b> Alertes budget et réaction tardive, c'est Crawl. A, C et D : ce sont des caractéristiques Run.</details>

**Q9. [Anomaly Management]** Which persona is expected to warn other personas about planned spending likely to trigger anomaly alerts?
- A) Finance
- B) Procurement
- C) Engineering
- D) Leadership

<details><summary>Réponse</summary><b>C.</b> Engineering connaît les changements prévus et doit prévenir. A : Finance fixe des seuils de revue budgétaire et prévoit une réserve. B : Procurement n'a pas de rôle direct ici. D : Leadership fixe les politiques et les seuils, sans annoncer les déploiements.</details>

**Q10. [Reporting & Analytics]** Which measure of success is listed for Reporting & Analytics?
- A) Overall tagging compliance greater than 90%
- B) Commitment utilization of 100%
- C) Mean time to detect under one hour
- D) Zero shared costs

<details><summary>Réponse</summary><b>A.</b> C'est un KPI cité tel quel. B : ce n'est pas un KPI de cette capability, et 100 % n'est pas une cible du framework. C : le MTTD relève d'Anomaly Management, sans valeur fixée. D : irréaliste, les coûts partagés se gèrent mais ne disparaissent pas.</details>

**Q11. [Allocation]** What best reflects Run maturity for reducing untagged resources?
- A) Monthly tag clean-up campaigns
- B) Ownership metadata enforced as a precondition for provisioning
- C) Allocating all untagged cost evenly across teams
- D) Switching from showback to chargeback

<details><summary>Réponse</summary><b>B.</b> C'est le shift left : métadonnées obligatoires avant création. A : c'est le nettoyage après coup que le shift left cherche à éviter (vérification périodique = Walk). C : cela masque le problème sans le résoudre. D : sans rapport avec la conformité des tags.</details>

**Q12. [Data Ingestion]** What does the "Cost Visibility Delay" KPI measure?
- A) Time between cost generation and cost being displayed
- B) Time between two successive cost data updates
- C) Duration of the ETL/normalization job
- D) Time to resolve an anomaly

<details><summary>Réponse</summary><b>A.</b> Cost Visibility Delay = moment d'affichage − moment de génération du coût. B : c'est Data Update Frequency. C : c'est ETL Processing Time. D : c'est un KPI d'Anomaly Management.</details>

**Q13. [Billing data, terminologie]** A team wants to know the actual rate charged for each of its resources, without the averaging effect of reservations across the organization. Which rate should it use?
- A) Blended rate
- B) Unblended rate
- C) List rate
- D) Contracted rate

<details><summary>Réponse</summary><b>B.</b> La terminologie FinOps définit l'unblended comme le coût réellement facturé à chaque ressource. A : le blended est un taux moyen sur un groupe de ressources, il lisse l'effet des réservations. C : c'est le prix public, avant remises. D : c'est le prix négocié, avant engagements ; il ne reflète pas ce qui est réellement facturé.</details>

**Q14. [Anomaly Management, terminologie]** Why are monthly budget alerts a poor substitute for anomaly detection?
- A) Budgets are owned by Finance, not Engineering
- B) Budgets are tracked monthly, quarterly or yearly, while anomalies should be detected daily or over a few consecutive days
- C) Budget alerts cannot be routed to teams
- D) Budgets use amortized cost while anomalies use billed cost

<details><summary>Réponse</summary><b>B.</b> C'est la notion de <b>timescale</b> de la terminologie : une anomalie détectée en fin de mois a déjà coûté plusieurs semaines. Les alertes budget à la place d'une vraie détection sont un marqueur <b>Crawl</b>. A : Engineering reçoit aussi des alertes budget. C : rien ne l'empêche. D : aucune règle de ce type.</details>

## Auto-test
1. Quelle colonne FOCUS utiliser pour rapprocher les données avec la facture du fournisseur ?
<details><summary>Réponse</summary><b>BilledCost</b> : sa somme par facture correspond au montant payable.</details>

2. Quelles sont les 3 stratégies de la capability Allocation ?
<details><summary>Réponse</summary>Allocation strategy, tagging/metadata strategy, shared cost strategy.</details>

3. Le chargeback est-il obligatoire, et dans quelle capability se trouve-t-il ?
<details><summary>Réponse</summary>Non : seulement si la politique comptable l'exige. Le showback, lui, est toujours requis. Le chargeback relève d'<b>Invoicing & Chargeback</b> (Manage the FinOps Practice).</details>

4. Une réservation 3 ans payée d'avance : comment apparaît-elle en coût facturé et en coût amorti ?
<details><summary>Réponse</summary>Facturé : tout le montant sur la facture du mois d'achat. Amorti : le montant est réparti sur la durée et porté par l'usage couvert. En FOCUS, l'EffectiveCost de la ligne Purchase vaut 0 et le BilledCost de l'usage couvert vaut 0.</details>

5. Quels sont les blocs d'activités d'Anomaly Management et les issues possibles d'une anomalie ?
<details><summary>Réponse</summary>Detect, Enable, Manage (analyser, catégoriser, faux positifs, enquêter, documenter). Issues : corriger l'environnement, ajuster le coût attendu, ou reconnaître l'anomalie et documenter sa cause.</details>

## Points non confirmés
- Certaines anciennes versions du framework auraient placé **Forecasting** dans ce domaine (vu seulement sur une ancienne page Microsoft, absent de la page Microsoft Learn actuelle). Aujourd'hui, Forecasting est dans *Quantify Business Value*.

## Sources
- Domaine : https://www.finops.org/framework/domains/understand-usage-cost/
- Data Ingestion : https://www.finops.org/framework/capabilities/data-ingestion/
- Allocation : https://www.finops.org/framework/capabilities/allocation/
- Reporting & Analytics : https://www.finops.org/framework/capabilities/reporting-analytics/
- Anomaly Management : https://www.finops.org/framework/capabilities/anomaly-management/
- Invoicing & Chargeback : https://www.finops.org/framework/capabilities/invoicing-chargeback/
- Forecasting (données amorties) : https://www.finops.org/framework/capabilities/forecasting/
- Unit Economics (ancien nom) : https://www.finops.org/framework/capabilities/unit-economics/
- Ancienne capability Data Analysis and Showback : https://www.finops.org/framework/previous-capabilities/analysis-showback/
- Ancienne capability Managing Shared Cost : https://www.finops.org/framework/previous-capabilities/manage-shared-cloud-cost/
- Domaines : https://www.finops.org/framework/domains/
- Terminologie (blended / unblended, credit, severity, timescale, re-allocation, false positive / negative) : https://www.finops.org/assets/terminology/
- FOCUS : https://focus.finops.org/ · spec v1.5 : https://focus.finops.org/docs/specification/v1-5/
- Colonnes FOCUS v1.5 : `billed-cost`, `effective-cost`, `list-cost`, `contracted-cost`, `charge-category`, `charge-class`, `service-provider-name` sous https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/
- Anatomie d'une facture (dépense = usage × taux, taux centralisé, usage décentralisé) : *Cloud FinOps*, 2e éd., chap. 5 « Anatomy of the Cloud Bill » (https://www.oreilly.com/library/view/cloud-finops-2nd/9781492098348/ch05.html) ; terminologie FinOps (*Cost & Usage Data*, *Amortization*, *Credit*)
- Contenu FinOps Foundation sous licence CC BY 4.0, paraphrasé en français.
