# Allocation — FinOps Certified Practitioner
> Fiche détaillée du sujet « Allocation » de la mind map de [03 — Understand Usage & Cost](../03-understand-usage-cost.md). Domaine officiel : **Understand Usage & Cost** (capability *Allocation*).

## L'essentiel en 5 lignes
- **Définition** : *define strategies to assign and share cost and usage using accounts, tags, labels, and other metadata* ; met en œuvre le principe **« Everyone takes ownership for their technology usage »**.
- **3 stratégies** obligatoires : **Allocation strategy**, **Tagging / metadata (& hierarchy) strategy**, **Shared cost strategy** ; plus une activité de contrôle : **Validate allocation compliance**.
- **Hiérarchie** (comptes, subscriptions, projets, folders, OU) = la **structure** ; **tags / labels** = le **détail**. On combine les deux.
- Coûts partagés : **proportional**, **even split**, **fixed**, **proxy-based** ; ou **informed ignore** = financement central **explicite** (fréquent en début de pratique).
- KPIs : **Allocation Accuracy Index** = coûts attribués directement / coût total × 100 ; % non alloué ; validation de la répartition = coûts partagés répartis / coûts partagés totaux = **100 %**. **Shift left** : métadonnées imposées **à la création** (Run : création bloquée sans les champs requis).

## Définition et place dans le domaine
- Allocation *« defines how costs are apportioned to the people responsible for them, directly or as shared elements »*.
- Terminologie FinOps : *cost allocation* = *« the process of splitting up a cloud bill and associating the costs to each cost center »*.
- **Re-Allocation** (terminologie) : corriger une allocation erronée pour que le **bon propriétaire** soit responsable ; *« When costs are assigned to the correct owner, that owner is incentivized to take action »*. C'est souvent la **première étape** pour tirer de la valeur du cloud et du SaaS.
- Anciens noms : **Cost Allocation (Metadata & Hierarchy)** → Allocation ; **Managing Shared Cost** → fusionné dans Allocation (*shared cost strategy*).
- L'Allocation **prépare** le showback et le chargeback, mais l'imputation formelle aux budgets relève d'**Invoicing & Chargeback** (*Manage the FinOps Practice*). Voir [04 — Showback vs Chargeback](04-showback-chargeback.md).
- Base de coût : on alloue en vision **amortie** (FOCUS **EffectiveCost**), sinon un achat d'engagement payé d'avance fausse le mois de l'équipe qui l'a acheté. Voir [02 — FOCUS](02-focus.md).

## Three strategies
### 1. Allocation strategy
- Comment les coûts sont **rattachés à l'organisation** : showback aux équipes, chargeback à la finance, cost centers.
- Plusieurs **couches** peuvent coexister : *« finance may need to see costs divided by Cost Center or by type of spending »*, l'engineering par **application**, les opérations par **environnement**.
- Activité officielle : **Maintain an allocation strategy** = définir les **regroupements organisationnels** pour **tous** les coûts et la **terminologie** qui les décrit.

### 2. Tagging / metadata & hierarchy strategy
- Comment les ressources sont **séparées en comptes**, comment les comptes sont **groupés**, **conventions de nommage**, application des **tags ou labels**.
- Doit traiter : la **conformité**, les différences entre **environnements**, et les **coûts non taggables**.
- Leviers : **automatisation**, **infrastructure as code**, gestion des tags après le lancement.
- **Ownership** possible : un **COE** (Cloud Center of Excellence), une équipe **Data Platform** ou **DevOps**.
- Activité officielle : **Maintain a tagging & hierarchy strategy** = tags, labels, standards de nommage, structures de regroupement, et manière d'identifier les sous-ensembles de coûts partagés.
- Terminologie : AWS et Azure parlent de **Tags**, GCP de **Labels**.

### 3. Shared cost strategy
- Coûts partagés (terminologie) : *« charges which are utilized or attributed to multiple owners, applications, or products »*. Exemples de la page : *« support costs that benefit all users, centralized networking services, or shared environments »* ; s'y ajoutent les plateformes communes, licences, services sans support des tags.
- Activité officielle : **Maintain a shared cost strategy** = déterminer quels sous-ensembles doivent être partagés et définir un **mécanisme** pour chacun.

### 4. Validate allocation compliance (activité de contrôle)
- Créer des mécanismes qui garantissent une allocation adéquate.
- Tenir à jour une **taxonomie** des catégories d'usage (*allocation taxonomy*).
- Documenter la répartition des coûts partagés et son **effet sur les cibles** d'allocation.

### Entrées / sorties officielles
| Sens | Élément |
|---|---|
| Entrée | Frameworks d'adoption et d'architecture du secteur |
| Entrée | Standards de tags / labels consolidés, nommage cohérent |
| Entrée | Métadonnées business : noms de projets, **application IDs**, **cost center IDs** |
| Boucle | Les besoins d'Allocation sont renvoyés à **Data Ingestion** ; ceux de **Reporting & Analytics** façonnent les correspondances |
| Sortie | Rapports de la dépense **non allouée** par les métadonnées établies |
| Sortie | Rôles qui rattachent la propriété des coûts à **Invoicing & Chargeback** |
| Alignement | CI/CD, plateformes ; **Governance, Policy & Risk** (conformité des tags et de l'allocation) |

## Hierarchy plus tags
| Critère | Hiérarchie (comptes, subscriptions, projets, folders, OU) | Tags / labels |
|---|---|---|
| Rôle | **Structure** | **Granularité**, métadonnées |
| Granularité | Grosse : compte, BU, environnement | Fine : application, service, owner |
| Fiabilité | Élevée : chaque coût appartient à un compte | Dépend de la **conformité** |
| Ressources non taggables | Couvertes par le compte | Non couvertes → coût partagé ou non alloué |
| Quand | Socle **Crawl**, séparation forte (prod / dev, BU) | **Walk / Run**, vues métiers multiples |

- Cheat code : **« Hiérarchie = squelette, Tags = détails »**.
- Enrichissement possible depuis la **CMDB**, l'**observabilité** ou les données d'**utilisation** (ex. clé de répartition d'un cluster).
- En **Run**, l'automatisation **complète les tags du fournisseur après l'arrivée de la donnée de facturation** (tags synthétiques) et utilise plusieurs sources pour les coûts partagés.
- FOCUS fournit la hiérarchie (`BillingAccountId`, `SubAccountId`), les **Tags** (JSON) et, depuis 1.3, des colonnes **Allocated*** quand le **fournisseur** répartit lui-même un coût partagé (*Data Generator-Calculated Split Cost Allocation*, méthode identifiée par `AllocatedMethodId`).
- Exemple de source de métadonnées côté data platform : tags de compute et tables système de facturation Databricks, voir [Databricks DE Professional — coûts](../../../02-databricks-de-professional/topics/05-cost-performance/07-couts.md).

### Exemple de stratégie de tags minimale
| Clé | Exemple | Obligatoire | Usage |
|---|---|---|---|
| `team` | web | Oui | Showback par équipe |
| `cost-center` | CC-4410 | Oui | Chargeback, Finance |
| `application` | checkout | Oui | Vue Engineering, unit economics |
| `environment` | prod | Oui | Vue Opérations, shared cost par environnement |
| `owner` | adresse de l'équipe | Recommandé | Routage des anomalies |

## Shared cost methods
### Les méthodes
| Méthode | Principe | Quand | Limite |
|---|---|---|---|
| **Proportional** | Au prorata de la dépense directe (ou d'une métrique) de chaque équipe ; terminologie proche : *cost-weighted allocation* | Défaut « juste » : la grosse équipe paie plus | Exige une allocation directe fiable |
| **Even split** | Total ÷ nombre d'unités ; terminologie : *even-spread allocation* (*« divides the total cost by the total number of units being charged »*) | Équipes comparables, montants faibles | Injuste si les tailles diffèrent |
| **Fixed** | Pourcentages convenus (clé fixe, ex. trafic, tickets) | Clé stable et négociée, revue périodiquement | Vieillit si l'usage évolue |
| **Proxy-based** (variable) | Part variable via une métrique proxy (requêtes, Go, vCPU) | Plateformes partagées (Kubernetes, logs) | Plus complexe à mesurer |
| **Informed ignore** | Budget central, pas de répartition, décision **explicite** | Crawl, montants faibles | Pas d'accountability des équipes |

- La page Allocation cite *« fixed, proportional, or proxy-based »* méthodes ; la maturité Walk cite *« proportional, fixed, or even-split »* modèles. Retenir les **4** + informed ignore.
- **Informed ignore** : beaucoup de pratiques débutantes budgètent les éléments partagés **au central** au lieu de les imputer aux cost centers. *La plupart des organisations combinent* financement central et répartition.
- **Remises** : en Walk, les remises sont réparties **au prorata** ; en Run, la récupération des coûts partagés **intègre les remises commerciales et d'engagement**.

### Exemple chiffré : répartir 1 800 € de support entre 3 équipes
Coûts directs amortis : web **3 000**, data **6 500**, ml **3 000** (total 12 500).

| Équipe | Even split | Proportional | Fixed (data 50 / web 30 / ml 20) |
|---|---|---|---|
| web | 1 800 / 3 = **600** | 3 000 / 12 500 = 24 % → **432** | 30 % → **540** |
| data | **600** | 6 500 / 12 500 = 52 % → **936** | 50 % → **900** |
| ml | **600** | 24 % → **432** | 20 % → **360** |
| **Total** | 1 800 | 1 800 | 1 800 |

Contrôle : coûts partagés répartis / coûts partagés totaux = 1 800 / 1 800 = **100 %**.

### Exemple chiffré : méthode proxy sur un cluster Kubernetes de 10 000 €
Clé = vCPU-heures demandées par namespace : web 2 000, data 5 000, ml 3 000 (total 10 000).
- web = 10 000 × 2 000 / 10 000 = **2 000 €** ; data = **5 000 €** ; ml = **3 000 €**.
- La capacité **inutilisée** du cluster (*idle*) est elle-même un coût partagé : la répartir au même prorata ou la laisser au propriétaire de la plateforme (choix à documenter).

### Exemple officiel : validation de la répartition
Pool partagé de **200 000 $** réparti en 37 500 + 37 500 + 50 000 + 75 000 = **200 000 $** → 18,75 % + 18,75 % + 25 % + 37,5 % = **100 %**.

## Unallocatable costs
- Coût qui *cannot be categorized and allocated directly* : à **investiguer à bas niveau** (manuellement) ou à **estimer**, et à **suivre** par un KPI.
- Causes typiques : ressource **sans tag**, service **non taggable** (support, certaines taxes, transfert réseau), compte sans propriétaire connu.
- Traitement :
  1. le garder **visible** dans les rapports comme « non alloué » (sortie officielle de la capability) ;
  2. **enquête** : propriétaire du compte, logs de création ;
  3. correction court terme : tag rétroactif ou rattachement par la **hiérarchie** ;
  4. correction durable : **shift left** ;
  5. si vraiment non taggable : le traiter comme **coût partagé** avec une règle explicite.
- En Crawl, des efforts **mensuels** servent à trouver les propriétaires des comptes inconnus ou non taggés.

## Shift left metadata
- Définition (page Allocation) : imposer la propriété et les métadonnées **au moment de la création** d'une ressource, plutôt que les reconstruire ensuite par des campagnes de nettoyage de tags.

| Crawl | Walk | Run |
|---|---|---|
| Propriété enregistrée **à la main après le déploiement** | Champs de propriété **requis dans les templates** de provisioning, conformité vérifiée **périodiquement** (pas bloquante) | Provisioning **bloqué** si les champs requis manquent, avec un chemin d'escalade |

- Leviers : politiques de tags obligatoires, IaC avec variables requises, pipelines CI/CD qui refusent un déploiement sans `team` / `cost-center`.
- KPI associé : % de déploiements **sans métadonnées** d'allocation ; % avec une exception de politique de tags non résolue ; violations **évitées** et taux d'exception.

## Personas
| Persona | Responsabilités |
|---|---|
| **FinOps Practitioner** | Standards de **nommage** pour toutes les couches de hiérarchie ; standards de **conformité** ; coordonne le tagging avec COE / Data Platform, les niveaux de partage avec les propriétaires de services, la **granularité** avec le Leadership ; évalue la conformité |
| **Finance** | Détermine les unités organisationnelles et **budgétaires** qui reçoivent les coûts ; décide des **pourcentages de partage** |
| **Engineering** | Décide comment et quand appliquer les métadonnées ; les **applique et automatise** ; fournit des sources de métadonnées ; suit la stratégie ; remonte les changements au-delà des seuils |
| **Product** | Donne son **retour** sur les allocations de ses produits |
| **Leadership** | Revoit et **approuve** allocations et stratégies ; fixe la **granularité** et la **maturité** visées |
| **Allied** (Security, ITAM, Service Management) | Retour sur granularité et exigences de conformité de leur domaine |

## Maturité
| Crawl | Walk | Run |
|---|---|---|
| Stratégie simple : comptes / projets / subscriptions rattachés via des **listes de propriétaires** | Stratégie **documentée** à plusieurs mécanismes (pas encore universelle) | Allocation à **n'importe quelle granularité**, stratégies cohérentes (métadonnées, hiérarchie, nommage) |
| Nommage existant, conformité **inégale** ; propriété saisie **après** déploiement | Tagging et hiérarchie documentés et suivis ; conformité cohérente sur les **zones clés** | Champs manquants → **création bloquée** ; escalade en cas de dépassement de seuil |
| Effort mensuel pour trouver les propriétaires des comptes inconnus | Allocation possible au niveau **application / service** ; **majorité** des coûts directement allouables | Automatisation : tags au provisioning, **augmentation des tags** après facturation, plusieurs sources pour le partagé |
| Coûts partagés limités (support, taxes), **au central** | Partage **proportional / fixed / even split** ; remises au prorata | Allocation **quasi temps réel**, KPIs **automatisés** |
| Product et Engineering gèrent surtout leurs coûts **directs** ; KPIs manuels | Champs requis dans les templates, contrôle **périodique** ; legacy alloué à la main ou estimé ; KPIs compris mais **non automatisés** | Propriétaires de plateformes en **chargeback complet** ; récupération **avec remises** |
| — | Propriétaires de plateformes en **showback** ; part du partagé incluse dans les forecasts ; processus *fair share* documenté | Partagé **distingué** du dédié ; onboarding de nouvelles unités **automatisé** |

## KPIs (mesures de succès)
| KPI | Formule / contenu |
|---|---|
| **Allocation Accuracy Index (AAI)** | (Coûts directement attribués / coût total d'infrastructure) × 100 ; développé par le groupe *FinOps for Data Center* |
| % du coût lié à des ressources cloud **non allouées** | Coût effectif des ressources non allouées / coût cloud total, même période |
| **Usage or Spend Apportionment Validation** | Coûts partagés répartis / coûts partagés totaux (cible 100 %) |
| Mapping business metadata | % du coût alloué directement à des unités organisationnelles |
| Uncategorized Cost Percentage | % du coût non catégorisable ni allouable directement |
| Metadata Compliance | % du coût avec des métadonnées d'allocation correctes |
| Stakeholder Notifications | Nombre de notifications pour métadonnées manquantes |
| Investigation Response Time | Délai moyen d'enquête et de résolution du non alloué |
| Cost Trend Variance | Écart en % entre coût réel et tendance prévue |
| Amélioration continue | Gain **trimestriel** de précision d'allocation |
| Resource Deployment Compliance | % de déploiements sans métadonnées ; % avec exception de politique non résolue |
| Training and Awareness | Hausse de la connaissance et du respect des pratiques |

### Exemple : AAI et % non alloué (mois amorti de 15 300 €)
- Directement alloué (web, data, ml) = 12 500 € → **AAI = 12 500 / 15 300 × 100 = 81,7 %**.
- Après répartition du support (1 800 €) : 14 300 / 15 300 = **93,5 %** ; non alloué (stockage et egress sans tag, 1 000 €) = **6,5 %**.
- Le même calcul en **billed** (26 300 €, dont 12 000 € d'achat upfront au central) donne 11 500 / 26 300 = **43,7 %** : l'achat d'engagement écrase l'indicateur, d'où l'intérêt de le suivre en **amorti**.

## Tableaux de comparaison / de décision
| Situation | Réponse framework |
|---|---|
| Début de pratique, support entreprise faible | **Informed ignore** (central, explicite) |
| Équipes de tailles très différentes | **Proportional**, pas even split |
| Plateforme partagée mesurable (requêtes, vCPU) | **Proxy-based** |
| Clé négociée et stable | **Fixed**, revue périodiquement |
| Beaucoup de ressources sans tag chaque mois | **Shift left** (champs obligatoires, puis blocage) |
| Service non taggable | Hiérarchie ou **coût partagé** avec règle explicite |
| Finance veut des cost centers, Engineering des applications | **Plusieurs couches** d'allocation |
| Mauvais propriétaire identifié | **Re-Allocation** |

## Pièges d'examen
- « Allocation = 3 stratégies, point final » → il y a aussi **Validate allocation compliance**.
- « Les coûts partagés doivent toujours être répartis » → **non** : *informed ignore* est légitime s'il est **explicite**.
- « Even split = proportional » → **non** : parts égales vs prorata.
- « Les tags suffisent, la hiérarchie est inutile » → **non** : la hiérarchie couvre les ressources **non taggables** et sert de socle.
- « Nettoyer les tags chaque mois = Run » → **non** : c'est l'inverse du shift left ; Run = **blocage à la création**.
- « Allouer en coût facturé » → **à éviter** : allouer en **amorti** (EffectiveCost).
- « Le chargeback est une activité d'Allocation » → il relève d'**Invoicing & Chargeback** ; l'Allocation le **prépare**.
- « Répartir le non alloué uniformément règle le problème » → **non** : cela le **masque** ; enquête + shift left.
- « Finance applique les tags » → **non** : Engineering applique et automatise ; Finance fixe les **unités budgétaires** et les **règles de partage**.

## Questions flash
1. Quelles sont les 3 stratégies de l'Allocation ?
<details><summary>Réponse</summary>

**Allocation strategy, tagging / metadata (& hierarchy) strategy, shared cost strategy.**
</details>

2. Quelle 4e activité contrôle l'allocation ?
<details><summary>Réponse</summary>

**Validate allocation compliance** (mécanismes, taxonomie, documentation du partage).
</details>

3. Qu'est-ce que l'informed ignore ?
<details><summary>Réponse</summary>

La décision **explicite** de budgéter un coût partagé **au central** sans le répartir.
</details>

4. Formule de l'Allocation Accuracy Index ?
<details><summary>Réponse</summary>

Coûts directement attribués / coût total × 100.
</details>

5. Support de 900 € à répartir entre 3 équipes de coût direct 1 000, 2 000 et 6 000 € : part proportionnelle de la 3e ?
<details><summary>Réponse</summary>

6 000 / 9 000 = 2/3 → **600 €**.
</details>

6. Quelle est la marque du shift left en Run ?
<details><summary>Réponse</summary>

Le provisioning est **bloqué** si les champs de métadonnées requis manquent.
</details>

7. Qui décide des pourcentages de partage des coûts partagés ?
<details><summary>Réponse</summary>

**Finance**.
</details>

8. Qui approuve les stratégies et fixe la granularité visée ?
<details><summary>Réponse</summary>

**Leadership**.
</details>

9. Que signifie Re-Allocation ?
<details><summary>Réponse</summary>

Corriger une allocation erronée pour que le **bon propriétaire** soit responsable et incité à agir.
</details>

10. Valeur cible de la validation de répartition des coûts partagés ?
<details><summary>Réponse</summary>

**100 %** (coûts partagés répartis = coûts partagés totaux).
</details>

## Sources
- https://www.finops.org/framework/capabilities/allocation/ — définition, 3 stratégies + validation, informed ignore, shift left, entrées / sorties, personas, maturité, KPIs (AAI, apportionment validation, exemple 200 000 $)
- https://www.finops.org/framework/previous-capabilities/manage-shared-cloud-cost/ — ancienne capability Managing Shared Cost
- https://www.finops.org/assets/terminology/ — cost allocation, re-allocation, shared cost, tag / label, even-spread et cost-weighted allocation
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/allocated-method-id/ — split cost allocation calculée par le fournisseur (depuis 1.3)
- https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/tags/ — colonne Tags
