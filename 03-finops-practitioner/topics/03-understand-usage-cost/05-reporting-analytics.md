# Reporting & Analytics — FinOps Certified Practitioner
> Fiche détaillée du sujet « Reporting and Analytics » de la mind map de [03 — Understand Usage & Cost](../03-understand-usage-cost.md). Domaine officiel : **Understand Usage & Cost** (capability *Reporting & Analytics*).

## L'essentiel en 5 lignes
- **Définition** : *« the ability to gain insights into data by creating reporting mechanisms »* pour les personas : rapports papier ou électroniques, **dashboards**, **flux de données personnalisés**, **API**. *« One of the most important and critical »* capabilities, car presque toutes les autres en dépendent.
- **3 blocs** : **Access data and contextual information** (périmètre, exigences, **vocabulaire et taxonomie communs**, sources) · **Reporting use-cases** (**ad hoc, investigation, showback, récurrent et formel**) · **Support reporting needs across personas** (formation, **sensibilité des données**, documentation, diffusion).
- **Shift left** : le rapport du réel montre aussi **l'estimation** à laquelle il est comparé. Crawl = **réel et tendance** ; Walk = **projeté vs réel** ; Run = écart remonté **automatiquement** dès qu'un seuil est franchi.
- **Self-service** : Crawl = forte dépendance à l'équipe centrale ; Walk = début de self-service ; Run = self-service utile pour la plupart des équipes, analyses *in the path* d'Engineering.
- KPIs : **Overall tagging compliance > 90 %** ; rapports qui indiquent **périmètre, devise, base de coût, dernier rafraîchissement** et signalent les périodes **périmées ou incomplètes**.

## Définition et place dans le domaine
- Les rapports sont construits à partir de la donnée technologique, opérationnelle et autre collectée par **Data Ingestion** ; la stratégie de métadonnées vient en grande partie de l'**Allocation**.
- Contenu principal : coût et usage ; peut inclure **durabilité**, **observabilité** et données liées.
- Alimente : **Invoicing & Chargeback**, **Forecasting**, **Budgeting**, **Sustainability** et les capabilities du domaine **Optimize Usage & Cost**.
- Les outils des fournisseurs de données couvrent une partie de la capability ; des outils tiers ajoutent des fonctions.
- L'organisation doit maintenir des **lignes directrices de reporting** : **sensibilité** des données, terminologie commune **précisément définie**, accès des personas à la donnée adaptée.
- Ancien nom : **Data Analysis and Showback** → Reporting & Analytics. Le showback lui-même : voir [04 — Showback vs Chargeback](04-showback-chargeback.md).

## Common taxonomy
### Bloc 1 : Access data and contextual information
- Définir le **périmètre** du reporting et le transmettre à **Data Ingestion**.
- Définir les **exigences** et les transmettre à **FinOps Tools & Services** (capability *Automation, Tools & Services*).
- Établir une **terminologie et une taxonomie communes** pour le reporting.
- Identifier les sources internes et externes et la manière d'y accéder.

### Pourquoi une taxonomie commune
- Sans vocabulaire partagé, « coût » veut dire *facturé* pour la Finance et *amorti* pour l'Engineering : deux rapports « justes » donnent deux chiffres différents.
- La taxonomie fixe : noms des regroupements (BU, produit, application, environnement), **base de coût** par défaut, définition du « non alloué », périodes.
- FOCUS fournit une base de vocabulaire pour les colonnes de coût (**BilledCost, EffectiveCost, ListCost, ContractedCost**) et les catégories (**ChargeCategory**, **ServiceCategory**). Voir [02 — FOCUS](02-focus.md).

### Bloc 2 : Reporting use-cases
| Cas d'usage | Pour quoi | Exemple |
|---|---|---|
| **Ad hoc** | Question ponctuelle | « Combien coûte le POC IA du trimestre ? » |
| **Investigative** | Comprendre une cause | Analyse d'une anomalie, d'un écart de forecast |
| **Showback** | Montrer la consommation à chaque propriétaire | Coût amorti mensuel par équipe |
| **Routine, formal, structured** | Automatisation ou communication régulière | Rapport mensuel au comité, export vers la Finance |

### Bloc 3 : Support reporting needs across personas
- **Former** toutes les personas de façon adaptée.
- Définir les règles de **sensibilité** et d'**inclusion** des données par persona (ex. prix négociés visibles par Procurement et Finance, pas forcément par tous).
- Gérer la **documentation**, le support et le développement des rapports.
- **Diffuser** rapports et données analytiques aux bonnes organisations et personas.

### Entrées / sorties officielles
| Entrées | Sorties |
|---|---|
| Données détaillées de facturation, usage, observabilité, **licences**, **carbone** | **Prévisions avec seuils d'écart** |
| API spécifiques aux services (utilisation, rate optimization) | Rapports de couverture **alloué / non alloué** |
| Outils de BI et de visualisation | Rapports de seuils de **rate optimization** (couverture et *vacancy* des engagements) |
| Métadonnées d'allocation alignées sur la hiérarchie cost centers / départements | Rapports d'**utilisation** avec benchmarks (CPU, mémoire, stockage) |
| **Modèle d'allocation des services partagés** | Analyses **par persona** (Finance, Engineering, Product, Sustainability, Leadership) |
| Standards et stratégie de tags | **Exports** pour les allied personas |
| Données des allied personas | **Dépôt FinOps central = source de vérité** |

## Projected vs actual
### Le shift left appliqué au reporting
- Définition (page) : le rapport qui montre la dépense **réelle** montre aussi **l'estimation** contre laquelle elle a été vérifiée.
- Crawl : réel et tendance. Walk : *« Reports add a projected-versus-actual view for decisions that carried a documented estimate. »* Run : *« Projected-versus-actual variance is surfaced automatically the moment a threshold is breached »*, avec retour vers **Planning & Estimating** et **KPIs & Benchmarking**.
- Le Practitioner **compare l'évitement projeté et les résultats observés** (*projected avoidance vs observed outcomes*).
- Lien avec [Planning & Estimating](../04-quantify-business-value/01-planning-estimating.md) (l'estimation documentée) et [Forecasting](../04-quantify-business-value/02-forecasting.md) (la prévision).

### Exemple chiffré pas à pas
Une équipe a estimé son nouveau service à **8 000 €/mois** (estimation documentée). Seuil d'écart convenu : **±15 %**.
| Mois | Réel (amorti) | Écart | Écart % | Seuil franchi ? |
|---|---|---|---|---|
| Janvier | 8 400 | +400 | +5,0 % | Non |
| Février | 8 900 | +900 | +11,3 % | Non |
| Mars | 9 600 | +1 600 | **+20,0 %** | **Oui** |

- Calcul : écart % = (réel − estimé) / estimé ; mars : 1 600 / 8 000 = **20 %** > 15 %.
- Crawl : on voit 9 600 € et une tendance haussière, sans référence.
- Walk : le rapport montre 9 600 vs 8 000 ; quelqu'un doit le remarquer lors de la revue.
- Run : l'écart est **remonté automatiquement** en mars dès le franchissement, et nourrit la prochaine estimation.

### Base de coût d'un rapport
| Rapport | Base recommandée |
|---|---|
| Rapprochement de facture | **Billed** (BilledCost) |
| Showback, unit economics, projeté vs réel | **Amortized** (EffectiveCost) |
| Forecast | Amortized, *discount-adjusted* |
- Le KPI officiel impose que chaque rapport **affiche sa base de coût** ; les écarts dus à des **bases de coût différentes** doivent être détectés avant d'atteindre les décideurs.

## Self service
### Personas et responsabilités
| Persona | Responsabilités |
|---|---|
| **FinOps Practitioner** | Décide avec chaque groupe des métriques, mesures et métadonnées « **officielles** » ; soutient le **self-service** ; construit l'**enrichissement** et la logique métier ; expertise facturation et usage ; compare évitement projeté et observé |
| **Engineering** | Intègre le **coût comme critère** de choix ; dit à FinOps ce qui l'aide ; utilise les rapports ; aide à injecter la donnée dans les **dashboards et files de travail** existants ; fixe des objectifs de coût atteignables ; planifie ses cycles en intégrant les optimisations |
| **Finance** | Guide les cas d'usage (présentation, tri, synthèse, livraison) ; utilise les rapports ; **convient avec FinOps de la représentation du coût** pour les autres personas ; nourrit les standards et estimations futures |
| **Procurement** | Guide les cas d'usage ; utilise les rapports ; convient de la représentation au regard de la **sensibilité** et du partage |
| **Product** | Guide les cas d'usage ; utilise les rapports |
| **Leadership** | Guide ; utilise ; désigne les rapports sur lesquels l'organisation s'appuie ; fixe les **priorités coût et carbone** dans la valeur business ; fixe des objectifs pour arbitrer |
| **Allied** | Guident et utilisent ; **Sustainability** aligne le reporting sur les cibles carbone de l'entreprise |

### Maturité
| Crawl | Walk | Run |
|---|---|---|
| Dépense **réelle et tendance** seulement | Vue **projeté vs réel** pour les décisions estimées | Écart projeté vs réel remonté **automatiquement** au franchissement du seuil |
| Rapports **standards** (*canned*), filtres basiques | Vues et agrégations **sur mesure** | Données combinées dans **une seule source** (ex. **FOCUS**) |
| Regroupements haut niveau, granularité limitée | Reporting **granulaire** : KPIs et **showback** | Logique métier et enrichissement **complexes** |
| Changements de données uniquement via les offres **natives** | **Enrichissement** : tags synthétiques, valeurs corrigées, données business (durabilité) | Forecasts avancés par **ML** avec indicateurs au-delà du coût (durabilité) |
| Résultats communiqués **à la main** | **Forecasting** et **détection d'anomalies** sur la donnée | Résultats injectés dans les dashboards et files d'Engineering (**data in the path**) |
| **Forte dépendance** à l'équipe centrale | Dashboards fournis au central ; **début de self-service** | **Self-service** jugé utile par la plupart, voire toutes les équipes |

### Un rapport par persona (exemples de synthèse)
| Persona | Question typique | Rapport utile | Base de coût |
|---|---|---|---|
| **Leadership** | La dépense crée-t-elle de la valeur ? | Tendance, unit economics, écarts au budget, carbone | Amortie |
| **Finance** | Le réel colle-t-il au budget et à la facture ? | Budget vs réel vs forecast, rapprochement facture | Billed (facture), amortie (budget) |
| **Engineering** | Qu'est-ce qui coûte dans mon service ? | Coût par ressource / SKU, utilisation, anomalies | Amortie |
| **Product** | Combien coûte une unité de mon produit ? | Coût unitaire (par client, par transaction) | Amortie |
| **Procurement** | Quand renégocier, quoi renouveler ? | Couverture et utilisation des engagements, dates de renouvellement, SaaS | Contracted vs Effective |
| **Sustainability** (allied) | Où sont les émissions ? | Carbone par service et région | — |

### Exemple d'en-tête de rapport conforme aux KPIs
| Champ | Valeur |
|---|---|
| Périmètre (*data boundary*) | Cloud A + Cloud B + SaaS X ; comptes de production |
| Devise | EUR (taux de conversion du jour de facturation) |
| Base de coût | Amortie (EffectiveCost) |
| Dernier rafraîchissement réussi | 21/12 06:40 |
| Nature des valeurs | Réel jusqu'au 20/12 ; **estimé** pour le 21/12 ; **prévision** au-delà |
| Périodes incomplètes | Décembre **incomplet** ; SaaS X en retard de 2 jours |

### Data in the path
- Run : les résultats d'analyse arrivent **là où Engineering travaille** (dashboards d'observabilité, backlog, tickets), au lieu d'un portail FinOps séparé.
- Cohérent avec l'activité de domaine *« deliver contextually relevant reporting to personas where they work »*.

## Tag compliance over 90
### Les mesures de succès officielles
1. **Overall tagging compliance > 90 %**.
2. Données de coût contextualisées disponibles pour **toutes les core personas**.
3. Produits et services conçus pour **publier leurs unit economics**.
4. L'équipe FinOps peut définir le niveau voulu de **couverture vs utilisation** des engagements.
5. Self-service et analyses ad hoc (anomalies, utilisation, *outliers*, budgets, écarts de forecast) pour toutes les core personas.
6. **Temps d'investigation** réduit.
7. Hausse de la sensibilisation, de la responsabilité et de l'impact durabilité.
8. Rapport des **dates clés** : renouvellements et expirations d'engagements, achats **marketplace**, usage **BYOL**, services **SaaS**.
9. Les rapports indiquent **périmètre (data boundary), devise, base de coût, dernier rafraîchissement réussi**, et distinguent **réel, estimé, prévision**.
10. Écarts dus à une donnée tardive ou incomplète, ou à des bases de coût différentes, **détectés avant** d'atteindre les décideurs.
11. Les rapports signalent les périodes **périmées ou incomplètes**.

### Exemple : calcul de la conformité des tags
Le Framework fixe le seuil (> 90 %) sans imposer la méthode ; deux calculs courants :
| Mesure | Calcul | Résultat |
|---|---|---|
| Par **coût** | Coût des ressources avec tags requis / coût taggable total = 46 000 / 50 000 | **92 %** ✓ |
| Par **nombre** de ressources | 1 700 ressources conformes / 2 000 | **85 %** ✗ |

- Ici, les grosses ressources sont bien taggées mais de nombreuses petites ne le sont pas. Préciser la méthode dans la taxonomie de reporting.
- La mesure par coût est plus proche de l'enjeu d'allocation ; la mesure par nombre révèle mieux les manques de discipline (synthèse personnelle).
- Côté Allocation, le KPI voisin est **Metadata Compliance** (% du coût avec des métadonnées correctes). Voir [03 — Allocation](03-allocation.md).

## Tableaux de comparaison / de décision
| Situation | Réponse framework |
|---|---|
| Finance et Engineering présentent deux chiffres différents | **Taxonomie commune** + base de coût affichée |
| Les équipes demandent tout à l'équipe FinOps | Crawl → viser le **self-service** |
| On veut savoir si l'estimation d'un projet était juste | Vue **projeté vs réel** (Walk) |
| Écart signalé seulement au comité mensuel | Walk ; Run = alerte **automatique** au seuil |
| Engineering n'ouvre jamais le portail FinOps | **Data in the path** (Run) |
| Rapport affiché sans date de rafraîchissement | Non conforme aux KPIs |
| Plusieurs fournisseurs à combiner | Source unique, ex. **FOCUS** (Run) |
| Prix négociés confidentiels | Règles de **sensibilité** par persona |
| Dates de renouvellement d'engagements et de SaaS oubliées | Rapport des **dates clés** (KPI officiel) |
| Chiffres faux à cause d'une donnée arrivée en retard | Signaler les périodes **incomplètes** ; détecter l'écart avant les décideurs |

| Ne pas confondre | Avec |
|---|---|
| Reporting & Analytics (produire des insights) | Data Ingestion (collecter, normaliser) |
| Showback (cas d'usage de reporting) | Chargeback (Invoicing & Chargeback) |
| Projeté vs réel (Walk) | Écart remonté automatiquement (Run) |

## Pièges d'examen
- « Reporting & Analytics est une capability secondaire » → **faux** : *one of the most important and critical*.
- « Crawl = vue projeté vs réel » → **non** : Crawl = **réel et tendance** ; projeté vs réel = **Walk**.
- « La cible de conformité des tags est 100 % » → le KPI cité est **> 90 %**.
- « Les rapports n'ont pas besoin d'indiquer leur base de coût » → **faux** : périmètre, devise, **base de coût**, dernier rafraîchissement.
- « Le self-service généralisé est Walk » → **non** : Walk = **début** ; Run = la plupart des équipes.
- « Le MTTD est un KPI de Reporting & Analytics » → **non** : **Anomaly Management**.
- « C'est Engineering qui choisit comment le coût est représenté » → **non** : c'est **Finance**, avec FinOps.
- « Data Analysis and Showback » (ancien nom) = **Reporting & Analytics**.
- « Un rapport peut mélanger valeurs réelles et prévisions sans le dire » → **non** : distinguer **réel, estimé, prévision**.
- « Les prix négociés doivent être visibles par toutes les personas » → **non** : règles de **sensibilité** et d'inclusion par persona ; Procurement convient de leur représentation.

## Questions flash
1. Pourquoi Reporting & Analytics est-elle dite critique ?
<details><summary>Réponse</summary>

Parce que **presque toutes les autres capabilities** en dépendent.
</details>

2. Les 4 cas d'usage de reporting ?
<details><summary>Réponse</summary>

**Ad hoc, investigative, showback, routine / formal / structured.**
</details>

3. Quelle vue marque le niveau Walk ?
<details><summary>Réponse</summary>

La vue **projeté vs réel** pour les décisions avec une estimation documentée.
</details>

4. Estimation 8 000 €, réel 9 600 €, seuil 15 % : alerte ?
<details><summary>Réponse</summary>

Oui : écart = **20 %** > 15 %.
</details>

5. KPI chiffré de conformité des tags ?
<details><summary>Réponse</summary>

**Overall tagging compliance > 90 %**.
</details>

6. Quelles informations chaque rapport doit-il afficher ?
<details><summary>Réponse</summary>

**Périmètre, devise, base de coût, dernier rafraîchissement réussi** ; distinguer réel / estimé / prévision ; signaler les périodes périmées ou incomplètes.
</details>

7. Que signifie « data in the path » ?
<details><summary>Réponse</summary>

Les résultats d'analyse arrivent dans les **dashboards et files de travail d'Engineering** (Run).
</details>

8. Quelle persona convient avec FinOps de la représentation du coût ?
<details><summary>Réponse</summary>

**Finance**.
</details>

9. Citez 3 sorties officielles.
<details><summary>Réponse</summary>

Prévisions avec seuils d'écart ; rapports alloué / non alloué ; rapports de rate optimization ; rapports d'utilisation avec benchmarks ; analyses par persona ; exports pour allied personas ; dépôt central source de vérité.
</details>

10. Quelles dates clés l'équipe FinOps doit-elle savoir rapporter ?
<details><summary>Réponse</summary>

Renouvellements et expirations d'**engagements**, achats **marketplace**, usage **BYOL**, services **SaaS**.
</details>

## Sources
- https://www.finops.org/framework/capabilities/reporting-analytics/ — définition, 3 blocs, shift left, entrées / sorties, personas, maturité, 11 mesures de succès
- https://www.finops.org/framework/domains/understand-usage-cost/ — reporting cohérent, livré aux personas là où elles travaillent
- https://www.finops.org/framework/previous-capabilities/analysis-showback/ — ancienne capability Data Analysis and Showback
- https://www.finops.org/framework/capabilities/forecasting/ — données amorties pour la prévision
