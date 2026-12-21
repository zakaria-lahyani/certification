# Data Ingestion — FinOps Certified Practitioner
> Fiche détaillée du sujet « Data Ingestion » de la mind map de [03 — Understand Usage & Cost](../03-understand-usage-cost.md). Domaine officiel : **Understand Usage & Cost** (capability *Data Ingestion*).

## L'essentiel en 5 lignes
- **Définition officielle** : *Collect, transfer, store, and normalize data from various sources* ; but : un dépôt **interrogeable et contextualisé** (*queryable, contextualized repository*) avec la granularité, l'accessibilité et la complétude dont ont besoin les autres capabilities et personas.
- **Obligatoire** : les données de coût et d'usage des fournisseurs (*cost and usage data from providers or other metered service providers*). Tout le reste (carbone, utilisation, observabilité, CMDB, ITAM, Kubernetes, données business…) est **optionnel**.
- **Normaliser entre sources** en donnant la **priorité à FOCUS** ; les **tags et métadonnées d'allocation** servent de **clés** pour corréler les jeux de données.
- **Dimensionner l'effort** : le but n'est **pas** d'amasser le jeu le plus gros et le plus granulaire en temps réel, mais la donnée qui a de la valeur **à la maturité actuelle** ; une organisation mono-fournisseur peut n'avoir **rien** à ingérer.
- **KPIs phares** : données fournisseurs reçues **au moins une fois par jour**, FOCUS validator réussi, incident **analysé sous 1 jour ouvré et résolu sous 3**, **Cost Visibility Delay**, **Data Update Frequency**, **ETL Processing Time** (plus court que l'intervalle de mise à jour).

## Où se place Data Ingestion
- C'est la **première** des 4 capabilities du domaine *Understand Usage & Cost* : **Data Ingestion → Allocation → Reporting & Analytics → Anomaly Management** (cheat code I-A-R-A).
- Le domaine a pour résultat *« better understanding of an organization's use of technology within any FinOps Scopes »* ; il doit répondre à 5 questions : quelles technologies sont utilisées, combien elles coûtent, leur impact carbone (ou autre), qui en est responsable, et comment les personas accèdent à la donnée.
- Activité de domaine reprise ici : *catalog and ingest all relevant cost and usage data* et *normalize data across sources, using FOCUS datasets as a priority*.
- La granularité doit être **adaptée à la maturité actuelle** de l'organisation (page du domaine).
- Ancien nom : **Data Ingestion & Normalization** (lien « former page » sur finops.org). Une question ancienne peut encore utiliser ce nom.

## Collect store normalize
### Les 4 verbes de la définition
| Verbe | Ce qu'il recouvre | Exemple |
|---|---|---|
| **Collect** | Identifier et récupérer les sources internes et externes | Export de facturation cloud, export SaaS, CMDB |
| **Transfer** | Acheminer la donnée vers le dépôt, à la fréquence voulue | Export quotidien vers un bucket, API éditeur |
| **Store** | Concevoir ou choisir le dépôt, le garder performant et résilient | Data lake, entrepôt, outil FinOps tiers |
| **Normalize** | Faire correspondre les champs des sources dans **un modèle de données commun** | Mapping vers les colonnes FOCUS |

La page parle aussi de *correlating* : rapprocher les jeux de données (coût ↔ utilisation ↔ business) grâce à des clés communes.

### Les 3 blocs d'activités officiels
1. **Manage data sources**
   - identifier les sources **externes et internes** ;
   - fixer la **granularité** et les éléments de données nécessaires ;
   - entretenir la relation avec les **fournisseurs de données** et les éditeurs d'outils.
2. **Ensure data quality**
   - mettre en place des mécanismes pour évaluer et maintenir une donnée **cohérente et normalisée** ;
   - **alerter** les équipes quand l'ingestion sort des bornes fixées ;
   - prévenir les propriétaires et utilisateurs concernés en cas de problème.
3. **Maintain data timeliness and availability**
   - concevoir ou identifier le **dépôt** ;
   - définir les **standards de normalisation** et les **clés** ;
   - transmettre les exigences de données aux fournisseurs ;
   - garder le dépôt performant et résilient ;
   - publier les **métriques d'ingestion** (vers Unit Economics notamment) ;
   - guider les personas sur l'accès à la donnée.

### Normalisation et corrélation
- **Normaliser** = mettre en correspondance les champs de sources différentes (ex. « coût après remise » s'appelle différemment chez chaque fournisseur) dans un modèle unique. La page dit que **FOCUS** *« shines »* pour cette tâche. Détail des colonnes : [02 — FOCUS](02-focus.md).
- **Corréler** = relier des jeux de données distincts. Les **tags/labels** cloud et les **métadonnées d'allocation** *« can provide important keys for correlating, contextualizing, and summarizing »* ; les tags du fournisseur sont collectés puis mappés vers les métadonnées internes d'allocation.
- En **Walk**, la donnée est **mappée vers le business** (cost centers, applications) et ce mapping évolue avec les besoins.

### Qui définit le besoin ?
- *« Allocation, Reporting & Analytics, or Unit Economics will provide requirements »* : ce sont les capabilities **consommatrices** qui fixent les sources, la granularité et la normalisation.
- **Unit Economics** fournit les exigences de KPI (le dénominateur business vient de la persona **Product**).
- **Governance, Policy & Risk** (policy & governance) fixe les exigences de **fréquence, devise, granularité, audit et protection des données**.
- Boucles de retour : Allocation renvoie ses besoins à Data Ingestion ; Anomaly Management (bloc *Enable*) aussi. Voir [03 — Allocation](03-allocation.md) et [06 — Anomaly Management](06-anomaly-management.md).

## Provider data required
### Obligatoire vs optionnel
| Statut | Données | Remarque |
|---|---|---|
| **Obligatoire** | Coût et usage des **fournisseurs** (cloud et autres services facturés à l'usage, *metered*) | Socle de toute pratique |
| Optionnel | **Modified billing data** (prix ajustés ou majorés, ex. refacturation interne) | Utile quand un revendeur ou une équipe centrale marge |
| Optionnel | **Carbone** | Alimente Sustainability |
| Optionnel | **Utilisation / performance** des ressources | Rightsizing, unit economics |
| Optionnel | **Observabilité** | Corrélation coût ↔ incidents |
| Optionnel | **On-premises, hybride, private** | Scopes Data Center, Private Cloud |
| Optionnel | **CMDB** ou autre métadonnée ITSM | Propriétaires, applications |
| Optionnel | **ITAM** : licences, charges d'éditeurs | Scope Licenses |
| Optionnel | **Outils spécialisés** (ex. *Kubernetes usage*) | Répartition des coûts de cluster |
| Optionnel | **Données business** (revenu, nombre de clients, transactions) | Dénominateur des unit economics |
| Optionnel | Toute autre donnée ou métadonnée de contexte | — |

### Entrées citées par la page
- Coût et usage des fournisseurs cloud, **jeux FOCUS**, données d'utilisation et d'observabilité, données transactionnelles, données de performance business, exigences de KPI, exigences de politique et de gouvernance.
- **Convertisseurs FOCUS** listés en entrée : exports *FOCUS Converter* pour **Google Cloud, Azure, AWS et Oracle** (dépôt GitHub `finopsfoundation/focus_converters`).
- La section s'intitule *Inputs & Outputs* mais ne liste que des entrées.

### Dimensionner l'effort (piège classique)
- Phrase clé : l'objectif est *« not to amass the largest and most granular dataset available in real-time »* mais de collecter *« the data that provides value to the organization at its current maturity »*.
- Une organisation qui s'appuie **entièrement** sur la donnée ou l'outil d'un seul fournisseur *« may not need to ingest or process any data »*.
- Conséquence d'examen : face à « ingérer tout, au grain le plus fin, en temps réel dès le départ », la bonne réponse est **non** ; on part du besoin des capabilities consommatrices et de la maturité.

### Arbre de décision : faut-il construire une ingestion ?
1. Un seul fournisseur, outils natifs suffisants pour allouer et rapporter ? → **Pas d'ingestion** propre (Crawl assumé).
2. Plusieurs fournisseurs ou besoin de vue unifiée (cloud + SaaS + data platform) ? → ingestion + **normalisation FOCUS**.
3. Besoin d'unit economics ? → ajouter les **données business** (Product).
4. Besoin de rightsizing ou de carbone ? → ajouter **utilisation** et **carbone**.
5. Coûts partagés de clusters ? → ajouter les données **Kubernetes** ou d'outil spécialisé.

## At least daily
### KPIs de fraîcheur et de qualité (mesures de succès officielles)
| Mesure | Cible ou contenu |
|---|---|
| Livraison des données fournisseurs | **Quotidienne ou plus**, à l'heure attendue : AWS **CUR / CUR 2.0** (ou sortie ABC), **Azure Billing Export**, **Google Cloud Billing Export**, au moins **une fois par jour** |
| Disponibilité des sources | Toutes les sources requises identifiées, au format cohérent, disponibles selon les accords |
| Contrôles qualité | Réussis |
| **FOCUS validator** | Contrôles réussis |
| Incident qualité ou disponibilité | **Analysé sous 1 jour ouvré**, **résolu sous 3 jours ouvrés** |
| Changement dans une source de données | **Identifié sous 1 jour ouvré**, stockage ou traitement ajusté **sous 3 jours ouvrés** |
| Nouvelles sources, granularité, corrélations | Identifiées et activées selon le besoin |
| Fraîcheur (*currency*) | Temps depuis la dernière mise à jour de chaque source, comparé à l'attendu |
| Temps d'ingestion | Réception → stockage brut, comparé à l'attendu |
| Temps ETL / normalisation / corrélation | Stockage brut → stockage normalisé, comparé à l'attendu |
| **% du coût normalisé** | *Percentage of total cost available for reporting in normalized fashion* |
| **% d'éléments de métadonnées concordants** | *Percentage of matching metadata elements* (pas de cible chiffrée) |

> Lien avec le principe *« FinOps data should be accessible, timely, and accurate »* : la fréquence quotidienne et les délais 1 / 3 jours en sont la traduction opérationnelle.

### Exemple : % du coût disponible en normalisé
| Source | Coût mensuel | Format |
|---|---|---|
| Cloud A (export FOCUS natif) | 60 000 € | FOCUS |
| Cloud B (export FOCUS natif) | 30 000 € | FOCUS |
| SaaS de monitoring (CSV propriétaire, non mappé) | 10 000 € | Non normalisé |
| **Total** | **100 000 €** | |

% normalisé = (60 000 + 30 000) / 100 000 = **90 %**. Action : mapper l'export SaaS vers FOCUS (ou demander à l'éditeur un export FOCUS, en l'inscrivant au contrat : rôle de **Procurement**).

## Cost Visibility Delay
### Les 3 KPIs à formule
| KPI | Formule officielle | Ce qu'il mesure |
|---|---|---|
| **Cost Visibility Delay** | *Time of Displaying Cost – Time of Cost Generation* | Délai entre la génération du coût et son affichage aux parties prenantes |
| **Data Update Frequency** | *Time of Latest Cost Update – Time of Previous Cost Update* | Intervalle entre deux mises à jour |
| **ETL Processing Time** | *End Time – Start Time* | Durée d'un cycle ETL ; doit rester **plus court** que l'intervalle de mise à jour |

- Repères de maturité (fiche de topic) : en Crawl, la visibilité arrive souvent avec la facture (**≈ un mois**) ; en Run, au **rythme du fournisseur**.

### Exemple chiffré pas à pas
Contexte : un export fournisseur arrive chaque jour à 06:00 ; un ETL normalise puis publie le tableau de bord.
1. Une VM consomme le **3 décembre à 10:00**.
2. L'export qui contient cette heure arrive le **4 décembre à 06:00**.
3. L'ETL démarre à 06:15 et finit à **08:15** → ETL Processing Time = 08:15 − 06:15 = **2 h**.
4. Le tableau de bord affiche le coût à **08:15** → Cost Visibility Delay = 4 déc. 08:15 − 3 déc. 10:00 = **22 h 15**.
5. Mise à jour précédente le 3 déc. 06:00, dernière le 4 déc. 06:00 → Data Update Frequency = **24 h**.
6. Contrôle : 2 h < 24 h → l'ETL tient le rythme.

Contre-exemple : si l'ETL dure **30 h** pour un intervalle de **24 h**, les traitements se chevauchent, le retard s'accumule et le Cost Visibility Delay grimpe chaque jour. Il faut paralléliser, réduire la granularité ou espacer les mises à jour.

### Pourquoi c'est important pour les autres capabilities
- **Anomaly Management** : une détection au jour exige une donnée au jour ; en Crawl on réagit **plus d'une semaine** après, quand la facture arrive.
- **Reporting & Analytics** : les rapports doivent afficher leur **dernier rafraîchissement réussi** et signaler les périodes **périmées ou incomplètes**.

## Single source of truth
- **Leadership** *« supports centralized normalization and promotes a single source of truth »*.
- **Finance** rapproche l'usage des **factures** et **documente toute modification faite hors des systèmes sources** (éviter les retouches dans des tableurs parallèles).
- Sortie attendue (côté Reporting & Analytics) : un **dépôt FinOps central = source de vérité**. Voir [05 — Reporting & Analytics](05-reporting-analytics.md).
- En **Run**, le dépôt est **unifié** : usage, coût, performance, durabilité, tout l'historique, contrôles qualité automatisés.

### Personas et responsabilités
| Persona | Rôle dans Data Ingestion |
|---|---|
| **FinOps Practitioner** | Coordonne les besoins en sources, comble les manques, fixe la granularité, construit le **modèle de données de normalisation**, valide les sources de façon proactive, gère le cycle de vie du dépôt, documente les attentes de reporting |
| **Product** | Fournit les données business ou produit nécessaires aux **KPIs** (dénominateur des unit economics) |
| **Finance** | Donne accès aux données, s'assure que les sources à jour sont utilisées, **rapproche usage et factures**, consigne les changements faits hors des systèmes sources |
| **Procurement** | Inscrit les **exigences de données dans les contrats** fournisseurs |
| **Engineering** | Partage les données de monitoring (performance, usage), **signale les écarts** |
| **Leadership** | Soutient la normalisation centralisée et la **source unique de vérité** |
| **Allied Personas** | Partagent la donnée de leur périmètre, fournissent les schémas, signalent écarts et changements |

### Maturité
| Crawl | Walk | Run |
|---|---|---|
| Outils **natifs** du fournisseur | Ingestion **multi-cloud** au niveau **ressource** | **Dépôt unifié** : usage, coût, performance, durabilité |
| Données **résumées** | Métriques de coût **normalisées** (outil tiers ou **FOCUS**) | Données granulaires, y compris **SaaS et licences** |
| Chaque source analysée **séparément** | La plupart de l'historique capté | Normalisation sur **toutes** les sources |
| Corrélation et transformations **manuelles**, en plusieurs étapes | Ajout de l'**utilisation** et du **carbone** ; **contrôles de complétude** | **Tout l'historique**, contrôles qualité **automatisés** |

## Tableaux de comparaison / de décision
| Situation | Réponse framework |
|---|---|
| Une seule source, outils natifs suffisants | Ingestion inutile ou minimale ; Crawl assumé |
| Trois clouds + deux SaaS à comparer | Normaliser, **FOCUS en priorité** |
| La donnée arrive une fois par mois avec la facture | Viser une livraison **au moins quotidienne** |
| Un fournisseur change le format de son export | Identifier sous **1 jour ouvré**, adapter sous **3** |
| L'ETL dure plus que l'intervalle de mise à jour | KPI **ETL Processing Time** en échec ; revoir la chaîne |
| Les chiffres Finance et FinOps divergent | Rapprocher usage et factures ; source unique de vérité |
| Un éditeur SaaS ne fournit pas de données exploitables | **Procurement** inscrit l'exigence au contrat |
| Besoin d'unit economics | Ingérer les **données business** (Product) |

| Notion | Ne pas confondre avec |
|---|---|
| **Data Ingestion** (collecter, stocker, normaliser) | **Reporting & Analytics** (produire des insights à partir de la donnée) |
| **Normaliser** (même modèle de champs) | **Allouer** (rattacher un coût à un propriétaire) |
| **Cost Visibility Delay** (génération → affichage) | **Data Update Frequency** (mise à jour → mise à jour) |
| **ETL Processing Time** (durée d'un traitement) | Temps d'ingestion (réception → stockage brut) |

## Pièges d'examen
- « Il faut la donnée la plus granulaire et la plus temps réel possible dès le départ » → **faux** : valeur à la **maturité actuelle**.
- « Toute organisation doit construire un pipeline d'ingestion » → **faux** : mono-fournisseur avec ses outils natifs = peut-être **aucune** ingestion.
- « Les données carbone ou business sont obligatoires » → **faux** : seules les données de **coût et d'usage des fournisseurs** le sont.
- « FOCUS est un outil d'ingestion » → **faux** : c'est une **spécification** ; les convertisseurs et outils l'implémentent.
- Confondre **Cost Visibility Delay** et **Data Update Frequency** : le premier part de la **génération du coût**.
- « Un ETL plus long que l'intervalle de mise à jour est acceptable » → **non**, il doit être **plus court**.
- « C'est le FinOps Practitioner qui décide seul des sources » → les besoins viennent d'**Allocation, Reporting & Analytics, Unit Economics** (et de la gouvernance).
- « Procurement n'a pas de rôle dans l'ingestion » → **faux** : il inscrit les exigences de données dans les **contrats**.
- Ancien nom **Data Ingestion & Normalization** = capability actuelle **Data Ingestion**.

## Questions flash
1. Quelle est la définition courte de Data Ingestion ?
<details><summary>Réponse</summary>

*Collect, transfer, store, and normalize data from various sources*, pour obtenir un dépôt interrogeable et contextualisé.
</details>

2. Quelle donnée est obligatoire ?
<details><summary>Réponse</summary>

Les données de **coût et d'usage des fournisseurs** (cloud et autres services facturés à l'usage). Le reste est optionnel.
</details>

3. Quelles capabilities fournissent les exigences de sources et de granularité ?
<details><summary>Réponse</summary>

**Allocation, Reporting & Analytics et Unit Economics** (plus la gouvernance pour fréquence, devise, audit, protection).
</details>

4. Formule du Cost Visibility Delay ?
<details><summary>Réponse</summary>

Moment d'affichage du coût − moment de génération du coût.
</details>

5. Quelle contrainte relie ETL Processing Time et Data Update Frequency ?
<details><summary>Réponse</summary>

L'ETL doit durer **moins** que l'intervalle entre deux mises à jour.
</details>

6. Délais attendus pour un incident de qualité de données ?
<details><summary>Réponse</summary>

Analysé sous **1 jour ouvré**, résolu sous **3 jours ouvrés** (même règle pour un changement dans une source).
</details>

7. Une organisation 100 % sur un seul cloud, avec les outils natifs : doit-elle ingérer ?
<details><summary>Réponse</summary>

Pas forcément : la page dit qu'elle *may not need to ingest or process any data*.
</details>

8. Quelle caractéristique est Walk : « sources analysées séparément » ou « métriques normalisées et contrôles de complétude » ?
<details><summary>Réponse</summary>

**Normalisées + contrôles de complétude** = Walk. Sources séparées = Crawl.
</details>

9. Quelle persona inscrit les exigences de données dans les contrats ?
<details><summary>Réponse</summary>

**Procurement**.
</details>

10. Quelle persona promeut la source unique de vérité ?
<details><summary>Réponse</summary>

**Leadership** (normalisation centralisée).
</details>

## Sources
- https://www.finops.org/framework/capabilities/data-ingestion/ — définition, 3 blocs d'activités, données obligatoires et optionnelles, dimensionnement de l'effort, personas, maturité, mesures de succès et 3 KPIs à formule, convertisseurs FOCUS
- https://www.finops.org/framework/domains/understand-usage-cost/ — résultat du domaine, 5 questions, FOCUS en priorité, granularité adaptée à la maturité
- https://focus.finops.org/ — FOCUS comme spécification ouverte de normalisation
- https://github.com/finopsfoundation/focus_converters — convertisseurs FOCUS cités par la page
