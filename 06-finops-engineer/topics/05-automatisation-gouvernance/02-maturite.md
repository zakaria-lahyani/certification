# Maturité de l'automatisation — FinOps Certified Engineer
> Fiche détaillée du sujet « Maturité » de la mind map de [05 — Automatisation et gouvernance](../05-automatisation-gouvernance.md). Domaine officiel : **Automation** (thème officiel du cours ; capabilities *Automation, Tools & Services* et *Governance, Policy & Risk* du domaine *Manage the FinOps Practice*).

## L'essentiel en 5 lignes
- Trois niveaux opérationnels : **manuel** (un humain détecte et agit), **semi-automatisé** (l'outil détecte et propose, **un humain approuve**), **entièrement automatisé** (détection + action sans approbation, **encadrée** par exclusions, journal et rollback).
- Progression recommandée par règle : **rapport / dry-run → approbation → automatique**, en commençant par le **hors-prod**, et en mesurant les faux positifs à chaque palier.
- Shift-Left FinOps (*Automation, Tools & Services*) : Crawl = **script lancé à la main**, Walk = **delta de coût dans la PR** (CI/CD), Run = **application en direct** (throttling, chemins de repli, arrêts planifiés).
- La grille de maturité de la même capability place pourtant en Walk un **script planifié (ex. chaque nuit) pas encore dans la CI/CD**. À l'examen : **manuel après coup → planifié → dans le pipeline → en direct**.
- *Governance, Policy & Risk* : Crawl = politique **documentée**, vérifiée **à la main en revue de design** ; Run = politique **intégrée aux outils de build et de déploiement**, conformité surveillée automatiquement, guardrails et automation sur **la plupart des décisions de routine**.

## Manuel
### Fonctionnement
- Un humain lance une requête, lit le résultat et agit (portail, CLI).
- Exemple : requête Azure Resource Graph lancée à la main pour lister les disques non attachés, puis suppression dans le portail.

```bash
az graph query -q "
Resources
| where type =~ 'microsoft.compute/disks'
| where tostring(properties.diskState) =~ 'Unattached'
| project name, resourceGroup, sku = tostring(sku.name),
          sizeGB = toint(properties.diskSizeGB),
          owner = tostring(tags['owner'])" -o table
```

### Quand c'est le bon niveau
- **Découverte** : on ne sait pas encore ce qu'on cherche ni combien il y en a.
- **Règle floue** : la décision dépend du contexte (une ressource « inutilisée » peut être un plan de reprise).
- Volume faible : automatiser coûterait plus que l'effort manuel.

### Limites
- Dépend de la **bonne volonté** et de la disponibilité d'une personne ; non reproductible ; agit **après coup**.
- C'est précisément le marqueur **Crawl** des deux capabilities : *« A manually run script or dashboard flags obvious waste after the fact »* (*Automation, Tools & Services*) ; conformité vérifiée à la main en revue de design (*Governance, Policy & Risk*).

## Semi auto approbation
### Fonctionnement (*human-in-the-loop*)
1. L'outil **détecte** selon une règle versionnée (planifiée ou événementielle).
2. Il **propose** une action précise : message ChatOps avec boutons, ticket ITSM, **pull request IaC** générée.
3. Un humain **approuve ou refuse** ; la décision et son auteur sont **journalisés**.
4. L'outil **exécute** l'action approuvée.

| Support d'approbation | Exemple | Atout |
|---|---|---|
| ChatOps (Teams, Slack) | « 12 disques orphelins dans `rg-data-dev`, supprimer ? » | Rapide, contexte dans le message |
| Ticket ITSM | Ticket au propriétaire avec date d'action prévue | Traçabilité, SLA |
| Pull request IaC | PR qui change `vm_size` de D8 à D4 | Revue de code, rollback par revert |
| Approbation native | AWS Budgets action en mode *requires approval* | Pas de code à maintenir |

### Quand c'est le bon niveau
- **Action risquée** (suppression, rightsizing en prod).
- **Règle récente** : on veut mesurer le **False Positive Rate** avant de retirer l'humain.
- Décision qui demande un contexte métier que l'outil n'a pas.

### Exemple natif : AWS Budgets actions
- Une budget action peut s'exécuter **automatiquement** ou **après approbation manuelle**.
- Statuts : *Standby* (évaluation), **Requires approval**, *Completed*, *Reversed* (annulée, n'est plus évaluée pour le reste de la période ; *Reset* pour la réévaluer).
- Même mécanisme, deux niveaux de maturité : on commence en *requires approval*, on passe en automatique quand la règle est fiable.

## Full auto encadré
### Fonctionnement
- Détection + action **sans approbation**, mais avec garde-fous :
  - **périmètre** limité (tags, environnements, scopes) ;
  - **tag d'exclusion** documenté (`schedule=off`, `finops-exclude`) ;
  - **plafond d'actions** par exécution (ex. 20 ressources, arrêt au-delà) ;
  - **journal** de chaque action (règle, ressource, avant/après) ;
  - **rollback** possible (redémarrer, restaurer un snapshot).
- Exemple : arrêt nocturne des VM taguées `env=dev`, redémarrage à 7 h, opt-out par tag.

### Conditions pour y arriver
| Condition | Mesure |
|---|---|
| Règle **stable** | Pas de changement de logique depuis plusieurs cycles |
| **Faux positifs faibles** | *False Positive Rate* mesuré en mode rapport puis approbation |
| Action **réversible** ou protégée | Stop plutôt que delete, snapshot avant suppression |
| Propriétaire **identifié** | Tag `owner` présent, notification avant ou après action |
| Pas de conflit | Automatisation inscrite à l'**inventaire** |

### Exemple de progression d'une règle (illustratif)
| Mois | Mode | Résultat mesuré | Décision |
|---|---|---|---|
| 1 | **Rapport / dry-run** sur tout le parc | 200 disques signalés ; revue : 30 légitimes (FPR = 30/200 = **15 %**) | Affiner : exclure les disques de moins de 14 jours et ceux tagués `dr=true` |
| 2 | Rapport après affinage | 120 signalés, 6 légitimes (FPR = **5 %**) | Passer en approbation, hors-prod |
| 3 | **Approbation** ChatOps, hors-prod | 95 % d'approbations, aucune restauration demandée | Passer en automatique hors-prod |
| 4 | **Automatique** hors-prod, approbation en prod | 0 incident (*Service Impact* nul) | Revue trimestrielle de la règle |

### Mettre en œuvre la progression avec les outils
| Palier | Azure | AWS | GCP | CI/CD |
|---|---|---|---|---|
| Rapport | `audit`, assignation en `DoNotEnforce` | AWS Config (détection), rapport tag policies | Policy en **dry-run** (`dryRunSpec`) | `warn`, `soft_fail`, *advisory* |
| Déploiement progressif | `resourceSelectors` (une région, un type), mode `Enroll` (scopes inscrits) | SCP attachée à une **OU de test** | Policy sur un **folder** pilote | Règle active sur un dépôt pilote |
| Approbation | ChatOps / tickets ; budget action en *requires approval* | Budget action *requires approval* ; Config remédiation **manuelle** | Fonction qui crée un ticket | Gate : approbation au-dessus d'un seuil |
| Automatique | `deny`, `modify` + remédiation | SCP sur l'OU cible, Config auto-remédiation, budget action automatique | Policy active (`spec`) | `fail`, *hard-mandatory* |

### Signes qu'une règle peut monter d'un palier
| Signal | Seuil indicatif (à définir par l'organisation) |
|---|---|
| *False Positive Rate* | Bas et stable sur plusieurs cycles |
| *Service Impact* | Aucun déploiement légitime gêné pendant la phase précédente |
| Taux d'approbation en semi-auto | Proche de 100 % : l'humain n'ajoute plus d'information |
| Propriétaires identifiés | Tag `owner` présent sur l'essentiel du périmètre |
| Chemin d'exception | Documenté et testé |

### Redescendre d'un palier
- Une hausse du FPR, un incident causé par l'automatisation ou un changement d'architecture (nouveau type de ressource) justifient de **repasser en approbation ou en rapport**, le temps de corriger la règle.
- Ce retour arrière doit être **prévu** (paramètre d'effet, override d'assignation, interrupteur de configuration) et non improvisé.

### Qui fait quoi
| Persona | Rôle dans la maturité de l'automatisation |
|---|---|
| **FinOps Practitioner** | Définit les politiques et cibles d'automatisation, coordonne guardrails et automation, suit les KPIs |
| **Engineering** | Implémente et opère les contrôles techniques, remonte les signaux de risque, corrige les écarts |
| **Finance** | Fixe les seuils financiers (gates), suit le ROI des outils |
| **Leadership** | Sponsorise, accepte les décisions de risque dans son autorité |

## Crawl, walk, run des deux capabilities
### Automation, Tools & Services
| Niveau | Critères officiels (paraphrase) |
|---|---|
| **Crawl** | Besoins recueillis de façon réactive, peu d'étude de marché, **pas d'analyse build/buy/automate** ; script ou dashboard **lancé à la main** qui signale le gaspillage **après coup** |
| **Walk** | Recueil des besoins structuré et répétable, analyse build/buy/automate **de base** pour les gros investissements, méthode de ROI de base, revues post-implémentation périodiques ; script **planifié** (ex. chaque nuit) **pas encore intégré à la CI/CD** |
| **Run** | Recueil continu auprès de toutes les personas, analyse **détaillée et documentée**, **ROI réel comparé au projeté**, formation continue, évaluation continue face au marché |

### Governance, Policy & Risk
| Niveau | Critères officiels (paraphrase) |
|---|---|
| **Crawl** | *« Policy exists as documentation; compliance is checked manually, during design review »* ; gouvernance informelle et réactive, centrée sur les risques visibles |
| **Walk** | Politiques **élargies et standardisées** entre catégories technologiques, cadence de revue, collaboration transverse, outils pour automatiser le monitoring là où c'est possible ; application encore largement manuelle |
| **Run** | *« Policy is embedded in build and deployment tooling »* ; conformité surveillée en continu avec analyse de tendance, risques FinOps dans les registres d'entreprise, guardrails et automation sur la plupart des décisions de routine, exceptions réinjectées |

### Shift-left : deux paragraphes, une direction
| Niveau | *Automation, Tools & Services* (paragraphe Shift-Left) | *Governance, Policy & Risk* (paragraphe Shifting Left) |
|---|---|---|
| **Crawl** | Script lancé à la main qui signale une ressource surdimensionnée | Contrôle manuel en revue de design |
| **Walk** | Contrôles de coût dans la **CI/CD** : la PR affiche le delta | Politique dans le **pipeline de livraison**, vérifiée avant merge ou déploiement |
| **Run** | **Application en direct** : throttling, chemins de repli, règles d'arrêt planifié | Application jusqu'au **runtime** : seuils, escalade, registre d'exceptions réinjecté |

### Le même besoin à chaque niveau : VM surdimensionnées
| Niveau | Mise en œuvre | Moment où le coût est vu |
|---|---|---|
| **Crawl** | Un ingénieur lance une requête sur les métriques CPU une fois par trimestre et envoie un fichier aux équipes | Des semaines après la dépense |
| **Walk** (grille) | Job **nocturne** qui compare taille et usage et ouvre des tickets ; pas encore dans le pipeline | Le lendemain |
| **Walk** (shift-left) | La PR qui crée une VM affiche le **delta de coût** ; règle `warn` si la taille dépasse le catalogue | Avant le merge |
| **Run** | Taille hors catalogue **refusée** au runtime (`deny` / SCP) sauf exception ; autoscaling et arrêts planifiés appliqués en continu ; exceptions revues et réinjectées dans le catalogue | Avant la création, et pendant l'exécution |

- Écart à connaître : la **grille de maturité** de *Automation, Tools & Services* place le nightly hors CI/CD en Walk, et celle de *Governance* réserve l'application dans les outils de build au Run, alors que les paragraphes shift-left placent la CI/CD dès Walk.
- Réponse sûre en QCM : retenir l'**ordre** (manuel après coup → planifié → pipeline → en direct) et choisir l'option **la plus en amont et la plus automatique** pour « Run ».
- Modèle de maturité général et bon niveau cible : fiches FOCP [05-maturity-model](../../../03-finops-practitioner/topics/02-phases-maturite/05-maturity-model.md) et [06-target-maturity](../../../03-finops-practitioner/topics/02-phases-maturite/06-target-maturity.md). Le Run n'est pas un objectif partout : on vise le niveau qui apporte de la valeur.

## Tableaux de comparaison / de décision
| | Manuel | Semi-automatisé | Entièrement automatisé |
|---|---|---|---|
| Qui détecte | Humain | Outil | Outil |
| Qui décide | Humain | **Humain** (approbation) | Règle |
| Qui exécute | Humain | Outil | Outil |
| Latence | Jours à semaines | Heures | Minutes |
| Risque d'erreur | Oubli, incohérence | Faible | Faux positif à grande échelle |
| Bon pour | Découverte, règle floue | Action risquée, règle récente | Règle stable, action réversible |
| Marqueur de maturité | Crawl | Walk | Run (avec garde-fous) |

| Situation | Niveau conseillé |
|---|---|
| Première analyse des IP publiques libres | Manuel / rapport |
| Règle de nettoyage créée le mois dernier, FPR inconnu | Rapport puis approbation |
| Suppression de snapshots en prod | Approbation |
| Arrêt nocturne dev avec opt-out, FPR < 2 % depuis 3 mois | Automatique |
| Achat de savings plan | Recommandation automatique, décision humaine (toujours) |
| Héritage du tag `cost-center` depuis le RG | Automatique dès le départ (réversible, règle binaire) |
| Rightsizing d'une base de prod | Recommandation + PR, approbation de l'équipe |
| Nouvelle règle SCP sur toute l'organisation | OU de test d'abord, puis extension |
| Règle automatique dont le FPR remonte à 12 % | Redescendre en approbation, corriger |

## Pièges d'examen
- Passer directement en **automatique partout** dès le premier jour : la bonne réponse commence par rapport / dry-run, hors-prod.
- Croire que « Run » = un **meilleur dashboard** : Run = application dans le pipeline et en direct.
- Classer un **nightly hors CI/CD** en Run : c'est du Walk selon la grille officielle.
- Confondre **semi-automatisé** et manuel : dans le semi-auto, l'outil détecte et exécute, seul le **feu vert** est humain.
- Oublier qu'« entièrement automatisé » implique des **garde-fous** (exclusions, plafond, journal, rollback).
- Viser le Run sur toutes les capabilities : la cible dépend de la valeur et du contexte.
- Rester en semi-automatique **pour toujours** sur une règle stable : l'approbation systématique devient du bruit (*alert fatigue*) et coûte de la vitesse.
- Croire qu'on ne redescend jamais d'un palier : un FPR qui remonte ou un incident justifie de repasser en approbation.
- Attacher une SCP bloquante à la racine sans passer par une OU de test (AWS le déconseille).
- Mesurer la maturité au **nombre de scripts** plutôt qu'à la part des politiques appliquées automatiquement (*Governance Automation Coverage*).

## Questions flash
1. Les trois niveaux opérationnels d'automatisation ?
<details><summary>Réponse</summary>

**Manuel**, **semi-automatisé** (approbation humaine), **entièrement automatisé** encadré.
</details>

2. Quel est le marqueur Crawl de *Automation, Tools & Services* ?
<details><summary>Réponse</summary>

Un script ou dashboard **lancé à la main** qui signale le gaspillage **après coup**.
</details>

3. Où la grille officielle place-t-elle un script planifié chaque nuit, hors CI/CD ?
<details><summary>Réponse</summary>

En **Walk**.
</details>

4. Run selon le paragraphe Shift-Left de *Automation, Tools & Services* ?
<details><summary>Réponse</summary>

**Application en direct** au moment de la consommation : throttling, chemins de repli, arrêts planifiés.
</details>

5. Run selon les critères de *Governance, Policy & Risk* ?
<details><summary>Réponse</summary>

Politique **intégrée aux outils de build et de déploiement**, conformité surveillée automatiquement avec tendance, guardrails et automation sur la plupart des décisions de routine.
</details>

6. Ordre recommandé pour introduire une règle de remédiation ?
<details><summary>Réponse</summary>

**Rapport / dry-run → approbation → automatique**, hors-prod d'abord.
</details>

7. Quel indicateur décide du passage d'approbation à automatique ?
<details><summary>Réponse</summary>

Le **False Positive Rate** (avec la stabilité de la règle et l'absence de *Service Impact*).
</details>

8. Statuts d'une AWS Budgets action ?
<details><summary>Réponse</summary>

*Standby*, *Requires approval*, *Completed*, *Reversed* (et *Reset* pour réévaluer une action annulée).
</details>

9. 200 signalements, 30 légitimes : FPR ?
<details><summary>Réponse</summary>

30 / 200 = **15 %**.
</details>

10. Faut-il viser Run sur toutes les capabilities ?
<details><summary>Réponse</summary>

Non : la cible de maturité dépend de la **valeur** apportée et du contexte.
</details>

## Sources
- https://www.finops.org/framework/capabilities/automation-tools-services/ — maturité Crawl/Walk/Run (script manuel, nightly hors CI/CD), paragraphe Shift-Left
- https://www.finops.org/framework/capabilities/policy-governance/ — maturité Governance (Crawl documentation + revue manuelle, Run dans les outils de build et de déploiement), paragraphe Shifting Left
- https://www.finops.org/framework/maturity-model/ — principe du modèle crawl, walk, run
- https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-action-review.html — approbation, statuts et annulation des budget actions
- https://learn.microsoft.com/en-us/azure/governance/resource-graph/overview — requêtes Resource Graph
