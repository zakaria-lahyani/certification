# Variables et substitutions des bundles — Databricks DE Associate
> Fiche détaillée du sujet « Variables » de la mind map de [05 — CI/CD](../05-cicd.md). Section du guide officiel : **Section 5 — Implementing CI/CD**, objectif 2 (configuration par environnement avec les variables et overrides de targets des bundles).

## L'essentiel en 5 lignes
- **Principe :** une variable met dans le YAML ce qui change d'un environnement à l'autre ; le CLI la résout au moment du déploiement.
- Déclaration sous **`variables:`**, référence **`${var.<nom>}`** ; sans `default` ni autre source, le déploiement échoue.
- **`lookup`** : nom d'objet → ID au déploiement ; **`type: complex`** pour un objet ou une liste, jamais via `--var` ni `BUNDLE_VAR_`.
- Priorité : **`--var` > `BUNDLE_VAR_<nom>` > `variable-overrides.json` > variables du target > `default`** : le plus près du clavier gagne.
- Valeur différente à chaque run → **job parameters** ; variables et substitutions (`${bundle.target}`…) sont figées au `deploy`.

## Déclarer une variable
```yaml
variables:
  catalog:
    description: Catalog UC cible
    default: dev_catalog
  schema:
    description: Schéma cible
    default: ${workspace.current_user.short_name}   # une substitution est permise
  db_password:
    description: Pas de default → valeur obligatoire (BUNDLE_VAR_db_password en CI)
    sensitive: true
```

| Clé | Rôle |
|---|---|
| `description` | Texte libre |
| `default` | Valeur par défaut (n'importe quel type si `complex`) |
| `lookup` | Résolution nom → ID (voir plus bas) |
| `type` | Seule valeur valide : **`complex`** ; sinon la variable est une **chaîne** |
| `sensitive` | Valeur masquée dans `bundle validate -o json` (CLI récent) ; les variables utilisées comme valeurs de secret sont sensibles par défaut |

- **Pas de `default` et aucune autre source** → le déploiement échoue avec une erreur du type « no value assigned to required variable ».
- Les variables se déclarent au **top-level** (dans `databricks.yml` ou un fichier inclus). Un target ne fait que leur **donner une valeur**.
- Les valeurs simples sont des **chaînes** : écrire `default: "100"` plutôt que `100` pour éviter les surprises.

## Référencer une variable
```yaml
resources:
  jobs:
    sales_job:
      name: sales-job-${bundle.target}
      parameters:
        - name: catalog
          default: ${var.catalog}
      tasks:
        - task_key: ingest
          notebook_task:
            notebook_path: ../src/ingest.py
            base_parameters:
              schema: ${var.schema}
```
- Syntaxe : **`${var.<nom>}`**, n'importe où dans une valeur YAML (seule ou dans une chaîne : `sales_${var.schema}`).
- Une variable n'est **pas** visible par le code Python ou SQL : on la transmet via un **paramètre de job**, un `base_parameters`, une conf de pipeline (`configuration:`), etc.

## Résoudre un nom en ID avec `lookup`
```yaml
variables:
  warehouse_id:
    description: ID du warehouse "Shared SQL"
    lookup:
      warehouse: "Shared SQL"
  policy_id:
    lookup:
      cluster_policy: "Job Compute Policy"

resources:
  jobs:
    report_job:
      tasks:
        - task_key: report
          sql_task:
            warehouse_id: ${var.warehouse_id}
            file:
              path: ../src/report.sql
```

- **Types de lookup** : `alert`, `cluster`, `cluster_policy`, `dashboard`, `instance_pool`, `job`, `metastore`, `notification_destination`, `pipeline`, `query`, `service_principal`, `warehouse`.
- Résolu **au déploiement**, dans le workspace du target courant : le même nom donne un ID différent en dev et en prod. C'est **le** moyen d'éviter de coder des IDs en dur.
- **Erreur** si aucun objet ne porte ce nom, **ou** si plusieurs objets portent ce nom.
- Un target peut redéfinir le lookup (ex. un autre nom de warehouse en prod) :

```yaml
targets:
  prod:
    variables:
      warehouse_id:
        lookup:
          warehouse: "Prod SQL"
```

## Variables complexes (`type: complex`)
```yaml
variables:
  job_cluster:
    description: Définition du job cluster
    type: complex
    default:
      spark_version: 15.4.x-scala2.12
      node_type_id: i3.xlarge
      num_workers: 2
      spark_conf:
        spark.speculation: true

resources:
  jobs:
    sales_job:
      job_clusters:
        - job_cluster_key: main
          new_cluster: ${var.job_cluster}
```

- Pour une **map** (définition de cluster, tags) ou une **liste** (emails de notification, librairies).
- **`type` doit être déclaré** : la validation échoue si `type: complex` a un `default` scalaire, et une valeur complexe sans `type: complex` est refusée.
- **Où lui donner une valeur** : `default`, `targets.<t>.variables`, ou `variable-overrides.json` (objet JSON).
- **Pas par `--var`** et **pas par `BUNDLE_VAR_`** : le CLI refuse avec `setting variables of complex type via --var flag is not supported` ou `setting via environment variables (...) is not supported for complex variable` (source : code du CLI, `root.go` et `set_variables.go`). Image : un objet ne tient pas sur une ligne de commande.

```yaml
targets:
  prod:
    variables:
      job_cluster:                  # objet complet
        spark_version: 15.4.x-scala2.12
        node_type_id: i3.2xlarge
        num_workers: 8
```

## Sources de valeurs et priorité
Le CLI s'arrête à la **première** source trouvée, dans cet ordre :

| # | Source | Exemple | Complex ? |
|---|---|---|---|
| 1 | Option **`--var`** | `databricks bundle deploy -t prod --var="catalog=hotfix"` | Non |
| 2 | Variable d'environnement **`BUNDLE_VAR_<nom>`** | `export BUNDLE_VAR_catalog=hotfix` | Non |
| 3 | Fichier **`.databricks/bundle/<target>/variable-overrides.json`** | `{"catalog": "hotfix"}` | Oui |
| 4 | **`variables:` sous le target** | `targets.prod.variables.catalog: prod_catalog` | Oui |
| 5 | **`default`** de la variable | `variables.catalog.default: dev_catalog` | Oui |

À retenir : **le plus près du clavier gagne** (ce qu'on tape > ce que la CI exporte > le fichier local > le YAML du target > le default).

### `--var`
```bash
databricks bundle validate -t prod --var="catalog=hotfix_cat"
databricks bundle deploy   -t prod --var="catalog=hotfix_cat,schema=sales"
databricks bundle deploy   -t prod --var="catalog=hotfix_cat" --var="schema=sales"
```
- Option globale des commandes `bundle` (`--var strings`).
- La doc conseille d'utiliser **la même approche au déploiement et au run** : si on a passé `--var` à `deploy`, le repasser à `bundle run` (le run relit la config du bundle).

### `BUNDLE_VAR_<nom>`
```bash
export BUNDLE_VAR_catalog=hotfix_cat           # bash
```
```powershell
$env:BUNDLE_VAR_catalog = "hotfix_cat"         # PowerShell
```
- Le **mode CI** classique : la plateforme CI injecte la valeur depuis son coffre de secrets (`BUNDLE_VAR_db_password: ${{ secrets.DB_PASSWORD }}`). Voir [06 — Sécurité et CI](06-securite-ci.md).
- Le suffixe est le **nom exact** de la variable déclarée.

### `variable-overrides.json`
```json
{
  "catalog": "hotfix_cat",
  "job_cluster": {
    "spark_version": "15.4.x-scala2.12",
    "node_type_id": "i3.xlarge",
    "num_workers": 4
  }
}
```
- Chemin : **`.databricks/bundle/<target>/variable-overrides.json`**, un fichier **par target**.
- Le type doit correspondre : valeur complexe pour une variable complexe, et inversement (sinon erreur).
- Dossier `.databricks/` à mettre dans `.gitignore` : c'est une surcharge **locale**.

### Valeur de target et `default`
```yaml
variables:
  catalog:
    default: dev_catalog
targets:
  dev:
    default: true          # pas de surcharge → dev_catalog
  prod:
    variables:
      catalog: prod_catalog
```

## Substitutions prédéfinies

| Famille | Substitution | Valeur |
|---|---|---|
| Bundle | `${bundle.name}` | Nom du bundle |
| | `${bundle.target}` | Nom du target courant (remplace `${bundle.environment}`) |
| | `${bundle.git.branch}`, `${bundle.git.origin_url}` | Infos Git détectées |
| Workspace | `${workspace.host}` | URL du workspace |
| | `${workspace.root_path}`, `${workspace.file_path}` | Chemins de déploiement |
| Utilisateur courant | `${workspace.current_user.userName}` | Email (ou application ID d'un SP) |
| | `${workspace.current_user.short_name}` | Nom court (utilisé dans le préfixe `[dev …]`) |
| | `${workspace.current_user.domain_friendly_name}` | Nom « lisible » |
| Ressources | `${resources.jobs.<clé>.id}` | ID du job déployé |
| | `${resources.pipelines.<clé>.id}` / `.name` | ID ou nom du pipeline |
| | `${resources.schemas.<clé>.name}` | Champ d'une autre ressource |
| Variables | `${var.<nom>}` | Variable custom |

- Exemples d'usage : `name: sales-job-${bundle.target}`, `schema: dev_${workspace.current_user.short_name}`, `pipeline_id: ${resources.pipelines.sales_pipeline.id}`.
- Vérifier toutes les valeurs résolues : **`databricks bundle validate -t <t> -o json`**.

## Résolution au déploiement, pas au run
- « **Bundle variables are deployment-time variables.** » La valeur est **figée dans la ressource déployée** au moment du `deploy`.
- Changer une variable sans redéployer n'a aucun effet sur le job déjà en place.
- Une valeur qui doit changer **à chaque exécution** (date de traitement, mode full refresh…) → **job parameter** :
  - défini dans le YAML avec un default qui peut venir d'une variable (`default: ${var.catalog}`) ;
  - surchargé au lancement : `databricks bundle run -t prod sales_job --params catalog=adhoc` ou **Run now with different parameters** dans l'UI.
- À ne pas confondre avec les **dynamic value references** des jobs (`{{job.id}}`, `{{job.start_time.iso_date}}`, `{{tasks.<t>.values.<k>}}`) : syntaxe `{{…}}`, résolues **au run** par Lakeflow Jobs, pas par le CLI.

| | Variable de bundle `${var.x}` | Substitution `${bundle.target}` | Job parameter | Dynamic value reference `{{job.id}}` |
|---|---|---|---|---|
| Résolue par | CLI | CLI | Lakeflow Jobs | Lakeflow Jobs |
| Quand | Deploy | Deploy | Run | Run |
| Change à chaque run ? | Non | Non | Oui | Oui |
| Lue dans le code | Via paramètre | Via paramètre | `dbutils.widgets.get` | Via paramètre |

## Tableaux de comparaison / de décision

| Besoin | Mécanisme |
|---|---|
| Catalog différent par environnement | `targets.<t>.variables.catalog` |
| Hotfix ponctuel en CI sans toucher au YAML | `--var="catalog=…"` |
| Secret ou valeur venant du coffre de la CI | `BUNDLE_VAR_<nom>` |
| ID de warehouse différent par workspace | `lookup: warehouse: "<nom>"` |
| Définition de cluster plus grosse en prod | Variable `type: complex` surchargée dans le target |
| Surcharge locale sans commit | `variable-overrides.json` |
| Valeur différente à chaque run | Job parameter |
| Nom de ressource suffixé par l'environnement | `${bundle.target}` |

## Pièges d'examen
- `BUNDLE_VAR_x` **et** `--var="x=…"` en même temps : **`--var` gagne**.
- `BUNDLE_VAR_x` et valeur dans le target : **l'environnement gagne** sur le target.
- Passer une variable `complex` par `--var` ou `BUNDLE_VAR_` : non supporté → target, `variable-overrides.json` ou `default`.
- Donner un `default` scalaire à une variable `type: complex` : la validation échoue.
- Croire que `type` accepte `string`, `int`, `map`… : seule valeur valide, **`complex`**.
- Écrire `${warehouse.<nom>.id}` ou lire un ID avec `dbutils.secrets.get` dans le YAML : la bonne réponse est **`lookup`**.
- Un lookup qui échoue : nom inexistant **ou** ambigu (plusieurs objets du même nom).
- Croire qu'une variable de bundle change au run : elle est figée au déploiement → job parameters.
- Oublier qu'une variable **sans default** est obligatoire : le deploy échoue si personne ne la fournit.
- Utiliser `${bundle.environment}` : ancien nom, remplacé par `${bundle.target}`.
- Commiter `.databricks/` : `variable-overrides.json` est local.

## Questions flash
1. Quelle syntaxe pour référencer la variable `catalog` ?
<details><summary>Réponse</summary>

`${var.catalog}`.
</details>

2. Donne l'ordre de priorité complet des valeurs.
<details><summary>Réponse</summary>

`--var` > `BUNDLE_VAR_<nom>` > `.databricks/bundle/<target>/variable-overrides.json` > `variables` du target > `default`.
</details>

3. Quelle est la seule valeur valide de `type` ?
<details><summary>Réponse</summary>

`complex`. Sans `type`, la variable est une chaîne.
</details>

4. Comment fournir une variable complexe différente en prod ?
<details><summary>Réponse</summary>

Objet complet sous `targets.prod.variables.<nom>`, ou dans `.databricks/bundle/prod/variable-overrides.json`. Pas par `--var` ni `BUNDLE_VAR_`.
</details>

5. Que fait `lookup: cluster_policy: "Job Policy"` ?
<details><summary>Réponse</summary>

Au déploiement, le CLI cherche la cluster policy nommée « Job Policy » dans le workspace du target et met son ID dans la variable ; erreur si elle n'existe pas ou si le nom est ambigu.
</details>

6. Une variable sans `default` n'est fournie nulle part. Que se passe-t-il ?
<details><summary>Réponse</summary>

Le `validate` / `deploy` échoue : variable obligatoire sans valeur.
</details>

7. Quelle substitution donne le nom du target courant ?
<details><summary>Réponse</summary>

`${bundle.target}`.
</details>

8. Comment vérifier les valeurs effectivement résolues pour la prod ?
<details><summary>Réponse</summary>

`databricks bundle validate -t prod -o json`.
</details>

9. Variable de bundle ou job parameter pour une date de traitement différente à chaque exécution ?
<details><summary>Réponse</summary>

Job parameter (résolu au run) ; une variable de bundle est figée au déploiement.
</details>

10. Où se trouve le fichier d'overrides de variables pour le target `dev` ?
<details><summary>Réponse</summary>

`.databricks/bundle/dev/variable-overrides.json`.
</details>

## Sources
- https://docs.databricks.com/aws/en/dev-tools/bundles/variables — déclaration, `${var.x}`, sources de valeurs et priorité, `variable-overrides.json`, `type: complex`, `lookup` et ses types, substitutions, « deployment-time variables »
- https://docs.databricks.com/aws/en/dev-tools/bundles/reference — clés d'une variable (`default`, `description`, `lookup`, `sensitive`, `type`)
- https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands — option globale `--var`, `bundle run --params`
- https://github.com/databricks/cli/blob/main/bundle/config/root.go — refus des variables complexes via `--var`
- https://github.com/databricks/cli/blob/main/bundle/config/mutator/set_variables.go — refus des variables complexes via `BUNDLE_VAR_`, contrôle de type du fichier d'overrides
