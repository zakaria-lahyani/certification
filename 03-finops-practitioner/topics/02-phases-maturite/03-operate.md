# Operate : Continuous Improvement & Usage — FinOps Certified Practitioner
> Fiche détaillée du sujet « Operate » de la mind map de [02 — Phases et modèle de maturité](../02-phases-maturite.md). Domaine officiel : **FinOps Phases** (Inform, Optimize, Operate) ; pondération non publiée par la FinOps Foundation (voir le [programme](../../README.md)).

## L'essentiel en 5 lignes
- **Principe** : Operate **fait** ; on met en œuvre les changements identifiés en Optimize, même petits, puis on reboucle sur Inform.
- Sous-titre actuel : **Continuous Improvement & Usage** ; un petit changement incrémental modifie déjà les **unit metrics** et la valeur produite.
- Le succès repose sur une **culture de la responsabilité** : Engineering, Finance et business collaborent ; on décide **à tous les niveaux**.
- Au-delà de l'usage et des tarifs : **faire mûrir** des capabilities, **en ajouter**, **faire évoluer** les opérations FinOps.
- Operate n'est **pas une phase finale** : on reboucle en continu sur Inform (mesurer) et Optimize (nouvelles options).

## La phase Operate : définition et sous-titre Continuous Improvement & Usage
### Ce que dit la page Phases
- Définition : **implémenter** les changements identifiés en Optimize, y compris de petits changements incrémentaux, pour améliorer le parc technologique.
- Sous-titre affiché aujourd'hui par finops.org (pages /framework/phases/ et /framework/lifecycle/) : ***Continuous Improvement & Usage***.
- Microsoft Learn (mis à jour le 2025-09-05) : Operate consiste à **mettre en œuvre des changements organisationnels pour opérationnaliser le FinOps** : policies de **gouvernance**, **suivi de la conformité**, **programmes de formation**, **lignes directrices d'équipe** et **policies d'automatisation** alignées sur les objectifs de l'organisation.

### Reconnaître Operate par son sous-titre
- À l'examen : une réponse qui commence par *Continuous Improvement* désigne Operate. Le fond : **mettre en œuvre + amélioration continue**.
- Un libellé ancien non confirmé est signalé dans [Points non confirmés](#points-non-confirmés).

### Mnémotechnique
- **« Voir → Choisir → Faire »** : Operate = **faire**.
- **« VA – RU – CI »** : initiales des sous-titres dans l'ordre des phases, *Visibility & Allocation* · *Rates & Usage* · *Continuous Improvement* (& Usage).

## Mettre en œuvre les changements retenus
### Ce qu'on met en œuvre

| Option priorisée en Optimize | Action en Operate |
|---|---|
| Rightsizing de 40 VM | Exécuter le rightsizing en production, avec fenêtre de changement |
| Achat d'un savings plan | **Acheter** l'engagement validé (Procurement / Finance) |
| Arrêt des dev la nuit | Déployer l'automatisation d'arrêt / redémarrage |
| Stratégie de tags obligatoire | Déployer une **policy** qui bloque les ressources sans tags |
| Licences SaaS inutilisées | Retirer les licences, mettre à jour le contrat |
| Auto-termination des clusters | Déployer la **cluster policy** sur tous les workspaces |

### Petits pas, effet mesurable
- La page Phases insiste : **même une petite action incrémentale** change les unit metrics.
- Une action réalisée vaut mieux qu'une option parfaite jamais exécutée (lien avec l'*analysis paralysis*, voir [04 — Lifecycle](04-lifecycle.md)).

### Exemple chiffré : effet d'une action sur une unit metric
- Service de recherche : 60 000 €/mois, 12 000 000 requêtes → coût unitaire 60 000 / 12 000 000 = **0,0050 €/requête**.
- Action Operate : arrêt de 2 index de pré-production oubliés (−4 800 €/mois), volume inchangé.
- Nouveau coût : 55 200 € → 55 200 / 12 000 000 = **0,0046 €/requête**, soit −8 %.
- Le résultat sera **vérifié en Inform** au cycle suivant (facture réelle, volume réel).

### Répondre aux anomalies
- **Détecter** l'anomalie = Inform ; **y répondre** (trier, corriger, router au propriétaire, intégrer au ticketing / à la gestion des incidents) = Operate.
- Intégrer les alertes d'anomalie de coût dans l'outil d'ITSM (ex. ServiceNow), c'est **faire mûrir** la capability Anomaly Management : en Run, la page Anomaly Management décrit des alertes qui s'intègrent aux **systèmes de gestion d'événements ou de ticketing**.

## La culture de la responsabilité (culture of accountability)
### Ce que dit la page Phases
- Le succès d'Operate repose sur **une culture de la responsabilité où les équipes d'ingénierie, de finance et du business collaborent** à partir des données d'Inform.
- Les décisions se prennent **à tous les niveaux** de l'organisation, pas seulement dans l'équipe FinOps.

### Les principes en jeu

| Principe | Traduction en Operate |
|---|---|
| *Teams need to collaborate* | Rituels communs Engineering / Finance / Product |
| *Everyone takes ownership for their technology usage* | Chaque équipe applique les actions sur son périmètre |
| *FinOps should be enabled centrally* | L'équipe centrale outille, forme, automatise ; elle ne fait pas tout à la place des équipes |
| *Business value drives technology decisions* | On garde les actions qui servent la valeur, pas celles qui coupent tout |

Voir [02 — Les six principes](../01-principes-scopes-personas/02-six-principes.md).

### Leviers de culture
- **Formation et enablement** : programmes de formation FinOps, office hours, vocabulaire commun (capability FinOps Education & Enablement, voir [02 — Team](../06-manage-finops-practice/02-team.md)).
- **FinOps Champions** dans chaque BU : relais locaux de la pratique (voir [07 — Team models](../01-principes-scopes-personas/07-team-models.md)).
- **Gouvernance** : policies, guardrails, seuils de risque (capability Governance, Policy & Risk, voir [03 — Rules and money](../06-manage-finops-practice/03-rules-and-money.md)).
- **Transparence** : showback régulier, revue des KPIs avec les équipes.

### Rôle des personas en Operate

| Persona | Contribution typique |
|---|---|
| FinOps Practitioner | Coordonne, outille, suit les KPIs, anime la boucle |
| Engineering | Exécute les changements d'usage et d'architecture |
| Finance | Ajuste budgets et prévisions, valide les achats |
| Procurement | Signe contrats et engagements |
| Product | Arbitre valeur / coût, fournit le dénominateur des unit metrics |
| Leadership | Fixe les objectifs, alloue les ressources, sponsorise le changement culturel |

Détails des personas : [05 — Core personas](../01-principes-scopes-personas/05-core-personas.md).

## Faire mûrir les capabilities et faire évoluer la pratique
### Ce que dit la page Phases
- Les actions d'Operate ne se limitent pas à ajuster **usage** ou **tarifs**. Elles peuvent aussi :
  1. **faire mûrir des capabilities existantes** (ex. Allocation de Crawl à Walk) ;
  2. **mettre en place de nouvelles capabilities** (ex. lancer Unit Economics) ;
  3. **faire évoluer les opérations FinOps** (organisation de l'équipe, rituels, modèle de décision).
- Puis on **reboucle en continu** sur Inform et Optimize.

### Exemple : faire mûrir Anomaly Management (page Anomaly Management)

| Étape | Constat ou action |
|---|---|
| Crawl (actuel) | Vérification manuelle par reporting ; réaction **plus d'une semaine** après les faits ; **alertes budget** au lieu d'un service de détection ; alertes envoyées à l'équipe centrale |
| Action Operate | Déployer un outil de détection automatisée ; segmenter par métadonnées d'allocation ; router automatiquement vers les équipes responsables ; définir des KPIs |
| Walk (cible) | Détection automatisée ; seuils adaptés au contexte ; routage automatique vers les équipes responsables ; KPIs suivis par les équipes clés |
| Run (plus tard, si la valeur le justifie) | Intégration au ticketing ; seuils par persona ; analyse post-mortem ; automatisation qui suggère ou applique la résolution |

### Exemple : faire évoluer l'organisation FinOps
- Passer d'une équipe centrale qui fait tout à un modèle **hub and spoke** avec des Champions.
- Créer un comité mensuel Engineering / Finance / Product.
- Ajouter un **FinOps Assessment** périodique pour mesurer la progression (voir [07 — Assessment](07-assessment.md)).

### Exemple chiffré : décider de faire mûrir une capability
- Anomalies non détectées l'an dernier : 6 incidents, coût moyen 18 000 € chacun → 108 000 €.
- Hypothèse : une détection Walk (réaction en 1-2 jours au lieu de 10) réduit le coût moyen de 70 % → 108 000 × 0,30 = 32 400 €, soit **75 600 €** évités par an.
- Coût de l'outillage et du temps de mise en place : 25 000 €/an.
- Bénéfice net estimé : 75 600 − 25 000 = **50 600 €/an** → la maturation Crawl → Walk se justifie par la **valeur business** (voir [06 — Target maturity](06-target-maturity.md)).

## Gouvernance et automatisation : institutionnaliser
### Du conseil à la règle

| Niveau d'institutionnalisation | Exemple « tags » | Exemple « dev la nuit » |
|---|---|---|
| Recommandation (guideline) | Guide de tagging publié | Recommander d'éteindre les dev |
| Contrôle a posteriori | Rapport mensuel de conformité des tags | Rapport des environnements allumés la nuit |
| Garde-fou (guardrail) | Champs requis dans les templates, contrôlés périodiquement | Alerte au propriétaire après 20 h |
| Policy bloquante | Création **refusée** sans tags obligatoires | Arrêt **automatique** avec dérogation possible |

- La page Allocation situe les champs requis mais contrôlés périodiquement en **Walk**, et les métadonnées imposées comme **précondition du provisioning** en **Run**.
- Choisir le niveau selon la **valeur** et le **risque** : bloquer trop tôt freine les équipes ; ne jamais bloquer laisse la dérive s'installer.
- Capability concernée : **Governance, Policy & Risk** ; automatisation : **Automation, Tools & Services** (voir [04 — Tools and neighbors](../06-manage-finops-practice/04-tools-and-neighbors.md)).

### Suivre la mise en œuvre

| Option (issue d'Optimize) | Responsable | Échéance | Statut | Gain attendu | Gain mesuré (Inform) |
|---|---|---|---|---|---|
| Arrêt des dev la nuit | Lead plateforme | M+1 | Fait | 13 980 €/mois | 12 600 €/mois |
| Savings plan 75 % | Procurement | M+2 | En cours | 10 500 €/mois | — |
| Rightsizing des bases | Équipe data | M+2 | Planifié | 4 000 €/mois | — |

- Chaque ligne a **un propriétaire** ; l'écart entre gain attendu et gain mesuré relance le cycle (Inform puis Optimize).
- Exemple de calcul : réalisation de l'arrêt nocturne = 12 600 / 13 980 ≈ **90 %** du gain attendu.

## Operate selon la maturité

| Niveau | À quoi ressemble Operate |
|---|---|
| Crawl | Actions manuelles ponctuelles sur les *low hanging fruit* ; quelques équipes seulement |
| Walk | Processus réguliers et/ou automatisation pour la plupart des besoins ; actions suivies dans toute l'organisation |
| Run | Automatisation préférée ; toutes les équipes appliquent ; cas limites difficiles traités |

Repères tirés de la page Maturity Model (voir [05 — Maturity Model](05-maturity-model.md)).

## Classer une activité en Operate

| Activité | Phase | Indice |
|---|---|---|
| Exécuter le rightsizing validé en production | **Operate** | mise en œuvre |
| Acheter les engagements validés | **Operate** | mise en œuvre |
| Mettre en place une policy qui bloque les ressources sans tags | **Operate** | gouvernance appliquée |
| Automatiser l'arrêt des environnements de dev la nuit | **Operate** | action automatisée |
| Lancer un programme de formation FinOps pour les ingénieurs | **Operate** | culture, enablement |
| Nommer des FinOps Champions dans chaque BU | **Operate** | culture de la responsabilité |
| Faire évoluer une capability de Crawl à Walk | **Operate** | faire mûrir les capabilities |
| Réorganiser l'équipe FinOps et ses rituels | **Operate** | faire évoluer les opérations FinOps |
| Intégrer les alertes d'anomalie de coût dans ServiceNow | **Operate** | faire mûrir Anomaly Management |
| Lancer des « FinOps office hours » hebdomadaires | **Operate** | enablement |
| Lister les options de rightsizing | Optimize | identifier |
| Mesurer le gain réel du rightsizing | Inform | valider l'impact |

Règle d'or : **exécuter / institutionnaliser / changer l'organisation → Operate**.

## Tableaux de comparaison / de décision
### Operate face aux autres phases

| | Inform | Optimize | **Operate** |
|---|---|---|---|
| Sous-titre | Visibility & Allocation | Rates & Usage | **Continuous Improvement & Usage** |
| Verbe | Voir | Choisir | **Faire** |
| Livrable | Visibilité, KPIs | Options priorisées + backlog | **Changements appliqués, capabilities mûries, organisation adaptée** |
| Exemple anomalie | Détecter | Proposer une remédiation | **Remédier, intégrer au ticketing** |
| Exemple tags | Mesurer la conformité | Proposer un standard | **Imposer par policy** |

### « Mise en œuvre » ou « option » ?

| Formulation de la question | Phase |
|---|---|
| *recommend, identify, evaluate, prioritize, backlog* | Optimize |
| *implement, execute, deploy, enforce, automate, train, roll out* | **Operate** |
| *measure, report, allocate, forecast, benchmark, validate* | Inform |

## Pièges d'examen
- « Operate = seulement ajuster usage et tarifs » → faux : on fait aussi **mûrir ou ajouter des capabilities** et **évoluer l'organisation FinOps**.
- « Operate est la dernière phase, ensuite la pratique est terminée » → faux : on **reboucle en continu**.
- « Seule l'équipe FinOps décide en Operate » → faux : décisions **à tous les niveaux**, culture de la responsabilité partagée.
- « Former les ingénieurs = Inform » → faux : l'enablement et la culture relèvent d'Operate.
- « Une petite action ne vaut pas la peine » → faux : même un changement incrémental modifie les unit metrics.
- « Vérifier le résultat d'une action = Operate » → la **vérification** se fait en Inform (retour dans la boucle).
- Sous-titre : la page actuelle dit **Continuous Improvement & Usage** (pas *Continuous Improvement & Cost*, ni *Rates & Usage*, qui est Optimize).
- « Faire mûrir toutes les capabilities jusqu'à Run » → faux : la maturation se justifie par la **valeur business**.

## Questions flash
1. Sous-titre actuel d'Operate sur finops.org ?
<details><summary>Réponse</summary>

**Continuous Improvement & Usage**.
</details>

2. Définition d'Operate ?
<details><summary>Réponse</summary>

**Mettre en œuvre** les changements identifiés en Optimize, y compris de petits changements incrémentaux.
</details>

3. Sur quoi repose le succès d'Operate selon la page Phases ?
<details><summary>Réponse</summary>

Sur une **culture de la responsabilité** où Engineering, Finance et business collaborent à partir des données d'Inform, avec des décisions à tous les niveaux.
</details>

4. Trois types d'actions possibles en Operate au-delà d'ajuster usage et tarifs ?
<details><summary>Réponse</summary>

Faire **mûrir** des capabilities existantes, **mettre en place** de nouvelles capabilities, **faire évoluer** les opérations FinOps.
</details>

5. « Nommer des FinOps Champions dans chaque BU » : quelle phase ?
<details><summary>Réponse</summary>

**Operate** (culture de la responsabilité, enablement).
</details>

6. Que fait-on après Operate ?
<details><summary>Réponse</summary>

On **reboucle** sur Inform (valider l'impact) et Optimize (nouvelles options) : la boucle est continue.
</details>

7. Selon Microsoft Learn, quels éléments organisationnels met-on en place en Operate ?
<details><summary>Réponse</summary>

Policies de gouvernance, suivi de la conformité, programmes de formation, lignes directrices d'équipe, policies d'automatisation alignées sur les objectifs.
</details>

8. Intégrer les alertes d'anomalie de coût au ticketing : quelle phase, et quel effet ?
<details><summary>Réponse</summary>

**Operate** ; cela fait mûrir Anomaly Management (marqueur de Run sur la page de la capability).
</details>

9. Coût 60 000 € pour 12 M requêtes, puis 55 200 € pour le même volume. Variation du coût unitaire ?
<details><summary>Réponse</summary>

0,0050 € → 0,0046 € par requête, soit **−8 %**.
</details>

10. Déployer une policy qui refuse la création de ressources sans tags obligatoires : quelle phase, et quel niveau de maturité d'Allocation cela évoque-t-il ?
<details><summary>Réponse</summary>

**Operate** (gouvernance appliquée) ; métadonnées imposées comme précondition du provisioning = marqueur **Run** de la page Allocation.
</details>

## Points non confirmés
- Certains supports de cours plus anciens écriraient le sous-titre d'Operate *Continuous Improvement & **Operations***. Aucune source en ligne trouvée (finops.org, Microsoft Learn, recherche web du 2026-12-21) : seules les pages actuelles avec *Continuous Improvement & Usage* sont confirmées.

## Sources
- https://www.finops.org/framework/phases/ — définition d'Operate, changements incrémentaux, culture of accountability, maturer / ajouter des capabilities, rebouclage
- https://www.finops.org/framework/lifecycle/ — l'ancienne URL affiche la même page, sous-titre *Continuous Improvement & Usage*
- https://learn.microsoft.com/en-us/training/modules/get-started-with-finops/5-finops-phases — Operate : gouvernance, conformité, formation, policies d'automatisation
- https://www.finops.org/framework/capabilities/anomaly-management/ — maturité Crawl/Walk/Run (plus d'une semaine, alertes budget, ticketing)
- https://www.finops.org/framework/maturity-model/ — maturation par la valeur business
