# Dépendances et conflits de bibliothèques — Databricks DE Professional
> Fiche détaillée du sujet « Dependances » de la mind map de [01 — Code Python & SQL](../01-code-python-sql.md). Section(s) du guide officiel : **Section 1 — Developing Code for Data Processing using Python and SQL**, objectifs « Apply troubleshooting techniques to dependency conflicts and installation failures for external libraries (PyPI, local wheels, source archives) across serverless, pipeline, and bundle-deployed environments » et « Choose appropriate compute and configuration for environments and dependencies ».

## L'essentiel en 5 lignes
- Serverless = **pas d'init scripts, pas de bibliothèques compute-scoped, pas de Maven, pas de JAR dans les notebooks** : tout passe par l'**environnement** (panneau Environment du notebook, `environments` d'un job, `environment` d'un pipeline, clause `ENVIRONMENT` d'une UC UDF).
- Tâches **Python script, Python wheel et dbt** en serverless : `environment_key` **obligatoire** ; tâche notebook serverless : environnement **du notebook**, *task libraries* non supportées.
- **Environment version** : non fixée = dernière version à la création du job, puis figée pour ce job ; `runs/submit` prend la dernière à chaque run. Databricks recommande de la **fixer explicitement**.
- Serverless ne garantit **ni `x86_64` ni `aarch64`** (peut changer entre runs) : wheels pur Python, ou les deux variantes avec marqueur `platform_machine` ; une sdist avec extension C est un risque d'échec de build.
- **Ne jamais installer PySpark** (ni une lib qui le tire) ; l'environnement est **mis en cache** : incrémenter la version d'un package modifié ; *Reset to defaults* vide le cache (une nouvelle session ne le fait pas).

## Où déclarer une dépendance
| Contexte | Où | Remarques Pro |
|---|---|---|
| Notebook serverless | Panneau **Environment** (Apply = installe + redémarre Python) ou `%pip install` + `dbutils.library.restartPython()` | Environnement mis en cache, réutilisé à la réouverture |
| Notebook dans un Git folder / bundle (Shared Serverless) | `pyproject.toml` à la racine du projet, `[tool.databricks.environment]` | L'environnement du projet remplace celui du notebook |
| Tâche notebook serverless | Environnement **du notebook** | `libraries:` de tâche **non supporté** |
| Tâche script / wheel / dbt serverless | `environments[]` du job + `environment_key` | `spec.environment_version`, `spec.dependencies` |
| Tâche JAR serverless | Environnement : YAML de base, version, chemins des JAR | Pas de *workspace base environment* pour JAR |
| Pipeline serverless | `environment: dependencies:` de la ressource pipeline | Ex. `dist/*.whl`, `--editable ${workspace.file_path}` |
| Classic compute (cluster / tâche) | Bibliothèques de cluster ou `libraries` de tâche : `whl`, `pypi`, `maven`, `jar`, `requirements` | Init scripts possibles |
| UC Python UDF | `ENVIRONMENT (dependencies = '[...]', environment_version = '...')` | Isolée par fonction (voir [03 — UDF](03-udf.md)) |

### Format des `dependencies` serverless
Tout ce qui est valide dans un `requirements.txt` :
```yaml
environments:
  - environment_key: default
    spec:
      environment_version: "4"
      dependencies:
        - pandas==2.2.2                                    # PyPI épinglé
        - -r /Workspace/Shared/sales_etl/requirements.txt  # fichier requirements (jobs)
        - /Volumes/main/libs/wheels/sales_etl-0.3.1-py3-none-any.whl
        - /Workspace/Shared/helper_utils                   # dossier avec pyproject.toml
        - --extra-index-url https://pkgs.example.com/simple
        - ../dist/*.whl                                    # artefact construit par le bundle
```
- Chemins workspace **absolus** commençant par `/Workspace/` ; volumes `/Volumes/<catalog>/<schema>/<volume>/<path>.whl`.
- Les autres utilisateurs (ou le `run_as`) doivent pouvoir **lire** le chemin.

### Notebook : `%pip` ou panneau Environment ?
| Critère | `%pip install` dans une cellule | Panneau Environment (*Apply*) |
|---|---|---|
| Portée | Session Python du notebook | Environnement du notebook (persisté avec lui) |
| Reproductibilité en job | Réinstallé à chaque run, ordre des cellules important | Réutilisé par la tâche notebook (environnement du notebook) |
| Redémarrage | `dbutils.library.restartPython()` après installation | Automatique (redémarre le process Python) |
| Lisibilité | Dépendances dispersées dans le code | Liste centralisée, onglet *Installed*, pip logs |
```python
%pip install "great-expectations==1.2.4" --quiet
dbutils.library.restartPython()      # recharge l'interpréteur ; variables Python perdues
```
- En **classic compute**, `%pip` installe une bibliothèque **notebook-scoped** (n'affecte pas les autres notebooks du cluster) ; une bibliothèque de cluster est visible de tous.

### Projet avec `pyproject.toml` (environnement de projet)
```toml
[project]
name = "sales_etl"
version = "0.3.2"
dependencies = ["requests>=2.31", "phonenumbers==8.13.40"]

[tool.databricks.environment]
environment_version = "4"      # fige la version pour le projet (à adapter)
```
- Dans un Git folder ou un bundle en *Shared Serverless*, notebooks et fichiers du projet utilisent l'environnement défini par ce `pyproject.toml` à la racine.

### Bibliothèques sur classic compute (bundle)
```yaml
libraries:
  - whl: ../dist/*.whl                                   # construit par artifacts
  - whl: /Volumes/main/libs/wheels/common-1.2.0-py3-none-any.whl
  - pypi: { package: "numpy==1.26.4", repo: "https://pypi.org/simple/" }
  - maven: { coordinates: "com.example:connector_2.13:1.0.0", exclusions: ["org.slf4j:*"] }
  - requirements: /Workspace/${workspace.file_path}/requirements.txt
  - jar: /Volumes/main/libs/jars/udfs-1.0.jar
```
- DBFS : installation depuis DBFS possible jusqu'au **DBR 14.3 LTS** ; bibliothèques à la **racine DBFS dépréciées et désactivées par défaut dès DBR 15.1**. Utiliser volumes UC, fichiers workspace ou dépôt de packages.

## environment version figee
### Règles
| Cas | Version utilisée |
|---|---|
| Job sans `environment_version` | Dernière version disponible **à la création du job**, conservée ensuite |
| `runs/submit`, `dbutils.notebook.run()` | Dernière version disponible **au démarrage de chaque run** |
| `environments[].spec.environment_version` | Version fixée (recommandé) |
| Projet (`pyproject.toml`) | `[tool.databricks.environment] environment_version = "..."` |
| Notebook | Sélection dans le panneau Environment |
- Une *environment version* fixe la version de Python et des bibliothèques préinstallées (pandas, numpy…) et les fonctionnalités disponibles (ex. `transformWithState` exige ≥ 4, `df.cache()` en preview ≥ 5, `SECRETS` des UC UDF ≥ 6).
- **Base environments** : *Standard* (défaut), *ML* (bibliothèques DBR ML), *AI* (avec GPU), *More* (versions précédentes + **Custom** = YAML exporté), *Workspace environments* (définis par un admin). Sélecteur de base environment pour les jobs : Beta.
- Exporter un environnement : menu *Export environment* → YAML réutilisable via *Custom* ; option *Include in source file exports* (format **PEP 723** dans les sources exportées).

### Pourquoi la figer
- Reproductibilité : un job créé il y a un an et un job créé aujourd'hui n'ont pas forcément la même version.
- Conflits : une bibliothèque épinglée (`numpy==1.x`) peut être incompatible avec la version préinstallée de la nouvelle environment version → figer, ou ré-épingler une version compatible.

## wheel dans Volume
- Pour partager une wheel entre jobs, pipelines et équipes : la **construire en CI** puis la publier dans un **volume UC** (`/Volumes/...`) ou un **index privé** (`--index-url`).
- Gouvernance : `READ VOLUME` sur le volume pour qui installe (créateur d'une UC UDF : `READ VOLUME` requis ; appelants avec `environment_version` ≥ 6 : seulement `EXECUTE`).
- Dans un bundle, préférer `artifacts` (build + upload automatique dans `artifact_path`) ; une wheel référencée par un **chemin local du poste** sans `artifacts` ni `sync.include` n'est **jamais uploadée**.
- Cache : changer le contenu sans changer la version → l'ancien code continue de tourner. **Incrémenter la version** (ou `dynamic_version`).

```bash
# CI : construire et publier une wheel versionnée dans un volume
uv build --wheel
databricks fs cp dist/sales_etl-0.3.2-py3-none-any.whl \
  dbfs:/Volumes/main/libs/wheels/ --overwrite
```

### Dépôts privés et réseau
- Les dépendances sont résolues **avant** l'exécution du code : une cellule ne peut pas changer leur source.
- Variables d'environnement compute-scoped **non supportées** en serverless → un proxy défini au runtime **n'a aucun effet** sur l'installation.
- Solution : `--index-url` / `--extra-index-url` dans la spec, ou **dépôts par défaut** configurés par un workspace admin.

## eviter sdist natif
| Artefact | Contenu | Risque en serverless |
|---|---|---|
| Wheel pur Python (`py3-none-any`) | Code Python seul | Aucun lié à l'architecture |
| Wheel native (`cp311-...-manylinux_x86_64`) | Binaire compilé | Échec si le run tombe sur `aarch64` |
| Source archive (`.tar.gz`, sdist) | Sources à compiler à l'installation | *Failed building wheel* (compilateur, headers absents), lenteur |
- Remède : construire **en CI** des wheels pour `x86_64` **et** `aarch64`, et les déclarer avec un marqueur :
```text
/Volumes/main/libs/wheels/fastlib-1.0-cp311-cp311-manylinux_2_28_x86_64.whl ; platform_machine == "x86_64"
/Volumes/main/libs/wheels/fastlib-1.0-cp311-cp311-manylinux_2_28_aarch64.whl ; platform_machine == "aarch64"
```
- Même règle pour les UC Python UDF : packages à extensions natives = variantes `aarch64` **et** `x86_64`.

## jamais PySpark
- Installer `pyspark` (ou une bibliothèque qui le déclare en dépendance, ex. certaines libs de tests ou `databricks-connect`) **arrête la session** avec une erreur.
- Remède : retirer la bibliothèque **puis *Reset to defaults*** (flèche à côté d'*Apply*) : vide le cache et réinstalle ce qui est listé. Ouvrir une nouvelle session **ne vide pas** tout le cache.
- En développement local : `pyspark` **ou** `databricks-connect`, jamais les deux (mutuellement exclusifs).

## Diagnostic d'un échec d'installation
| Symptôme | Cause probable | Correction |
|---|---|---|
| `ModuleNotFoundError` dans une tâche wheel serverless | Pas d'`environment_key`, wheel absente des `dependencies`, `package_name` ≠ package | Déclarer l'environnement, vérifier `package_name` / `entry_point` |
| Déploiement refusé « libraries non supportées » sur tâche serverless | `libraries:` au lieu d'`environments` | `environments` + `environment_key` |
| *Failed building wheel* sur `.tar.gz` | sdist avec extension C | Wheel construite en CI, publiée dans un volume |
| Échec intermittent d'une lib native | Architecture CPU variable | Wheel pur Python ou x86_64 + aarch64 |
| Session cassée après `%pip install` | La lib tire PySpark | Retirer + *Reset to defaults* |
| `ImportError` / incompatibilité numpy / pandas | Version épinglée incompatible avec l'environment version | Épingler une version compatible ou changer d'environment version |
| Ancienne version du package exécutée | Cache d'environnement | Incrémenter la version |
| Timeout vers PyPI | Pas d'accès Internet / politique réseau | `--index-url` privé ou dépôt par défaut admin |
| Wheel introuvable au run | Chemin local du poste non uploadé, ou relatif mal écrit | `artifacts` / chemin `/Volumes/...` absolu |
| `Forbidden` à l'export d'environnement | Pas de droit d'écriture sur la cible | Choisir un dossier / volume accessible en écriture |
| JAR / Maven dans un notebook serverless | Non supporté | Tâche JAR ou classic compute |
| Lib en racine DBFS ignorée | Désactivée par défaut dès DBR 15.1 | Volumes UC ou fichiers workspace |
| Init script ignoré / refusé | Pas d'init scripts en serverless | Environnement serverless |
| Pipeline qui garde une ancienne dépendance en dev | Dépendances **mises en cache pendant le développement** du pipeline | Déclarer dans `environment` du pipeline.yml, incrémenter la version |

### Cas guidé : wheel qui marche en local mais pas en job serverless
1. Le job échoue avec `ModuleNotFoundError: sales_etl`.
2. Vérifier la tâche : `python_wheel_task` **sans** `environment_key` → la wheel n'est installée nulle part. Ajouter `environments` + `environment_key`.
3. Nouveau run : `ImportError` sur une extension `.so` → wheel native `x86_64` seulement ; le run est tombé sur `aarch64`. Construire aussi la variante `aarch64` (ou retirer la dépendance native).
4. Nouveau run : succès, mais le correctif du code n'apparaît pas → même numéro de version, environnement en cache. Passer en `0.3.3` (ou `dynamic_version: true`).
5. Figer `environment_version` pour que le prochain déploiement ne change pas les bibliothèques préinstallées.

### Méthode de diagnostic
1. **Où** l'installation a-t-elle lieu ? (notebook, tâche, pipeline, UDF, classic) → le bon mécanisme de déclaration.
2. **Quoi** ? (PyPI, wheel locale, sdist, JAR) → architecture, compilation, PySpark.
3. **Quelle version** de l'environnement ? → conflits avec les libs préinstallées.
4. **Logs** : onglet *Installed* et **pip logs** du panneau Environment ; sortie de la tâche pour un job ; event log pour un pipeline.

## Tableaux de comparaison / de décision
| Besoin | Mécanisme |
|---|---|
| Lib PyPI pour un notebook interactif serverless | Panneau Environment ou `%pip` |
| Même environnement pour toutes les tâches wheel d'un job | `environments` partagé par `environment_key` |
| Code maison partagé par 10 jobs | Wheel versionnée dans un volume UC |
| Lib native utilisée en serverless | Wheels x86_64 + aarch64 avec `platform_machine` |
| Installer un driver JDBC JAR dans un notebook | Classic compute (ou tâche JAR) |
| Configurer un proxy pour pip | Impossible au runtime : `--index-url` / dépôt admin |
| Garantir que le job ne change pas de libs préinstallées | Fixer `environment_version` |
| Lib Python dans une fonction SQL appelée par des analystes | UC Python UDF + `ENVIRONMENT` |

## Pièges d'examen
- Init script pour installer une lib en serverless : n'existe pas.
- `libraries:` sur une tâche notebook ou wheel serverless : task libraries non supportées (notebook) / `environment_key` requis (wheel, script, dbt).
- Penser que la nouvelle session vide le cache après une lib cassée : il faut *Reset to defaults*.
- Laisser l'environment version implicite et s'étonner d'un comportement différent entre deux jobs créés à des dates différentes.
- Réutiliser le même numéro de version après avoir modifié la wheel : le cache sert l'ancienne.
- Installer une sdist native (`.tar.gz`) en production : préférer une wheel construite en CI.
- Supposer une architecture x86 en serverless.
- Définir `HTTP_PROXY` dans le code pour que pip passe : sans effet.
- Bibliothèque à la racine DBFS sur DBR ≥ 15.1 : désactivé par défaut.

## Questions flash
1. Quels types de tâches serverless exigent un `environment_key` ?
<details><summary>Réponse</summary>

Python script, Python wheel et dbt. Les tâches notebook utilisent l'environnement du notebook.
</details>

2. Un job n'a pas d'`environment_version`. Laquelle utilise-t-il ?
<details><summary>Réponse</summary>

La dernière disponible à la création du job, conservée pour les runs suivants. Un `runs/submit` prend la dernière à chaque run.
</details>

3. Une wheel native échoue sur un run serverless sur trois. Pourquoi et que faire ?
<details><summary>Réponse</summary>

Serverless ne garantit pas l'architecture CPU. Fournir une wheel pur Python, ou les variantes `x86_64` et `aarch64` avec le marqueur `platform_machine`.
</details>

4. Après un `%pip install`, la session serverless est inutilisable. Cause et remède ?
<details><summary>Réponse</summary>

La bibliothèque a installé PySpark. La retirer puis *Reset to defaults*, qui vide le cache d'environnement.
</details>

5. Le job exécute encore l'ancien code de votre package. Pourquoi ?
<details><summary>Réponse</summary>

L'environnement est mis en cache. Incrémenter le numéro de version du package (ou `dynamic_version: true` dans le bundle).
</details>

6. Comment installer depuis un dépôt privé en serverless ?
<details><summary>Réponse</summary>

`--index-url` / `--extra-index-url` dans les dépendances, ou dépôt par défaut configuré par un admin. Un proxy défini au runtime n'a pas d'effet.
</details>

7. Une archive `.tar.gz` échoue avec *Failed building wheel*. Correction ?
<details><summary>Réponse</summary>

Construire la wheel en CI (avec les outils de compilation) et la publier dans un volume UC ou un index privé, puis référencer la wheel.
</details>

8. Depuis quelle version DBR les bibliothèques à la racine DBFS sont-elles désactivées par défaut ?
<details><summary>Réponse</summary>

DBR 15.1. Installation depuis DBFS possible jusqu'à DBR 14.3 LTS.
</details>

9. Comment déclarer les dépendances d'un pipeline serverless dans un bundle ?
<details><summary>Réponse</summary>

`environment: dependencies:` dans la ressource pipeline, par exemple `- dist/*.whl` ou `- --editable ${workspace.file_path}`.
</details>

10. Un notebook serverless a besoin d'un JAR Maven. Que faire ?
<details><summary>Réponse</summary>

Pas possible dans un notebook serverless (ni JAR, ni Maven). Utiliser une tâche JAR ou un classic compute.
</details>

## Sources
- https://docs.databricks.com/aws/en/compute/serverless/dependencies — panneau Environment, environment version, formats de dépendances, cache, base environments, PySpark, architecture CPU, Reset to defaults, dépôts privés
- https://docs.databricks.com/aws/en/compute/serverless/limitations — init scripts, JAR, Maven, bibliothèques compute-scoped, DBFS
- https://docs.databricks.com/aws/en/dev-tools/bundles/library-dependencies — types de bibliothèques dans un bundle, DBFS 14.3 / 15.1, cache des dépendances de pipeline
- https://docs.databricks.com/aws/en/dev-tools/bundles/resource-examples — `environment_key` requis pour script / wheel / dbt, `environment` de pipeline
- https://docs.databricks.com/aws/en/dev-tools/bundles/python-wheel — build de wheel dans un bundle
- https://docs.databricks.com/aws/en/udf/unity-catalog — clause `ENVIRONMENT`, `READ VOLUME`, wheels natives
- https://docs.databricks.com/aws/en/dev-tools/databricks-connect/python/testing — Databricks Connect et PySpark mutuellement exclusifs
