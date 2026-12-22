# 5. Pipelines, Lakeflow Jobs et cycle de vie — part de 30–35 %
> DP-750 · [Programme](../README.md) · [Suivi](../suivi.md) · [Sticker](../stickers.md#topic-05)

Le domaine « Deploy and maintain data pipelines and workloads » pèse 30–35 % ; ce topic en couvre trois sous-parties sur quatre (la supervision est au topic 06). Réflexe : **une fonction native de Databricks (dépendance, Run if, retry, notification, bundle) bat toujours du code maison**, et en production le code passe par **Git, des tests et un bundle**, jamais par un copier-coller dans le workspace.

## Le principe
- **En une phrase :** on conçoit un pipeline comme un DAG de tâches idempotentes reliées par des dépendances conditionnelles, on le rend résistant (retries, alertes, redémarrages), puis on le fait vivre par Git, des tests et un déploiement automatisé.
- **L'image à retenir :** la cuisine d'un restaurant. La **recette** est le pipeline (ordre des étapes, SDP pour les plats standard, notebook pour le plat du chef). Le **chef de cuisine** est Lakeflow Jobs : il lance chaque poste quand le précédent a fini (precedence constraints), refait un plat raté (retry), prévient la salle (notification). Le **carnet de recettes versionné** est Git, la **dégustation** est la pyramide de tests (le cuisinier goûte la sauce, la brigade goûte l'assiette, le client valide le menu : UAT), et la **livraison du menu** dans les autres restaurants de la chaîne est le bundle.
- **La question à se poser à l'examen :** « Existe-t-il un réglage natif qui fait ça ? » (Run if, retry, timeout, health rule, notification, trigger, bundle). Puis : « Qui exécute, avec quelle identité, et dans quel environnement ? » (Git folder perso, SP de la CI, target de bundle, catalogue de test).

### Arbre de décision

| L'énoncé dit… | Réponse (pourquoi) |
|---|---|
| « La transformation ne doit démarrer qu'après l'ingestion » (precedence constraint) | `depends_on` + Run if **All succeeded** (le défaut) |
| « Une tâche de nettoyage doit tourner quoi qu'il arrive » | Run if **All done** (équivalent ADF : Upon Completion) |
| « ETL standard, qualité déclarative, lignage automatique » | **Lakeflow Spark Declarative Pipelines** (ordre, incrémental, retries gérés) |
| « Logique procédurale, appels d'API, bibliothèque spécifique » | **Notebook** dans une tâche de job |
| « Faire échouer la tâche quand un contrôle de données échoue » | `raise` dans le notebook (`exit()` laisse la tâche Succeeded) |
| « Erreur réseau passagère » | Retries de tâche (1 à 3), tâche idempotente |
| « Stream toujours actif, relancé seul après une panne » | Job **continu** : backoff exponentiel |
| « Le pipeline lancé à la main n'a pas été relancé après l'erreur » | Le lancer par un **job** ou l'API : seuls ces runs ont retries et restart |
| « Prévenir l'astreinte sur Teams une seule fois après tous les retries » | Destination système Teams + notification de tâche *Mute until the last retry* |
| « Lancer quand les trois tables sources ont été mises à jour » | Trigger **Table update** en mode **All tables are updated** |
| « Azure DevOps, même tenant, connexion d'un Git folder » | Jeton **Entra ID** automatique ; PAT seulement en cross-tenant |
| « Les métiers doivent valider le rapport avant la prod » | **UAT** en staging, critères définis avant le développement |
| « Déployer jobs et pipelines dans dev, staging, prod depuis Azure DevOps » | **Bundle** + CLI dans `AzureCLI@2`, service connection en **workload identity federation** |
| « Pas de CLI, il faut créer ou remplacer le job par HTTP » | Jeton Entra ID + `jobs/create` ou `jobs/reset` (API 2.2) |
| « ADF orchestre ; lancer un job Databricks serverless existant » | Activité ADF **Job** (`jobId`, `jobParameters`) |

## Fiches détaillées par sujet
- [Conception des pipelines](05-pipelines-jobs-cicd/01-conception-pipelines.md) — ordre des opérations, notebook ou SDP, precedence constraints (Run if, ADF, SSIS), `dbutils.notebook.run()` et `%run`, création d'un pipeline SDP, ADF comme orchestrateur
- [Erreurs, alertes et redémarrages](05-pipelines-jobs-cicd/02-erreurs-alertes-redemarrages.md) — `try/except` et `raise`, retries, jobs continus, retries des pipelines, notifications Teams et webhook, alertes ADF
- [Git et Azure DevOps](05-pipelines-jobs-cicd/03-git-azure-devops.md) — Entra ID ou PAT, bonnes pratiques, branches, PR, conflits, limites, Git en production
- [Stratégie de tests](05-pipelines-jobs-cicd/04-strategie-de-tests.md) — pyramide, pytest, intégration sur un catalogue de test, bout en bout, UAT, place dans la CI
- [Bundles : CLI, Azure DevOps et API REST](05-pipelines-jobs-cicd/05-bundles-cli-api-rest.md) — packaging, options de `deploy`, service connections, déploiement depuis le workspace, appels REST

## Déjà vu dans DE Associate, DE Pro ou AZ-104

| Objectif du programme | Où réviser | Ce qui change pour la DP-750 |
|---|---|---|
| Design task logic for Lakeflow Jobs | [DE Associate — DAG et dépendances](../../01-databricks-de-associate/topics/04-lakeflow-jobs/03-dag-et-dependances.md), [Contrôle de flux](../../01-databricks-de-associate/topics/04-lakeflow-jobs/04-controle-de-flux.md), [DE Pro — Jobs](../../02-databricks-de-professional/topics/01-code-python-sql/06-jobs.md) | Vocabulaire « precedence constraints » ; comparaison avec ADF |
| Choose between notebook and Lakeflow Spark Declarative Pipelines | [DE Pro — Choix moteur](../../02-databricks-de-professional/topics/01-code-python-sql/05-choix-moteur.md), [DE Pro — Pipelines](../../02-databricks-de-professional/topics/01-code-python-sql/04-pipelines.md) | Critères du module Microsoft (équipe, prototypage, sinks Event Hubs) |
| Create a job, including setup and configuration | [DE Associate — Tâches](../../01-databricks-de-associate/topics/04-lakeflow-jobs/01-taches.md), [Compute des jobs](../../01-databricks-de-associate/topics/04-lakeflow-jobs/02-compute-des-jobs.md), [Concurrence](../../01-databricks-de-associate/topics/04-lakeflow-jobs/06-concurrence.md) | Minimum : tâche, compute, nom unique ; création aussi depuis ADF |
| Configure job triggers ; Schedule a job | [DE Associate — Déclencheurs](../../01-databricks-de-associate/topics/04-lakeflow-jobs/05-declencheurs.md) | Fuseau UTC conseillé (heure d'été), exemples cron du module |
| Configure alerts for a job | [DE Pro — Jobs UI](../../02-databricks-de-professional/topics/04-monitoring-alerting/05-jobs-ui.md) | Destination **Microsoft Teams**, webhook, alertes ADF |
| Configure automatic restarts | [DE Associate — Contrôle de flux](../../01-databricks-de-associate/topics/04-lakeflow-jobs/04-controle-de-flux.md), [DE Pro — Pipelines](../../02-databricks-de-professional/topics/01-code-python-sql/04-pipelines.md) | Propriétés `pipelines.numUpdateRetryAttempts` / `maxFlowRetryAttempts` |
| Apply version control best practices using Git ; branching, PR, conflicts | [DE Associate — Git folders](../../01-databricks-de-associate/topics/05-cicd/01-git-folders.md), [DE Pro — Git folders](../../02-databricks-de-professional/topics/08-debugging-deploying/05-git-folders.md) | **Azure DevOps** et Entra ID, cross-tenant, CAP, allowlist |
| Implement a testing strategy (unit, integration) | [DE Pro — Tests](../../02-databricks-de-professional/topics/01-code-python-sql/08-tests.md) | Ajout du **bout en bout** et de l'**UAT** |
| Configure and package Declarative Automation Bundles | [DE Associate — Bundles](../../01-databricks-de-associate/topics/05-cicd/02-bundles.md), [Targets](../../01-databricks-de-associate/topics/05-cicd/03-targets.md), [Variables](../../01-databricks-de-associate/topics/05-cicd/04-variables.md), [DE Pro — Structure de projet](../../02-databricks-de-professional/topics/01-code-python-sql/01-bundles.md) | Rien de neuf : réviser |
| Deploy a bundle by using the Databricks CLI | [DE Associate — CLI](../../01-databricks-de-associate/topics/05-cicd/05-cli.md), [Sécurité CI](../../01-databricks-de-associate/topics/05-cicd/06-securite-ci.md), [DE Pro — Bundles](../../02-databricks-de-professional/topics/08-debugging-deploying/04-bundles.md) | Auth **Azure DevOps** par service connection ARM |
| Troubleshoot jobs (repair) — lien avec le topic 06 | [DE Pro — Repair run](../../02-databricks-de-professional/topics/08-debugging-deploying/03-repair-run.md) | — |
| Identités Entra (SP, managed identity) pour la CI | [AZ-104 — Entra ID](../../04-az-104/topics/01-identites-gouvernance/01-entra-id.md), [AZ-104 — Azure RBAC](../../04-az-104/topics/01-identites-gouvernance/02-azure-rbac.md) | Le SP doit **aussi** être ajouté au workspace |
| Alertes ADF dans Azure Monitor | [AZ-104 — Alertes](../../04-az-104/topics/05-monitoring-sauvegarde/02-alertes.md) | Règles d'alerte sur les métriques de la fabrique |

## Ce qu'il faut maîtriser

### 1. Concevoir l'ordre des opérations et choisir l'outil
Détail : [fiche Conception](05-pipelines-jobs-cicd/01-conception-pipelines.md).
- Ordre Microsoft : **ingest** (bronze, brut, incrémental) → **clean and validate** (silver) → **transform** → **load** (gold : full refresh, append ou merge) → **serve** → **monitor**.
- Principes : garder le brut pour rejouer, valider tôt, étapes **idempotentes**, paralléliser ce qui est indépendant.

| | Notebook | Lakeflow Spark Declarative Pipelines |
|---|---|---|
| Style | Procédural : **comment** | Déclaratif : **quoi** (ST, MV, flows) |
| Ordre, parallélisme | À définir (tâches, cellules) | Déduits des dépendances |
| Erreurs | `try/except`, retries de job | Retries intégrés : tâche Spark, flow, pipeline |
| Qualité | Code | Expectations |
| Lignage, graphe | Lignage UC seulement | Graphe du pipeline, event log |
| Pour | Logique complexe, API, prototypage, tuning fin | ETL de production répétable, CDC, équipe SQL |

### 2. Logique des tâches et precedence constraints

| Run if (Lakeflow Jobs) | Valeur API | Équivalent ADF |
|---|---|---|
| All succeeded (défaut) | `ALL_SUCCESS` | Upon Success |
| At least one succeeded | `AT_LEAST_ONE_SUCCESS` | Upon Completion + If Condition `@or(...)` |
| None failed | `NONE_FAILED` | — |
| All done | `ALL_DONE` | Upon Completion |
| At least one failed | `AT_LEAST_ONE_FAILED` | Upon Failure |
| All failed | `ALL_FAILED` | — |

- **If/else** réagit à une **valeur** (task value, job parameter) ; **Run if** à un **statut** ; **For each** répète une tâche sur une liste.
- Paramètres : `{{job.parameters.x}}` → `dbutils.widgets.get("x")` ; date de déclenchement `{{job.trigger.time.iso_date}}` ; valeurs entre tâches `dbutils.jobs.taskValues.set/get`.
- Compute conseillé par type de tâche (module Microsoft) : notebooks et scripts Python → **serverless jobs** ; SQL → **SQL warehouse serverless** ; pipelines → **serverless** ; JAR et Spark Submit → **classic jobs compute**.
- Désactiver une tâche la saute au run sans perdre sa configuration ni son historique.

### 3. Créer un pipeline : notebooks ou SDP
- Notebooks : un job, une tâche par notebook, `depends_on` ; dans l'UI, ajouter une tâche alors qu'une autre est sélectionnée crée la dépendance.
- `dbutils.notebook.run(path, timeout_seconds, arguments)` : job éphémère, retour = chaîne d'`exit`, `WorkflowException` en cas d'erreur, `0` = pas de timeout, 30 jours maximum ; pour l'**ETL piloté par métadonnées**. `%run` : inclusion en ligne, sans valeur de retour.
- SDP : **Jobs & Pipelines → Create → ETL pipeline**, catalogue et schéma par défaut, serverless, **Lakeflow Pipelines Editor**, **dry run**, puis tâche **Pipeline** dans un job.
- ADF : activité **Job** (`DatabricksJob`, serverless, `jobId`, `jobParameters`) ou **Notebook** (cluster défini dans le linked service ; auth par token ou managed identity).

### 4. Gestion des erreurs
Détail : [fiche Erreurs, alertes et redémarrages](05-pipelines-jobs-cicd/02-erreurs-alertes-redemarrages.md).
```python
from pyspark.errors import PySparkException
try:
    df = spark.read.table("main.sales.orders_raw")
except PySparkException as e:
    if e.getErrorClass() == "TABLE_OR_VIEW_NOT_FOUND":
        print("Source absente", e.getMessageParameters())
    raise                                   # toujours relancer : la tâche doit échouer
```
- `dbutils.notebook.exit(...)` = fin **normale** (Succeeded) ; `raise` = **Failed**.
- Job : retries (aucun par défaut, intervalle en ms), timeout (par tentative), Run if, repair.
- SDP : expectations `EXPECT` (warn), `DROP ROW`, `FAIL UPDATE` (arrête **ce flow**, les autres continuent).
- ADF : Upon Failure (Try-Catch), retry d'activité.

### 5. Créer et configurer un job
- Minimum : une **tâche**, un **compute**, un **nom unique** (le planning est facultatif : lancement manuel).
- Canaux : UI (**Jobs & Pipelines → Create → Job**), Jobs API **2.2** (`POST /api/2.2/jobs/create`), CLI (`databricks jobs create --json @job.json`), **bundle**.
- Réglages du job : paramètres, tags (propagés aux job clusters), notifications, **max concurrent runs = 1** par défaut, **queue** activée par défaut pour les jobs créés dans l'UI depuis le 15 avril 2024 (attente jusqu'à **48 h**), seuils de durée, permissions et **run as** (service principal en production).
- Serverless : mode **performance optimized** par défaut ; **standard** pour un batch tolérant (moins cher).

### 6. Triggers et planning

| Trigger | Quand | Points clés |
|---|---|---|
| **Scheduled** simple | « toutes les 12 h » | Premier run choisi par le planificateur |
| **Scheduled** avancé | Cron **Quartz** + fuseau | 6 ou 7 champs, seconde en premier ; `?` sur jour du mois ou de la semaine ; minimum **10 s** entre runs |
| **File arrival** | Nouveaux fichiers dans un **volume** ou une **external location** UC | Vérification environ chaque minute ; un fichier **écrasé** ne déclenche rien ; sans file events : 50 jobs par workspace et 10 000 fichiers par emplacement |
| **Table update** | Tables UC modifiées | **Any** ou **All tables are updated** ; *minimum time between triggers*, *wait after last change* |
| **Continuous** | Toujours actif | Un seul run ; backoff exponentiel ; serverless = triggers bornés (`AvailableNow`) |

```text
0 15 10 ? * MON-FRI    jours ouvrés à 10 h 15
0 0 8 1 * ?            le 1er du mois à 8 h
0 30 6 ? * 6L          dernier vendredi du mois à 6 h 30
0 0 */2 * * ?          toutes les 2 heures
```
- Heure d'été : un fuseau avec DST peut sauter ou décaler un run horaire ; **UTC** pour des intervalles absolus.
- Le planificateur n'est pas fait pour la faible latence (retards possibles de plusieurs minutes).

### 7. Alertes d'un job
- Événements : **Start, Success, Failure, Duration warning, Streaming backlog** (moyenne sur 10 min).
- Destinations : email ou **destinations système** créées par un admin : **Microsoft Teams**, Slack, PagerDuty, **webhook** ; **3 maximum par type d'événement**.
- Job : une notification par run, pas à chaque retry. Tâche : à chaque tentative, sauf **Mute notifications until the last retry**. Muets possibles pour runs **skipped** et **canceled**.
- *Succeeded with failures* = succès : pas d'`on_failure` du job.
- Pipeline : notifications **email** seulement (update réussi, échec récupérable, échec fatal, échec de flow).
- ADF : *Monitor* + règles d'alerte Azure Monitor (runs en échec) vers des action groups.

### 8. Redémarrages automatiques

| Objet | Mécanisme | Défaut |
|---|---|---|
| Tâche de job classique | Retries (nombre, intervalle en ms, *retry on timeout*) | **Aucun** retry |
| Tâche serverless | Auto-optimisation des retries | **Activée** (désactiver si non idempotent) |
| Job continu | Backoff exponentiel du job entier ; *Task retry mode* `On failure` | Illimité ; 3 retries de tâche pour un job à une tâche |
| Pipeline lancé par job, API ou continu | Restart du cluster, retries de flow puis d'update | `maxFlowRetryAttempts` = 2 ; `numUpdateRetryAttempts` = 5 (triggered), illimité (continu) |
| Pipeline lancé par *Run now* (non continu) | Cluster réutilisé 2 h | **Pas** de retry |

Recommandation Microsoft : 1 à 3 retries, 30 s à 5 min d'intervalle, jamais illimité, opérations idempotentes.

### 9. Git
Détail : [fiche Git et Azure DevOps](05-pipelines-jobs-cicd/03-git-azure-devops.md).
- Un **Git folder par développeur**, une **branche** par sujet (`feature/…`, `bugfix/…`, `users/<nom>/…`), **PR chez le provider**, `main` protégée.
- Azure DevOps : jeton **Entra ID** par défaut (même tenant) ; **PAT** en cross-tenant ; CAP à adapter ; allowlist `dev.azure.com`, `visualstudio.com`.
- Conflit : Keep all current / Take all incoming / édition des marqueurs → **Mark As Resolved** → **Continue Merge / Rebase** ; **Abort**.
- `.gitignore` seulement pour les fichiers non suivis ; un pull qui modifie un notebook remet son état à zéro.
- Limites : branche **1 Go**, moins de **20 000** assets, HTTPS seulement, 10 credentials par utilisateur.

### 10. Stratégie de tests
Détail : [fiche Stratégie de tests](05-pipelines-jobs-cicd/04-strategie-de-tests.md).

| Type | Périmètre | Données | Quand |
|---|---|---|---|
| Unitaire (pytest) | Une fonction | Synthétiques (fixtures) | Chaque commit, chaque PR |
| Intégration | Plusieurs composants | Catalogue ou schéma de test | Après déploiement sur `test` |
| Bout en bout | Pipeline complet | Entrées connues, nettoyées après | Pipeline de déploiement, staging, heures creuses |
| UAT | Scénarios métier | Réalistes, en staging | Avant la prod, par les métiers |

```python
import sys, pytest
sys.dont_write_bytecode = True
retcode = pytest.main(["tests/", "-v", "-p", "no:cacheprovider"])
assert retcode == 0, "Tests en échec"          # la tâche échoue, la CI s'arrête
```

### 11. Bundles : configurer et packager
- `databricks.yml` **à la racine**, `include: [resources/*.yml]`, `variables` (`${var.x}`, `--var`, `BUNDLE_VAR_x`), `artifacts` (wheel), `targets` (`workspace.host` par environnement), `mode: development | production`, `presets`.
- Chemins relatifs au YAML qui les déclare ; configuration possible en Python.

### 12. Déployer : CLI et API REST
Détail : [fiche Bundles](05-pipelines-jobs-cicd/05-bundles-cli-api-rest.md).
```bash
databricks bundle validate -t prod
databricks bundle plan -t prod
databricks bundle deploy -t prod --auto-approve      # --force-lock, --fail-on-active-runs
databricks bundle run -t prod sales_daily
```
- Azure DevOps : service connection **ARM en workload identity federation**, CLI dans **`AzureCLI@2`** avec `useGlobalConfig: true` ; SP **ajouté au workspace** ; alternative OAuth M2M (`DATABRICKS_CLIENT_ID` / `SECRET`).
- API REST : pas d'endpoint « deploy bundle » documenté ; jeton Entra (`az account get-access-token --resource 2ff814a6-3304-4ab8-85cb-cd0e6f879c1d`), puis `POST /api/2.0/workspace/import`, `POST /api/2.2/jobs/create` ou `jobs/reset`, `POST /api/2.0/pipelines`, `POST /api/2.2/jobs/run-now`. Sans CLI, on perd état, variables, verrou et suppression des ressources retirées.
- Déploiement depuis le **workspace** (UI) : en tant qu'utilisateur courant, pas vers un autre workspace.

## Mind map
```mermaid
mindmap
  root((Pipelines jobs CICD))
    Conception
      Ordre médaillon
      Notebook ou SDP
      Precedence constraints
        Run if
        ADF Upon Success Failure
      ADF activité Job
    Erreurs
      raise pas exit
      Retries et timeout
      Backoff job continu
      Retries pipeline par job
    Lakeflow Jobs
      Création UI API bundle
      Triggers
      Planning Quartz UTC
      Alertes
        Teams Slack webhook
        3 destinations
      Max concurrent runs 1
    Git
      Un Git folder par dev
      PR chez le provider
      Entra ID ou PAT
      Conflits
    Tests
      Pyramide
      Unitaires pytest
      Intégration et E2E
      UAT métier
    Bundles
      databricks.yml
      Targets et modes
      CLI validate plan deploy
      Azure DevOps WIF
      API REST
```

## Cheat codes
- **« Precedence constraint = depends_on + Run if. »**
  Le vocabulaire SSIS / ADF désigne les dépendances entre tâches et leur condition d'exécution.
- **« Exit sort, raise échoue. »**
  `dbutils.notebook.exit()` termine le notebook avec succès ; seule une exception fait échouer la tâche.
- **« Statut → Run if ; valeur → If/else ; liste → For each. »**
  Trois mécanismes de contrôle, trois questions différentes.
- **« Run now répare vite, le job répare seul. »**
  Un pipeline lancé à la main n'a pas de retry ; lancé par un job, l'API ou en continu, il redémarre seul.
- **« Continu = backoff, jamais de retry policy. »**
  Le job continu relance tout le job avec un délai croissant, sans limite.
- **« Trois sonnettes par événement, Teams par l'admin. »**
  Au plus 3 destinations système par type d'événement, créées dans les Admin Settings.
- **« La PR se fait chez le provider, le tenant décide du PAT. »**
  Même tenant : jeton Entra ID ; autre tenant : PAT Azure DevOps.
- **« Le CLI parle REST ; le bundle se souvient. »**
  L'API REST crée des ressources une par une ; le bundle ajoute état, variables, verrou et suppression.

### Chiffres à connaître

| Chiffre | Ce que c'est | Pour s'en souvenir |
|---|---|---|
| 30–35 % | Poids du domaine « Deploy and maintain » (partagé avec le topic 06) | Le plus gros domaine, avec « Prepare and process » |
| 6 | Conditions Run if | ADF n'en a que 4 (Success, Failure, Completion, Skip) |
| 0 | Retries par défaut d'une tâche classique | Sauf serverless et job continu |
| 3 | Destinations système par type d'événement ; retries max d'une tâche en *On failure* dans un job continu à une tâche | |
| 1 | `max_concurrent_runs` par défaut | |
| 48 h | Attente maximale d'un run en file | |
| 10 s | Intervalle minimal entre deux runs planifiés | |
| 10 min | Fenêtre de moyenne du backlog streaming avant notification | |
| 2 / 5 | `maxFlowRetryAttempts` / `numUpdateRetryAttempts` (triggered) | 2 essais de plus par flow, 5 par update |
| 2 h | Durée de réutilisation du cluster d'un pipeline lancé à la main | `pipelines.clusterShutdown.delay` |
| 30 jours | Durée maximale d'un `dbutils.notebook.run()` ; branche locale gardée après suppression distante | |
| 1 Go / 20 000 | Taille d'une branche de Git folder / assets recommandés au maximum | |
| 10 | Credentials Git par utilisateur | |
| 10 Mo | Contenu maximal d'un `workspace/import` | |
| 1 000 | Tâches maximales dans une requête `jobs/create` ou `jobs/reset` | |
| `2ff814a6-…` | Identifiant de ressource Azure Databricks pour un jeton Entra ID | |
| CLI 1.20.0 | Retrait du moteur Terraform des bundles (oct. 2026) | Moteur direct GA en 1.3.0 |

## Pièges d'examen
- **`dbutils.notebook.exit("FAILED")`** pour signaler un échec : la tâche reste **Succeeded**. Lever une exception.
- **`except Exception: pass`** autour du traitement : tâche verte, données fausses.
- **Dépendances ajoutées « par prudence »** entre tâches indépendantes : on perd le parallélisme.
- **Run if et If/else confondus** : Run if lit un statut, If/else une valeur.
- **Retry policy sur un job continu** : impossible ; backoff exponentiel et *Task retry mode*.
- **Pipeline lancé par Run now qui « devrait » se relancer** : les retries n'existent que pour les runs par job, API ou continu.
- **Croire aux 3 retries par défaut** (phrase du module Microsoft Learn) : la doc produit dit **aucun** retry par défaut hors serverless et continu.
- **Notifications Teams dans les réglages d'un pipeline** : un pipeline n'envoie que des emails ; passer par le job.
- **PR créée dans Databricks** : elle se crée et se fusionne chez le provider.
- **PAT Azure DevOps dans le même tenant** : inutile, le jeton Entra ID suffit.
- **Tests d'intégration sur les tables de production** : catalogue ou schéma de test.
- **UAT confondue avec les tests de bout en bout** : l'UAT est faite par les métiers sur des critères métier.
- **Endpoint REST « deploy bundle »** : il n'existe pas ; API des ressources, ou CLI.
- **SP de la CI oublié dans le workspace** : la service connection Azure fonctionne, Databricks refuse.

## Lab guidé
**Durée** : environ 2 h. **Environnement** : abonnement Azure avec un **workspace Azure Databricks Premium** activé pour Unity Catalog et le serverless ; une organisation **Azure DevOps** gratuite dans le **même tenant Entra ID** ; sur le poste, Azure CLI (`az`), Databricks CLI et `jq`.
**Coût à surveiller** : quelques runs de jobs et un pipeline en **serverless** (quelques DBU), rien d'autre à créer côté Azure. Vérifier la consommation le lendemain dans **Cost Management** ou `system.billing.usage`. Tout supprimer en fin de lab.

### A. Git avec Azure DevOps (20 min)
1. Dans Azure DevOps, créer un projet `lab-dp750` et un dépôt `sales-pipeline` initialisé avec un README.
2. Dans Databricks : **Workspace** → ton dossier → **Create** → **Git folder**, URL `https://dev.azure.com/<org>/lab-dp750/_git/sales-pipeline`, provider **Azure DevOps Services**, sans token.
   👉 **Attendu** : le clone réussit grâce au jeton Entra ID. S'il échoue, lire l'erreur (cross-tenant, CAP) au lieu de saisir un PAT au hasard.
3. **Create Branch** `feature/orders` depuis `main`. Créer le notebook `ingest.py` :
```python
dbutils.widgets.text("catalog", "")
catalog = dbutils.widgets.get("catalog")
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog}.lab05")
(spark.range(1000).selectExpr("id AS order_id", "id % 50 AS customer_id",
                              "CAST(rand() * 100 AS DECIMAL(10,2)) AS amount")
      .write.mode("overwrite").saveAsTable(f"{catalog}.lab05.orders"))
```
4. **Commit & Push**, puis créer la **pull request** dans Azure DevOps et la fusionner.
5. Provoquer un conflit : dans Azure DevOps, modifier la ligne `mode("overwrite")` du fichier sur `main` ; dans Databricks, sur une nouvelle branche `feature/conflict` tirée de l'ancien `main`, modifier la même ligne, committer, puis **Merge** `main` dans la branche.
   👉 **Attendu** : liste des fichiers en conflit ; choisir **Take all incoming changes**, **Mark As Resolved**, **Continue Merge**.

### B. Pipeline de notebooks avec precedence constraints et erreurs (30 min)
6. Ajouter dans le Git folder le notebook `check.py` :
```python
import json
dbutils.widgets.text("catalog", ""); dbutils.widgets.text("fail", "false")
catalog, fail = dbutils.widgets.get("catalog"), dbutils.widgets.get("fail")
n = spark.table(f"{catalog}.lab05.orders").count()
if fail == "true" or n == 0:
    raise ValueError(f"Contrôle KO : {n} lignes")       # la tâche échoue
dbutils.notebook.exit(json.dumps({"rows": n}))          # la tâche réussit
```
   et deux notebooks d'une ligne : `cleanup.py` (`print("cleanup")`) et `alert.py` (`print("ALERTE")`).
7. Créer le job `lab05_job` (**Jobs & Pipelines → Create → Job**), compute **Serverless**, paramètres de job `catalog` = ton catalogue et `fail` = `false` :
   - `ingest` (notebook `ingest.py`) ;
   - `check` dépend de `ingest`, Run if **All succeeded** ; **Retries** = 1, intervalle 30 000 ms ;
   - `alert` dépend de `check`, Run if **At least one failed** ;
   - `cleanup` dépend de `check`, Run if **All done**.
8. **Run now**. 👉 **Attendu** : `check` vert, `alert` **Excluded**, `cleanup` vert.
9. **Run now with different parameters** : `fail` = `true`. 👉 **Attendu** : `check` échoue deux fois (retry), `alert` et `cleanup` tournent, le run est **Failed** ou *Succeeded with failures* selon les feuilles : lire le statut et l'expliquer.
10. Remplacer temporairement le `raise` par `dbutils.notebook.exit("FAILED")`, relancer avec `fail` = `true`. 👉 **Attendu** : `check` **Succeeded** : `exit` ne fait pas échouer une tâche. Remettre le `raise`.

### C. Alertes et planning (15 min)
11. Sur la tâche `check` : notification **Failure** vers ton email, cocher **Mute notifications until the last retry**. Si un admin a créé une destination **Teams**, l'ajouter aussi.
12. Ajouter un trigger **Scheduled** avancé `0 15 10 ? * MON-FRI`, fuseau **UTC**, puis le mettre en **Pause**.
   👉 **Attendu** : relancer l'étape 9 ; un seul email, après la dernière tentative.

### D. Tests et bundle avec le CLI (30 min)
13. Sur le poste : `databricks auth login --host https://adb-<id>.<n>.azuredatabricks.net`, puis `databricks bundle init default-python` (nom `lab05_bundle`), et ouvrir le projet.
14. Ajouter `src/lab05_bundle/transforms.py` (`def keep_positive(df): return df.filter("amount > 0")`) et un test `tests/test_transforms.py` qui vérifie la fonction sur 3 lignes avec `assertDataFrameEqual`.
15. `databricks bundle validate`, puis `databricks bundle plan`, puis `databricks bundle deploy -t dev`, puis `databricks bundle summary`.
   👉 **Attendu** : ressources préfixées `[dev <ton nom>]`, schedules en pause.
16. Lancer le job du template : `databricks bundle run -t dev <clé_du_job>` (clé lue dans `resources/*.yml`).

### E. Déployer un job par l'API REST (20 min)
17. Dans un shell bash avec `az login` fait :
```bash
HOST=https://adb-<id>.<n>.azuredatabricks.net
TOKEN=$(az account get-access-token --resource 2ff814a6-3304-4ab8-85cb-cd0e6f879c1d --query accessToken -o tsv)
H=(-H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json")
printf '# Databricks notebook source\nprint("deployed by REST")\n' > hello.py
curl -s "${H[@]}" -X POST $HOST/api/2.0/workspace/mkdirs -d '{"path":"/Shared/lab05"}'
curl -s "${H[@]}" -X POST $HOST/api/2.0/workspace/import -d "{\"path\":\"/Shared/lab05/hello\",
  \"format\":\"SOURCE\",\"language\":\"PYTHON\",\"overwrite\":true,\"content\":\"$(base64 -w0 hello.py)\"}"
cat > job.json <<'EOF'
{ "name": "lab05_rest_job",
  "tasks": [ { "task_key": "hello",
               "notebook_task": { "notebook_path": "/Shared/lab05/hello" } } ] }
EOF
JOB_ID=$(curl -s "${H[@]}" -X POST $HOST/api/2.2/jobs/create -d @job.json | jq -r .job_id)
RUN_ID=$(curl -s "${H[@]}" -X POST $HOST/api/2.2/jobs/run-now -d "{\"job_id\": $JOB_ID}" | jq -r .run_id)
curl -s "${H[@]}" "$HOST/api/2.2/jobs/runs/get?run_id=$RUN_ID" | jq '.status'
```
   👉 **Attendu** : le job apparaît dans l'UI et le run se termine en `TERMINATED` / `SUCCESS`. Si le workspace n'est pas activé pour le serverless, ajouter un `new_cluster` à la tâche.
18. Modifier `job.json` (nouveau nom `lab05_rest_job_v2`) et appliquer `POST /api/2.2/jobs/reset` avec `{"job_id": ..., "new_settings": <job.json>}`. 👉 **Attendu** : même `job_id`, nouveau nom.

### F. Nettoyage (5 min)
19. `databricks bundle destroy -t dev` dans le dossier du bundle.
20. Supprimer `lab05_job` et `lab05_rest_job_v2` (UI ou `databricks jobs delete <id>`), puis `databricks workspace delete /Shared/lab05 --recursive`.
21. `DROP SCHEMA <catalog>.lab05 CASCADE;` dans un notebook ou l'éditeur SQL.
22. Supprimer le Git folder, puis le projet Azure DevOps `lab-dp750` (Project settings → Delete).

## Questions d'entraînement

**Q1.** *(Objective: Create a data pipeline by using a notebook, including precedence constraints)* A job has three parallel notebook tasks that load staging tables. A fourth task must delete temporary files after the three loads finish, whether they succeeded or failed. How should the fourth task be configured?
- A. Depends on the three tasks with Run if = All succeeded
- B. Depends on the three tasks with Run if = All done
- C. No dependency, and a schedule five minutes after the job starts
- D. Depends on the three tasks with Run if = At least one failed
<details><summary>Réponse</summary>

**B.** *All done* lance la tâche quand tous les parents sont terminés, quel que soit leur statut : c'est l'équivalent de la precedence constraint « Completion » (ADF : Upon Completion).
- A : la tâche ne tournerait pas si un chargement échoue, alors que le nettoyage est obligatoire.
- C : sans dépendance, la tâche tourne en parallèle des chargements, et un délai fixe ne garantit rien.
- D : la tâche ne tournerait que si un chargement échoue, jamais après un run réussi.
</details>

**Q2.** *(Objective: Choose between notebook and Lakeflow Spark Declarative Pipelines)* A team must build a production pipeline that ingests JSON files incrementally, applies declarative quality rules, maintains an SCD type 2 dimension and shows lineage without extra tooling. Most team members write SQL. What should they use?
- A. A notebook with Structured Streaming and custom `MERGE` logic
- B. Lakeflow Spark Declarative Pipelines with streaming tables, expectations and AUTO CDC
- C. An Azure Data Factory Copy activity followed by a stored procedure
- D. A notebook that loops over files with `dbutils.fs.ls` and `INSERT INTO`
<details><summary>Réponse</summary>

**B.** SDP gère l'incrémental (streaming tables, Auto Loader), la qualité (expectations), le SCD 2 (AUTO CDC `STORED AS SCD TYPE 2`), l'ordre d'exécution et le lignage, en SQL.
- A : possible, mais tout est à coder (checkpoints, qualité, SCD) : plus de code et de maintenance pour une équipe SQL.
- C : ADF copie les fichiers, mais ni la qualité déclarative ni le SCD 2 ni le lignage ne sont fournis.
- D : ni incrémental fiable, ni qualité, ni idempotence.
</details>

**Q3.** *(Objective: Design and implement error handling in data pipelines, notebooks, and jobs)* A notebook task ends with the code below. When the validation fails, the job run still shows the task as Succeeded and downstream tasks run. What should the engineer change?
```python
try:
    validate_orders()
except Exception as e:
    dbutils.notebook.exit(f"FAILED: {e}")
```
- A. Replace `dbutils.notebook.exit(...)` with `raise` so that the exception fails the task
- B. Increase the task's retry count to 3
- C. Set the downstream tasks' Run if condition to None failed
- D. Add a timeout to the task
<details><summary>Réponse</summary>

**A.** `dbutils.notebook.exit()` termine le notebook normalement : la tâche est Succeeded, la chaîne n'est qu'une valeur de sortie. Pour échouer, il faut une exception (`raise`).
- B : une tâche qui « réussit » n'est jamais relancée.
- C : *None failed* se base aussi sur le statut, qui reste Succeeded.
- D : le notebook se termine vite ; un timeout ne change rien au statut.
</details>

**Q4.** *(Objective: Design task logic for Lakeflow Jobs)* A company uses Azure Data Factory to orchestrate on-premises copies. After the copies, ADF must start an existing multi-task Lakeflow Job that runs on serverless compute and pass it a processing date. What is the simplest option?
- A. An ADF Notebook activity for each notebook of the job, linked with Upon Success paths
- B. An ADF Azure Databricks Job activity that references the job ID and passes job parameters
- C. An ADF Web activity that calls `runs/submit` with the full job definition
- D. Recreate the job as an ADF pipeline of Databricks Python activities
<details><summary>Réponse</summary>

**B.** L'activité **Job** (type `DatabricksJob`) lance un Lakeflow Job existant par son `jobId`, avec des `jobParameters`, et tourne en serverless. Le DAG reste dans Databricks.
- A : on duplique le DAG dans ADF et on perd repair, Run if et la vue unique du job.
- C : `runs/submit` crée un run ponctuel non sauvegardé, sans retries de job ; on réécrit la définition dans ADF.
- D : même problème que A, en pire.
</details>

**Q5.** *(Objective: Configure automatic restarts for a job or a data pipeline)* A streaming job must run around the clock and recover from transient failures without operator action. The engineer tries to set `max_retries = -1` on the task. What should be configured instead?
- A. A scheduled trigger every minute with max concurrent runs = 1
- B. A continuous trigger: the job is retried automatically with exponential backoff, and Task retry mode can retry failed tasks within the run
- C. A file arrival trigger on the checkpoint folder
- D. A timeout of 24 hours so that the task restarts every day
<details><summary>Réponse</summary>

**B.** Le mode continu remplace l'ancienne recommandation « retries illimités + un seul run concurrent » ; les échecs sont gérés par backoff exponentiel, et le *Task retry mode* (`On failure` par défaut) relance les tâches dans le run.
- A : un planning n'est pas un run permanent, et le planificateur n'est pas fait pour la faible latence.
- C : le checkpoint n'est pas une source de données ; ce trigger n'a pas de sens ici.
- D : le timeout **arrête** le run ; il ne sert pas à redémarrer un stream.
</details>

**Q6.** *(Objective: Configure automatic restarts for a job or a data pipeline)* A triggered Lakeflow pipeline is started every night by an engineer who clicks Run now in the Lakeflow Pipelines Editor. Last night it failed on a cluster start error and was not retried. What should be done so that such errors are retried automatically?
- A. Set `pipelines.numUpdateRetryAttempts` to 10 and keep starting it from the editor
- B. Schedule the pipeline with a job pipeline task (or start it through the Pipelines API)
- C. Switch the pipeline to development mode
- D. Add an expectation with `ON VIOLATION FAIL UPDATE`
<details><summary>Réponse</summary>

**B.** Les updates lancés par un job ou par l'API (et tous les updates d'un pipeline continu) utilisent le comportement *automatic retry and restart*. Les runs ad hoc de l'éditeur désactivent les retries.
- A : ce paramètre ne s'applique pas aux runs ad hoc lancés depuis l'éditeur.
- C : le mode développement vise l'itération rapide, pas la résilience.
- D : une expectation contrôle les données ; elle fait échouer l'update, elle ne le relance pas.
</details>

**Q7.** *(Objective: Configure alerts for a job)* A task has three retries. The on-call team wants a single Microsoft Teams message when the task finally fails, not one per attempt. What should the engineer configure?
- A. A job-level Failure notification to an email address
- B. A task-level Failure notification to a Teams system destination, with Mute notifications until the last retry
- C. A Duration warning threshold on the job
- D. Four Teams system destinations on the Failure event
<details><summary>Réponse</summary>

**B.** Les notifications de tâche partent à chaque tentative, sauf avec *Mute notifications until the last retry* ; la destination Teams est une destination système créée par un admin.
- A : email et non Teams ; de plus, si les feuilles du job réussissent, le run peut être *Succeeded with failures* et la notification de job ne part pas.
- C : un seuil de durée prévient d'une lenteur, pas d'un échec.
- D : maximum 3 destinations système par type d'événement, et cela n'évite pas les messages à chaque retry.
</details>

**Q8.** *(Objective: Schedule a job)* Which Quartz cron expression runs a job at 10:15 AM on weekdays only?
- A. `0 15 10 * * ?`
- B. `0 15 10 ? * MON-FRI`
- C. `0 10 15 ? * 1-5`
- D. `15 10 * * 1-5`
<details><summary>Réponse</summary>

**B.** Quartz : secondes, minutes, heures, jour du mois, mois, jour de la semaine. `?` dans le jour du mois puisque le jour de la semaine est fixé à `MON-FRI`.
- A : tous les jours, week-end compris.
- C : heures et minutes inversées (15 h 10), et en Quartz `1-5` désigne dimanche à jeudi (1 = SUN).
- D : syntaxe cron Unix à 5 champs, sans les secondes : non valide en Quartz.
</details>

**Q9.** *(Objective: Apply version control best practices using Git)* Developers in tenant A cannot clone an Azure DevOps repository hosted in tenant B into Azure Databricks Git folders. The error says "Unable to parse credentials from Azure Active Directory account". What should they do?
- A. Switch the Git folder to SSH
- B. Add an Azure DevOps personal access token as their Git credential for Azure DevOps Services
- C. Add `dev.azure.com` to the Git URL allowlist
- D. Ask an admin to grant them CAN MANAGE on the Git folder
<details><summary>Réponse</summary>

**B.** Le jeton Entra ID automatique ne fonctionne que dans le même tenant ; en cross-tenant, il faut un PAT Azure DevOps.
- A : les Git folders ne supportent que HTTPS.
- C : `dev.azure.com` est déjà dans l'allowlist par défaut avec l'auth Entra, et l'erreur porte sur les credentials.
- D : une permission sur le Git folder ne règle pas l'authentification auprès d'Azure DevOps.
</details>

**Q10.** *(Objective: Manage branching, pull requests, and conflict resolution)* During a pull in a Git folder, a conflict appears on one notebook. The engineer knows the remote version is correct. What is the correct sequence?
- A. Abort, delete the Git folder and clone it again
- B. Take all incoming changes, Mark As Resolved, Continue Merge
- C. Keep all current changes, then Reset the branch
- D. Create a pull request in the workspace and merge it
<details><summary>Réponse</summary>

**B.** *Take all incoming changes* garde la version distante ; on marque le fichier résolu puis on termine l'opération par *Continue Merge*.
- A : marche, mais détruit le travail local non poussé ; c'est une solution brutale, pas la procédure.
- C : *Keep all current* garde la version locale, l'inverse du besoin ; Reset force le push et efface l'historique.
- D : les pull requests se créent chez le provider, pas dans Databricks.
</details>

**Q11.** *(Objective: Implement a testing strategy, including unit tests, integration tests, end-to-end tests, and UAT)* Finance managers must confirm that the new monthly revenue report matches the finance system within 1 % before go-live. Which test type is this, and where should it run?
- A. Unit test, run with pytest on every commit
- B. Integration test, run on production tables
- C. User acceptance testing, run by business stakeholders in a staging environment that mirrors production
- D. End-to-end test, run by the CI pipeline on synthetic data
<details><summary>Réponse</summary>

**C.** L'UAT vérifie les **exigences métier**, avec des critères définis par les parties prenantes, dans un staging proche de la prod.
- A : un test unitaire vérifie une fonction isolée, pas un résultat métier global.
- B : un test d'intégration ne tourne jamais sur la production, et il est technique.
- D : un E2E automatisé prouve que le pipeline tourne ; il ne remplace pas la validation des métiers.
</details>

**Q12.** *(Objective: Implement a testing strategy, including unit tests, integration tests, end-to-end tests, and UAT)* A CI pipeline runs 40 end-to-end tests on every commit and takes two hours; there are only five unit tests. Developers wait and failures are hard to diagnose. What is the best improvement?
- A. Add more end-to-end tests to increase coverage
- B. Move business logic into importable `.py` functions, add many pytest unit tests on synthetic data, and run end-to-end tests in the deployment pipeline or off-peak
- C. Remove all tests and rely on pipeline expectations in production
- D. Run the end-to-end tests against production tables to make them faster
<details><summary>Réponse</summary>

**B.** C'est la pyramide : beaucoup de tests unitaires rapides à la base, peu de tests de bout en bout, lancés au déploiement ou en heures creuses.
- A : on aggrave la lenteur et l'inversion de la pyramide.
- C : les expectations contrôlent les données, pas la logique du code.
- D : on ne teste jamais sur la production.
</details>

**Q13.** *(Objective: Deploy a bundle by using the Databricks CLI)* A release pipeline runs `databricks bundle deploy -t prod`. It hangs waiting for a confirmation, and after the agent was killed the next run fails because a deployment lock is held. Which options fix both issues?
- A. `--auto-approve` for the confirmation; `--force-lock` once it is confirmed that no other deployment is running
- B. `--var` for the confirmation; `bundle destroy` for the lock
- C. `--fail-on-active-runs` for both
- D. `bundle validate --strict` for both
<details><summary>Réponse</summary>

**A.** `--auto-approve` supprime la confirmation interactive en CI ; `--force-lock` lève un verrou orphelin, à n'utiliser que si aucun autre déploiement ne tourne.
- B : `--var` passe une variable ; `destroy` supprime toutes les ressources du target.
- C : cette option fait échouer le deploy si des runs sont actifs ; elle ne règle ni la confirmation ni le verrou.
- D : `validate` ne déploie rien et ne touche pas au verrou.
</details>

**Q14.** *(Objective: Deploy a bundle by using REST APIs)* An internal tool cannot install the Databricks CLI. It must align an existing job with a complete JSON definition stored in Git, removing settings that are no longer in the file. Which approach works?
- A. Get a Microsoft Entra ID token for resource `2ff814a6-3304-4ab8-85cb-cd0e6f879c1d`, then call `POST /api/2.2/jobs/reset` with `job_id` and `new_settings`
- B. Call `POST /api/2.2/jobs/update` with the JSON file as `new_settings`
- C. Call `POST /api/2.2/jobs/runs/submit` with the JSON file
- D. Call a `POST /api/2.0/bundles/deploy` endpoint with the bundle folder zipped
<details><summary>Réponse</summary>

**A.** `jobs/reset` remplace **toute** la définition du job ; l'appel s'authentifie avec un jeton Entra ID demandé pour la ressource Azure Databricks.
- B : `update` est partiel : les réglages retirés du fichier resteraient en place.
- C : `runs/submit` lance un run ponctuel, il ne modifie pas le job.
- D : aucun endpoint de ce type n'est documenté ; le CLI combine les API des ressources.
</details>

**Q15.** *(Objective: Deploy a bundle by using the Databricks CLI)* A team deploys bundles from Azure DevOps Pipelines and wants no secret stored anywhere. Which configuration is recommended?
- A. A PAT of the lead developer stored as a secret pipeline variable
- B. An Azure Resource Manager service connection using workload identity federation, the CLI run inside an `AzureCLI@2` task with `useGlobalConfig: true`, and the service principal added to the workspace
- C. A Databricks OAuth secret for the service principal in a variable group
- D. A managed identity on the Microsoft-hosted agent
<details><summary>Réponse</summary>

**B.** La fédération d'identité (OIDC) obtient des jetons sans secret ; le CLI s'authentifie par Azure CLI dans `AzureCLI@2`. Le SP doit être ajouté au workspace, sinon l'accès est refusé.
- A : un PAT personnel est un secret, lié à une personne, et à éviter en CI.
- C : fonctionne (OAuth M2M), mais c'est un secret à stocker et à faire tourner.
- D : la managed identity ne s'applique qu'aux agents **auto-hébergés**.
</details>

## Auto-test
- [ ] Je sais traduire « precedence constraint » en `depends_on` + Run if et donner l'équivalent ADF de chacune des conditions.
- [ ] Je sais choisir entre notebook et Lakeflow Spark Declarative Pipelines à partir d'un scénario, avec deux arguments.
- [ ] Je sais pourquoi `dbutils.notebook.exit()` ne fait pas échouer une tâche, et quand utiliser `dbutils.notebook.run()` ou `%run`.
- [ ] Je sais donner les défauts de retry d'une tâche classique, d'une tâche serverless, d'un job continu et d'un pipeline (par job et par Run now).
- [ ] Je sais configurer une notification Teams envoyée une seule fois après le dernier retry.
- [ ] Je sais écrire une expression Quartz pour les jours ouvrés et expliquer pourquoi choisir UTC.
- [ ] Je sais connecter un Git folder à Azure DevOps (même tenant, autre tenant) et résoudre un conflit.
- [ ] Je sais placer tests unitaires, d'intégration, de bout en bout et UAT dans la pyramide et dans la CI.
- [ ] Je sais écrire le pipeline Azure DevOps qui déploie un bundle avec la workload identity federation.
- [ ] Je sais déployer et mettre à jour un job par API REST avec un jeton Entra ID, et dire ce qu'on perd par rapport au bundle.

## Sources
- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/dp-750 — programme officiel, objectifs du domaine « Deploy and maintain »
- https://learn.microsoft.com/en-us/training/paths/azure-databricks-data-engineer-deploy-maintain-data-pipelines-workloads/ — parcours Microsoft Learn du domaine
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-pipelines/ — ordre des opérations, notebook vs SDP, logique des tâches, erreurs, precedence constraints
- https://learn.microsoft.com/en-us/training/modules/implement-lakeflow-jobs/ — création, triggers, planning, alertes, redémarrages
- https://learn.microsoft.com/en-us/training/modules/implement-development-lifecycle-processes-in-azure-databricks/ — Git, branches, tests, bundles, CLI
- https://learn.microsoft.com/en-us/azure/databricks/notebooks/notebook-workflows — Jobs, `dbutils.notebook.run()`, `%run`
- https://learn.microsoft.com/en-us/azure/databricks/jobs/configure-job — minimum d'un job, JSON pour l'API
- https://learn.microsoft.com/en-us/azure/databricks/jobs/advanced — max concurrent runs, queue 48 h, seuils
- https://learn.microsoft.com/en-us/azure/databricks/jobs/configure-task — retries, timeout, types de tâches
- https://learn.microsoft.com/en-us/azure/databricks/jobs/continuous — jobs continus, backoff exponentiel
- https://learn.microsoft.com/en-us/azure/databricks/ldp/updates — comportement des updates de pipeline, retries
- https://learn.microsoft.com/en-us/azure/databricks/ldp/properties — propriétés de retry et notifications des pipelines
- https://learn.microsoft.com/en-us/azure/databricks/repos/repos-setup — Git folders et Azure DevOps
- https://learn.microsoft.com/en-us/azure/databricks/repos/limits — limites des Git folders
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/ci-cd/ — CI/CD, bundles recommandés
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/ci-cd/azure-devops — exemple Azure DevOps
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/auth-with-azure-devops — service connections, `AzureCLI@2`
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/auth/aad-token-manual — jeton Entra ID pour l'API REST
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/workspace-deploy — déploiement depuis le workspace
- https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/resources — ressources de bundle = objets de l'API REST
- https://learn.microsoft.com/en-us/azure/data-factory/transform-data-databricks-job — activité ADF Job
- https://learn.microsoft.com/en-us/azure/data-factory/tutorial-pipeline-failure-error-handling — dependency conditions ADF
- https://docs.databricks.com/aws/en/release-notes/dev-tools/bundles — versions du CLI, moteur direct, retrait de Terraform
