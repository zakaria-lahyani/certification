# Quoi automatiser — FinOps Certified Engineer
> Fiche détaillée du sujet « Quoi automatiser » de la mind map de [05 — Automatisation et gouvernance](../05-automatisation-gouvernance.md). Domaine officiel : **Automation** (thème officiel du cours ; capabilities *Automation, Tools & Services* et *Governance, Policy & Risk* du domaine *Manage the FinOps Practice*).

## L'essentiel en 5 lignes
- **FinOps Automation Solution** (définition officielle) : *« the use of scripting, workflows, APIs, or other programmatic approaches to automate repeatable FinOps activities »* : on automatise ce qui est **répétable**, pour réduire l'effort manuel, gagner en cohérence et passer à l'échelle.
- Règle de tri : **plus l'action est réversible, fréquente, à faible valeur et à faible rayon d'impact, plus on peut l'automatiser complètement** ; achat d'engagements, suppression en prod et rightsizing en prod gardent un **humain dans la boucle**.
- Quatre familles de candidats : **ingestion des données** (exports FOCUS), **tagging et anomalies**, **planification et nettoyage**, **engagements** (rapport et recommandation automatiques, achat validé par un humain).
- L'automatisation **route vers le propriétaire** (tag `owner` / `team`), elle ne remplace pas sa responsabilité : principe *Everyone takes ownership for their technology usage*.
- Les **cibles d'automatisation** sont une sortie officielle de *Governance, Policy & Risk* ; *Automation, Tools & Services* les outille. KPI de pilotage : part des activités manuelles répétables automatisées ([08-mesure](08-mesure.md)).

## Pourquoi et comment choisir
### Définitions à connaître
| Terme officiel | Sens (paraphrase de finops.org) |
|---|---|
| **FinOps Automation Solution** | Scripts, workflows, API ou autre approche programmatique qui automatisent une activité FinOps **répétable** |
| **FinOps Tool** | Logiciel qui active une ou plusieurs capabilities pour des personas |
| **Shift-Left FinOps** | *« the tooling surfaces a cost signal or blocks an action before the cost is incurred, not after »* |
| **Automation** (mécanisme de gouvernance) | *« encodes policy compliance directly into systems and processes »* : policy as code, plateformes qui détectent, alertent, corrigent et rapportent |

Rappel des bases (définitions, 3 volets, build/buy/automate) : fiche FOCP [Outils et voisins](../../../03-finops-practitioner/topics/06-manage-finops-practice/04-tools-and-neighbors.md). Ici, on choisit **quelles tâches** automatiser et **jusqu'où**.

### Grille de décision « jusqu'où automatiser »
| Critère | Automatisation complète | Humain dans la boucle |
|---|---|---|
| **Réversibilité** | Réversible (stop, tag, scale down) | Irréversible (suppression de données, engagement 1 ou 3 ans) |
| **Fréquence** | Quotidienne, centaines d'occurrences | Rare (quelques fois par an) |
| **Valeur unitaire** | Faible (un disque de 4 Gio) | Élevée (réservation à 6 chiffres) |
| **Rayon d'impact** | Sandbox, dev, une ressource | Prod, multi-équipes, toute l'organisation |
| **Clarté de la règle** | Binaire (tag présent ou non) | Dépend du contexte (charge saisonnière, roadmap) |
| **Taux de faux positifs mesuré** | Faible et stable | Inconnu ou élevé |

Méthode pratique (score illustratif) : noter chaque critère de 0 (humain) à 2 (auto). Total ≥ 10 sur 12 → automatique avec garde-fous ; 6 à 9 → semi-automatique (approbation) ; ≤ 5 → manuel outillé (rapport, recommandation). Exemple : arrêt nocturne des VM `env=dev` = réversible 2, fréquent 2, faible valeur 2, dev 2, règle claire 2, faux positifs faibles 2 → **12**, automatique. Achat d'un savings plan 3 ans = 0, 0, 0, 0, 1, 1 → **2**, humain.

### Construire le backlog d'automatisation
1. **Inventorier** les tâches FinOps répétables (volet officiel *Develop a Strategy* : inventaire des automatisations, outils et services existants, cartographie sur les capabilities).
2. Pour chaque tâche : fréquence, temps humain par occurrence, délai de réaction actuel, coût d'une erreur.
3. **Prioriser** par gain annuel et risque ; estimer le coût de construction et d'exploitation.
4. Rattacher chaque automatisation à une **politique** (les cibles d'automatisation viennent de *Governance, Policy & Risk*) et à un **propriétaire**.

| Tâche (exemple) | Fréquence | Temps / occurrence | Temps annuel | Coût de construction | Retour |
|---|---|---|---|---|---|
| Rapport de tags manquants | Hebdo | 2 h | 104 h | 3 jours (24 h) | < 3 mois |
| Arrêt manuel des VM dev | Quotidien | 15 min | 65 h (260 jours) | 1 jour (8 h) + exclusions | < 2 mois en temps humain, bien moins avec le coût inactif évité |
| Revue des réservations à expiration | Mensuel | 3 h | 36 h | 2 jours | ~5 mois |
| Achat de savings plan | Trimestriel | 1 jour | 4 jours | — | Ne pas automatiser la décision |

- Le temps humain n'est qu'une partie du gain : le **coût inactif évité** (dépense stoppée plus tôt) pèse souvent davantage.
- Le coût d'exploitation compte : une automatisation non maintenue devient de la **dette** (règles obsolètes, faux positifs).

### Ce qu'on gagne, ce qu'on risque
- Gains : moins d'effort manuel, cohérence, passage à l'échelle, réaction plus rapide (coût arrêté **avant** de s'accumuler), données plus fiables pour l'allocation.
- Risques : faux positifs (suppression d'une ressource utile), *Service Impact* (blocage d'un déploiement légitime), automatisations qui se contredisent, **alert fatigue**, identité d'automatisation trop privilégiée. Les parades sont détaillées en [06-remediation](06-remediation.md).

## Ingestion FOCUS
### Ce qu'on automatise
| Étape | Automatisation | Contrôle |
|---|---|---|
| Export des données de coût | Export planifié au format **FOCUS** : Azure Cost Management exports, AWS Data Exports, export de facturation GCP vers BigQuery | Fraîcheur (dernière partition arrivée), échecs d'export |
| Chargement | Pipeline vers le lakehouse (tables bronze → silver) | Volumétrie, doublons, schéma |
| Enrichissement | Jointure avec la table des tags / CMDB, règles de répartition des coûts partagés | Part de coût non allouée |
| Publication | Modèles et dashboards rafraîchis, showback mensuel | Revue humaine du contenu |

- Humain dans la boucle : **non** pour la chaîne, **oui** pour la qualité (surveiller la fraîcheur et les échecs, traiter les écarts avec la facture).
- Pourquoi FOCUS : un schéma commun multi-fournisseurs rend les automatisations **réutilisables** (même requête pour Azure, AWS, GCP) et facilite le changement d'outil. Colonnes et versions : [04-focus](../01-comprendre-couts-allocation/04-focus.md) ; sources et granularité : [03-donnees-facturation](../01-comprendre-couts-allocation/03-donnees-facturation.md).

### Exemple : contrôle de fraîcheur automatisé
```sql
-- Alerte si la donnée FOCUS a plus de 48 h de retard (seuil illustratif)
SELECT MAX(ChargePeriodEnd) AS derniere_periode,
       CASE WHEN MAX(ChargePeriodEnd) < CURRENT_TIMESTAMP - INTERVAL 48 HOURS
            THEN 'ALERTE' ELSE 'OK' END AS statut
FROM finops.focus_costs;
```
- `ChargePeriodEnd` est une colonne FOCUS ; la syntaxe d'intervalle dépend du moteur SQL.
- Rappel Azure : données de coût disponibles en général **en 8 à 24 h** ; un retard de quelques heures n'est pas une panne.

## Tagging et anomalies
### Tagging
| Tâche | Déclencheur | Action automatique | Humain ? |
|---|---|---|---|
| **Tag à la création** | Événement de création | Hériter du tag du RG / compte (Azure `modify`), fonction qui ajoute `created-by` | Non |
| **Tags manquants / invalides (existant)** | Planifié ou évaluation de politique | Rapport, ticket au propriétaire ; tâche de remédiation `modify` pour l'héritable | **Oui** pour la valeur métier (`cost-center` exact) |
| **Tags manquants (neuf)** | Requête de création | Blocage (`deny`, SCP, contrainte custom GCP) avec message explicite | Non (le développeur corrige) |
| **Normalisation** (casse, valeurs) | Politique | Valeurs autorisées (`allowedValues`), tag policies AWS | Non |

- Ce qui s'automatise bien : **hériter** (le RG porte déjà la bonne valeur), **ajouter le créateur** (l'identité est dans l'événement), **refuser** le neuf non conforme.
- Ce qui ne s'automatise pas : **deviner** le bon centre de coût d'une ressource orpheline. L'outil propose, le propriétaire confirme.
- Mécanismes par fournisseur : [03-policy-as-code](03-policy-as-code.md) ; stratégie de tags et coûts partagés : [05-allocation](../01-comprendre-couts-allocation/05-allocation.md).

### Anomalies
| Tâche | Déclencheur | Action automatique | Humain ? |
|---|---|---|---|
| Détection | Quotidien (modèle ou seuil) | Calcul de l'écart, regroupement par équipe | Non |
| **Routage** | Anomalie détectée | Notifier l'**équipe propriétaire** (ChatOps, ITSM) avec le contexte (service, compte, delta, tendance) | **Oui** : l'humain **qualifie** (attendue, erreur, incident) |
| Freinage hors-prod | Anomalie confirmée ou seuil de budget | Scale down, stop, refus de nouvelles créations | Possible en sandbox, humain en prod |

- Le routage vers le bon propriétaire est la vraie valeur : une alerte envoyée à une boîte commune ne déclenche rien (*alert fatigue*). Cycle complet de gestion des anomalies : [07-anomalies](../01-comprendre-couts-allocation/07-anomalies.md).

### Budgets
- **Budget dépassé ou prévu** : notification automatique ; en hors-prod, action automatique possible (stop, refus de créations). En prod, l'humain décide.
- Un budget Azure ou GCP **n'arrête rien** seul ; AWS Budgets actions peuvent appliquer une IAM policy ou une SCP, ou cibler des instances EC2/RDS, **automatiquement ou après approbation**. Chaînes détaillées : [06-remediation](06-remediation.md).

## Planification et nettoyage
### Planification (allumer seulement si utile)
| Cible | Action | Garde-fou |
|---|---|---|
| VM / instances dev-test | Stop / désallocation le soir et le week-end, redémarrage le matin | Tag d'exclusion `schedule=off`, fuseau de l'équipe |
| Bases hors-prod | Pause ou scale-to-zero (si le service le permet) | Vérifier les jobs de nuit |
| Clusters de calcul | Auto-termination, autoscaling borné | Politique de compute (ex. Databricks) |

- Calcul : une VM dev à 0,40 €/h allumée 24 × 7 = 168 h/semaine. Allumée 12 h × 5 jours = 60 h. Économie = (168 − 60) / 168 = **64 %**, soit 0,40 × 108 = **43,20 €/semaine** par VM. Sur 50 VM : 2 160 €/semaine.
- Détails de l'usage : [03-allumer-si-utile](../02-optimisation-usage/03-allumer-si-utile.md).

### Nettoyage (gaspillage)
| Ressource | Signal | Séquence automatique |
|---|---|---|
| Disques non attachés | `managedBy` nul (Azure), volume `available` (AWS) | Marquer → notifier → délai de grâce → snapshot → supprimer |
| IP publiques libres | Non associées | Notifier → libérer après délai |
| Snapshots anciens | Âge > politique de rétention | Rapport → suppression selon la rétention |
| Ressources à utilisation nulle | Métriques à zéro sur la fenêtre | Avis mensuel → décommissionnement la semaine suivante **sauf justification** (exemple officiel de *Governance, Policy & Risk*) |

- Approbation : **implicite** (délai de grâce, opt-out par tag) hors prod ; **explicite** en prod.
- Inventaire des gaspillages : [04-gaspillage](../02-optimisation-usage/04-gaspillage.md).

### Rightsizing
- Analyse planifiée des métriques (fenêtre de 2 à 4 semaines, pratique courante) → recommandation → **ticket ou PR IaC générée**.
- **Humain dans la boucle** : risque de performance ; automatique seulement en hors-prod. Méthode : [02-rightsizing](../02-optimisation-usage/02-rightsizing.md).

## Engagements avec humain
| Étape | Automatisée ? | Exemple |
|---|---|---|
| Mesure de **couverture** et d'**utilisation** | Oui | Rapport quotidien par famille d'instances |
| Alerte d'**expiration** | Oui | J-90, J-30 avant la fin d'une réservation |
| **Recommandation** d'achat | Oui | Calcul sur l'usage stable des 30 derniers jours |
| **Achat** | **Non** (validation Finance + owner) | Engagement financier **irréversible** sur 1 ou 3 ans |
| Renouvellement | Possible si la politique l'autorise explicitement | Renouvellement auto d'une réservation dont l'utilisation reste > seuil |

- Pourquoi l'humain : l'achat d'engagement engage la trésorerie, crée un **risque contractuel** si l'usage baisse et dépend de la roadmap (migration, modernisation) que l'outil ne connaît pas.
- Ordre classique : **optimiser l'usage d'abord**, puis engager la base stable. Règles et politique d'engagement : [05-regles](../03-optimisation-tarif/05-regles.md).

## Autres candidats
### Plafonds de consommation IA
- Quotas et **limites de débit** à la passerelle IA, alerte puis throttling au seuil ; **une clé d'API par équipe ou application** pour l'allocation (paper FinOps Foundation *FinOps for AI Overview*).
- Côté fournisseur : AWS Budgets propose des **AI cost budgets** qui peuvent **bloquer les nouvelles requêtes Amazon Bedrock** quand la dépense atteint la limite (les budgets IA par utilisateur ou groupe alertent mais ne bloquent pas).
- Humain : pour **relever** un plafond. Coûts IA et GenAI : [08-ia-genai](../02-optimisation-usage/08-ia-genai.md).

### Récupération de sièges SaaS
- Seuil d'inactivité (ex. 90 jours) → notifier l'utilisateur → retirer la licence → rapport avant renouvellement.
- La reclamation automatisée est un critère **Run** de la capability *Licensing & SaaS*.

### Reporting et showback
- Génération et diffusion planifiées (alignées sur la clôture mensuelle) ; le **contenu** reste relu par un humain.

## Tableaux de comparaison / de décision
| Tâche | Déclencheur | Niveau d'automatisation conseillé |
|---|---|---|
| Ingestion FOCUS | Planifié (quotidien) | Complet, surveillé |
| Héritage de tag | Création | Complet |
| `created-by` | Événement de création | Complet |
| Valeur métier d'un tag manquant | Planifié | Semi (proposition, confirmation) |
| Routage d'anomalie | Détection | Complet (routage) + humain (qualification) |
| Arrêt dev la nuit | Horaire | Complet avec opt-out |
| Disques orphelins | Planifié | Semi → complet après mesure des faux positifs |
| Rightsizing prod | Planifié | Recommandation + PR, humain |
| Achat d'engagement | Planifié | Recommandation, **humain** |
| Plafond IA | Continu | Complet (limite) + humain (relèvement) |
| Sièges SaaS inactifs | Seuil d'inactivité | Complet avec délai de grâce |

| Si la question dit… | Réponse attendue |
|---|---|
| « irréversible », « 3 ans », « engagement » | Humain dans la boucle |
| « dev », « sandbox », « réversible », « opt-out » | Automatisation complète encadrée |
| « nouvelle règle », « faux positifs inconnus » | Rapport ou approbation d'abord ([02-maturite](02-maturite.md)) |
| « quasi temps réel », « identité du créateur » | Pattern événementiel ([06-remediation](06-remediation.md)) |

## Pièges d'examen
- Automatiser **l'achat** de réservations ou savings plans sans validation : non, l'engagement est irréversible.
- L'automatisation **la plus agressive** n'est pas la meilleure réponse : délai de grâce, exclusions, hors-prod d'abord.
- Confondre automatiser la **détection** et automatiser l'**action** : on peut automatiser la première sans la seconde.
- Croire qu'une automatisation peut **inventer** la bonne valeur de `cost-center` : elle hérite ou propose, le propriétaire confirme.
- Envoyer les alertes à une adresse commune : sans **routage vers le propriétaire**, pas d'action.
- Optimiser le **tarif** d'un gaspillage (réserver des disques orphelins) au lieu de supprimer le gaspillage.
- Oublier la **surveillance** de la chaîne d'ingestion : une automatisation silencieusement en échec donne des rapports faux.
- Penser qu'un budget « arrête » la dépense : il notifie ; l'action doit être configurée.

## Questions flash
1. Définition officielle d'une *FinOps Automation Solution* ?
<details><summary>Réponse</summary>

Scripts, workflows, API ou autres approches programmatiques qui automatisent des activités FinOps **répétables**.
</details>

2. Quatre critères qui poussent vers l'automatisation complète ?
<details><summary>Réponse</summary>

Action **réversible**, **fréquente**, à **faible valeur** unitaire et à **faible rayon d'impact** (plus une règle claire et peu de faux positifs).
</details>

3. Pourquoi garder un humain pour l'achat d'engagements ?
<details><summary>Réponse</summary>

Engagement financier **irréversible** (1 ou 3 ans), risque contractuel si l'usage baisse, dépendance à la roadmap que l'outil ignore.
</details>

4. Quelle partie du traitement d'une anomalie reste humaine ?
<details><summary>Réponse</summary>

La **qualification** (attendue, erreur, incident) ; détection et routage vers l'équipe propriétaire sont automatisés.
</details>

5. Gain d'un arrêt nocturne qui passe une VM de 168 h à 60 h par semaine ?
<details><summary>Réponse</summary>

(168 − 60) / 168 ≈ **64 %** du coût de calcul de la VM.
</details>

6. Séquence sûre pour supprimer des disques non attachés ?
<details><summary>Réponse</summary>

Marquer → notifier le propriétaire → délai de grâce → snapshot → supprimer, avec un tag d'exclusion.
</details>

7. Que fournit FOCUS à l'automatisation ?
<details><summary>Réponse</summary>

Un schéma commun multi-fournisseurs : requêtes et règles **réutilisables**, moins d'intégration, changement d'outil facilité.
</details>

8. Quel service AWS peut bloquer les requêtes Bedrock à la limite d'un budget ?
<details><summary>Réponse</summary>

**AWS Budgets** avec un *AI cost budget* (pas les budgets IA par utilisateur ou groupe, qui ne font qu'alerter).
</details>

9. Exemple officiel de *Governance, Policy & Risk* pour les ressources à utilisation nulle ?
<details><summary>Réponse</summary>

Avis **mensuel** aux équipes, puis **décommissionnement automatique** la semaine suivante sauf justification documentée.
</details>

10. Une automatisation remplace-t-elle la responsabilité du propriétaire ?
<details><summary>Réponse</summary>

Non : elle **route** vers lui (tag `owner`) ; principe *Everyone takes ownership for their technology usage*.
</details>

## Sources
- https://www.finops.org/framework/capabilities/automation-tools-services/ — définitions *FinOps Automation Solution* et *Shift-Left FinOps*, KPIs (activités automatisées, coût inactif évité)
- https://www.finops.org/framework/capabilities/policy-governance/ — guidelines / guardrails / automation, exemple des ressources à utilisation nulle
- https://www.finops.org/wg/finops-for-ai-overview/ — limites d'usage IA, clé d'API par équipe
- https://www.finops.org/framework/capabilities/licensing-saas/ — reclamation automatisée au niveau Run
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-controls.html — budget actions (IAM, SCP, EC2/RDS, automatique ou approbation), blocage Bedrock par AI cost budget
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/tutorial-acm-create-budgets — données en 8–24 h, budgets qui n'arrêtent pas la consommation
- https://focus.finops.org/ — spécification FOCUS (colonne `ChargePeriodEnd`)
