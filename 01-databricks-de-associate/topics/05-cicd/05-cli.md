# Databricks CLI pour les bundles — Databricks DE Associate
> Fiche détaillée du sujet « CLI » de la mind map de [05 — CI/CD](../05-cicd.md). Section du guide officiel : **Section 5 — Implementing CI/CD**, objectifs 3 et 4 (déployer des bundles ; utiliser le Databricks CLI pour valider, déployer et gérer bundles et assets en CI/CD).

## L'essentiel en 5 lignes
- **Principe :** le CLI vérifie, déploie et lance les bundles, en local comme en CI ; chaque commande vise un target avec `-t`.
- Auth interactive : **`databricks auth login --host <url>`** (OAuth U2M) crée un **profil** dans `~/.databrickscfg`, choisi avec **`-p`**.
- Ordre CI : **V-D-R** = `validate` → `deploy` → `run <clé>` ; `plan` prévisualise un deploy sans rien changer.
- `summary` montre ce qui est déployé ; `destroy` **supprime** ressources et fichiers du target.
- Reprendre un objet créé dans l'UI : **`bundle generate`** (écrit le YAML) puis **`bundle deployment bind`** (lie à l'ID existant).

## Installer et vérifier
```powershell
winget install Databricks.DatabricksCLI          # Windows
```
```bash
brew tap databricks/tap && brew install databricks                                  # macOS / Linux
curl -fsSL https://raw.githubusercontent.com/databricks/setup-cli/main/install.sh | sh   # script
```
```bash
databricks -v          # ou databricks version
databricks bundle -h   # aide d'un groupe de commandes
```
- En CI : action GitHub **`databricks/setup-cli`**, ou le script `install.sh` (exemple Azure DevOps de la doc).
- Le CLI des bundles est le **nouveau CLI** (binaire Go) ; l'ancien `pip install databricks-cli` n'a pas de commande `bundle`.

## Versions du CLI et stockage des tokens (approfondissement)
- CLI actuel = binaire Go à partir de la version **0.205** ; les bundles exigent **0.218.0** ou plus.
- Contraindre la version dans le bundle : `bundle.databricks_cli_version: ">= 0.218.0"`.
- Depuis la version **1.0.0**, les tokens U2M sont stockés dans le **coffre sécurisé de l'OS** (Keychain, Credential Manager, Secret Service) ; `.databrickscfg` ne garde que les réglages non secrets.
- Retour au stockage en fichier : `auth_storage = plaintext` dans la section `[__settings__]` de `.databrickscfg`, ou `DATABRICKS_AUTH_STORAGE=plaintext` (la variable gagne).
- Connexion par device code (`databricks auth login --use-device-code`, machine sans navigateur) : CLI **1.29.0** ou plus.

## Authentification
### OAuth U2M (interactif, développeur)
```bash
databricks auth login --host https://dbc-a1b2c3d4-e5f6.cloud.databricks.com
# propose un nom de profil, ouvre le navigateur, enregistre le profil
databricks auth profiles            # liste les profils, colonne Valid
databricks auth describe -p dev     # quelle auth est utilisée et d'où elle vient
databricks clusters list -p dev     # -p / --profile sur n'importe quelle commande
```

| Sous-commande `databricks auth` | Rôle |
|---|---|
| `login` | Connexion OAuth (U2M), écrit un profil dans `~/.databrickscfg` (`--host`, `--profile`, `--configure-cluster`, `--configure-serverless`, `--use-device-code`) |
| `profiles` | Liste les profils et vérifie leur validité (`--skip-validate`) |
| `describe` | Montre la config d'auth effective et sa source (`--sensitive` pour afficher les secrets) |
| `token` | Renvoie le token OAuth U2M en cache (rafraîchi si besoin) |
| `logout` | Efface les tokens en cache d'un profil (`--delete` supprime le profil) |
| `switch` | Définit le profil par défaut |
| `env` | Déprécié |

- Les tokens U2M ne sont pas écrits en clair dans `.databrickscfg` par défaut (détail des versions dans la section approfondissement ci-dessus).

### Le fichier `.databrickscfg`
- Emplacement : `~/.databrickscfg` (Windows : `%USERPROFILE%\.databrickscfg`).
- Sans `-p`, le profil **`DEFAULT`** est utilisé s'il existe. Autre sélection : variable **`DATABRICKS_CONFIG_PROFILE`**.

```ini
[DEFAULT]
host = https://dbc-dev.cloud.databricks.com
auth_type = databricks-cli

[prod-sp]
host          = https://dbc-prod.cloud.databricks.com
client_id     = <service-principal-application-id>
client_secret = <oauth-secret>
```

### Ordre d'évaluation de l'auth
1. Réglages du bundle (`workspace.host`, `workspace.profile` ; **jamais** de secret dedans).
2. **Variables d'environnement** (`DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID`, `DATABRICKS_CLIENT_SECRET`, `DATABRICKS_TOKEN`…).
3. Profils de `.databrickscfg`.

- « Environment variables always take precedence over values in your `.databrickscfg` file. »
- Bundle avec `workspace.host` : le CLI cherche un profil de même `host`. **Plusieurs profils correspondants** → il faut `-p` (ou `DATABRICKS_CONFIG_PROFILE`).
- **PAT** : méthode **legacy** ; Databricks recommande OAuth (U2M pour les humains, **M2M** pour l'automatisation, voir [06 — Sécurité et CI](06-securite-ci.md)).

## Options globales des commandes `bundle`

| Option | Rôle |
|---|---|
| `-t, --target` | Target à utiliser (sinon `default: true`, ou `DATABRICKS_BUNDLE_TARGET`) |
| `-p, --profile` | Profil de `.databrickscfg` |
| `--var "k=v"` | Valeur de variable (priorité maximale, pas pour les `complex`) |
| `-o, --output` | `text` (défaut) ou `json` |
| `--debug`, `--log-level`, `--log-file` | Diagnostic |

## Les commandes `databricks bundle`

### `validate`
```bash
databricks bundle validate                 # target par défaut
databricks bundle validate -t prod -o json # config entièrement résolue
```
- Vérifie la syntaxe, le schéma, les références et les substitutions ; résout variables et lookups ; affiche avertissements et erreurs (ex. contrôles du mode production).
- **Ne crée et ne modifie rien.** Résultat attendu : `Validation OK!`.
- `-o json` : idéal pour vérifier quelle valeur une variable prend dans un target.
- Nécessite quand même une **auth** valide (lookups, `current_user`).

### `plan`
```bash
databricks bundle plan -t prod
```
- **Existe** : montre les actions qu'un `deploy` ferait (créations, mises à jour, suppressions) **sans rien changer**.
- Flags : `-c/--cluster-id`, `--force` (passe outre le contrôle de branche Git), `--select` (moteur direct).

### `deploy`
```bash
databricks bundle deploy -t prod
databricks bundle deploy -t dev --var="row_limit=42"
databricks bundle deploy -t dev -c 0123-456789-abcdef12   # cluster existant, dev seulement
```
- Construit les **artefacts**, synchronise les **fichiers** sous `file_path`, crée ou met à jour les **ressources**, enregistre l'**état** (`state_path`).
- Idempotent : relancer met à jour les ressources existantes (grâce à l'état clé ↔ ID).
- Une ressource **retirée du YAML** est **supprimée** au deploy suivant (pour certaines suppressions ou recréations destructrices, ex. pipeline ou schéma, le CLI demande confirmation, sauf `--auto-approve`).

| Flag | Rôle |
|---|---|
| `--auto-approve` | Pas de confirmation interactive (indispensable en CI si suppression) |
| `-c, --cluster-id` | Remplace le cluster par un cluster existant (**interdit en production**) |
| `--fail-on-active-runs` | Échoue si des jobs ou pipelines du déploiement tournent |
| `--force` | Passe outre les validations bloquantes : contrôle de **branche Git**, protection d'écrasement des dashboards |
| `--force-lock` | Force le **verrou** de déploiement (seulement après un deploy planté) |
| `--plan` | Applique un plan JSON (moteur direct) |
| `--select` | Ne déploie que certaines ressources (moteur direct, dev) |

### `run`
```bash
databricks bundle run -t test sales_job
databricks bundle run -t test sales_job --params catalog=adhoc,row_limit=10
databricks bundle run -t dev sales_job --only ingest           # une seule tâche
databricks bundle run -t dev sales_pipeline --full-refresh-all
databricks bundle run -t dev sales_pipeline --validate-only
databricks bundle run -t dev smoke_test                       # script du mapping scripts
```
- Lance un **job**, un **pipeline**, une **app** ou un **script** **déjà déployé**, identifié par sa **clé** de ressource (pas par son nom affiché). Sans clé : choix interactif.
- **Ne déploie pas** : sans `deploy` préalable, la ressource est introuvable.
- Par défaut, attend la fin du run et affiche l'URL ; `--no-wait` rend la main tout de suite ; `--restart` relance si déjà en cours.

| Pour | Flags |
|---|---|
| Jobs | `--params k=v,...` (job parameters, recommandé), `--only <task_key>` (`+` pour inclure amont/aval), anciens flags par tâche (`--notebook-params`, `--python-params`…) |
| Pipelines | `--full-refresh <tables>`, `--full-refresh-all`, `--refresh <tables>`, `--refresh-all`, `--validate-only` |
| Scripts | `bundle run <nom_script>` ou `bundle run -- <commande>` |

### `summary` et `open`
```bash
databricks bundle summary -t prod      # nom, target, workspace, ressources déployées + liens
databricks bundle open -t prod sales_job   # ouvre la ressource dans le navigateur
```
- `--force-pull` : relit l'état depuis le workspace au lieu du cache local.
- `summary` ne déploie rien.

### `destroy`
```bash
databricks bundle destroy -t dev
databricks bundle destroy -t dev --auto-approve
```
- **Supprime définitivement** les ressources déployées **et** les fichiers / artefacts du target (dossier `.bundle/...`). Irréversible.
- Ne touche pas aux objets créés à la main (ex. un schéma créé en SQL hors bundle).
- Demande confirmation sauf `--auto-approve`. **Jamais en prod par réflexe.**

### `generate` : du workspace vers le YAML
```bash
databricks bundle generate job --existing-job-id 6565621249
databricks bundle generate pipeline --existing-pipeline-id 1a2b3c4d-...
databricks bundle generate dashboard --existing-id <id>
databricks bundle generate job --existing-job-id 6565621249 --bind   # génère et lie
```
- Écrit la config dans `resources/` (`-d/--config-dir`) et télécharge les fichiers référencés dans `src/` (`-s/--source-dir`).
- Sous-commandes : `job`, `pipeline`, `dashboard`, `app`, `genie-space`. `--key` choisit la clé de ressource.
- Pour `generate job`, seuls les jobs à tâches **notebook** sont supportés.
- Générer **seul** ne lie pas : un `deploy` sans `bind` crée un **doublon**.

### `deployment bind` / `unbind`
```bash
databricks bundle deployment bind sales_job 6565621249 -t prod
databricks bundle deploy -t prod
databricks bundle deployment unbind sales_job -t prod
```
- `bind <KEY> <RESOURCE_ID>` lie la clé du bundle à une ressource **existante** du workspace (confirmation, ou `--auto-approve`).
- Au deploy suivant, la ressource existante est **mise à jour** depuis le YAML : même ID, **historique des runs conservé**, pas de doublon.
- Le bind est **par target** : lier chaque target à son propre ID.
- Avant de lier en prod, mettre dans le YAML les réglages prod voulus (la ressource sera écrasée par la config du bundle).
- `unbind <KEY>` retire le lien ; la ressource n'est plus gérée par le bundle.

### Autres commandes `bundle`

| Commande | Rôle |
|---|---|
| `init [template]` | Nouveau bundle depuis un template (`--output-dir`, `--template-dir`, `--config-file`, `--branch`, `--tag`) |
| `sync` | Sync one-way local → workspace (`--watch`, `--dry-run`, `--full`) |
| `schema` | Schéma JSON de la config (autocomplétion IDE) |
| `deployment migrate` | Migration du moteur Terraform vers le moteur direct |

## Autres groupes du CLI utiles en CI/CD

| Groupe | Exemples |
|---|---|
| `databricks workspace` | `list`, `import`, `export`, `mkdirs` |
| `databricks fs` | `ls`, `cp` (volumes `dbfs:/Volumes/...`, DBFS) |
| `databricks jobs` | `list`, `get`, `run-now` |
| `databricks pipelines` | `list-pipelines`, `start-update` |
| `databricks repos` | `create`, `update` (Git folder de prod) |
| `databricks secrets` | `create-scope`, `put-secret`, `list-secrets`, `put-acl` |
| `databricks git-credentials` | `create` (credential Git d'un SP) |
| `databricks clusters` | `list`, `get` |

## Workflow complet en local
```bash
databricks auth login --host https://dbc-dev.cloud.databricks.com
databricks bundle init default-python
cd my_project
databricks bundle validate
databricks bundle deploy                 # target par défaut (dev)
databricks bundle run my_project_job
databricks bundle summary
databricks bundle destroy --auto-approve
```

## Tableaux de comparaison / de décision

| Commande | Crée / modifie ? | Besoin d'un deploy avant ? | Usage |
|---|---|---|---|
| `validate` | Non | Non | Vérifier la config |
| `plan` | Non | Non | Prévisualiser un deploy |
| `deploy` | **Oui** | — | Créer / mettre à jour |
| `run` | Lance un run | **Oui** | Exécuter un job / pipeline |
| `summary` | Non | Oui (sinon rien à montrer) | État et liens |
| `destroy` | **Supprime** | Oui | Nettoyer un target |
| `generate` | Fichiers locaux | Non | YAML d'une ressource existante |
| `deployment bind` | État du bundle | Non | Reprendre une ressource existante |

| Flag | Contourne |
|---|---|
| `--force` | Contrôle de branche Git (mode production), protection des dashboards |
| `--force-lock` | Verrou de déploiement |
| `--auto-approve` | Confirmations interactives |

## Pièges d'examen
- `bundle run` sans `bundle deploy` avant : la ressource n'existe pas dans le workspace.
- Croire que `validate` crée ou teste un job : il ne fait que vérifier la config.
- Croire que `plan` n'existe pas, ou qu'il déploie : il existe et ne change rien.
- `run` avec le **nom affiché** du job : il attend la **clé** de ressource.
- `destroy` en prod « pour repartir propre » : suppression définitive des ressources et fichiers.
- `--force` pour débloquer un verrou : c'est `--force-lock`.
- `databricks auth login` dans un runner CI : interactif (U2M), impossible → OAuth M2M ou fédération.
- Variables `DATABRICKS_*` définies et profil dans `.databrickscfg` : les **variables d'environnement gagnent**.
- `bundle generate` puis `deploy` sans `bind` : doublon de job.
- Inventer `databricks bundle encrypt`, `bundle init --from-job`, `jobs export` : n'existent pas.
- Installer `pip install databricks-cli` pour les bundles : ancien CLI, pas de `bundle`.

## Questions flash
1. Quelle commande crée un profil OAuth dans `~/.databrickscfg` ?
<details><summary>Réponse</summary>

`databricks auth login --host <url>`.
</details>

2. Quel profil est utilisé sans `-p` ?
<details><summary>Réponse</summary>

`DEFAULT` (ou celui de `DATABRICKS_CONFIG_PROFILE` ; pour un bundle, le profil dont le `host` correspond).
</details>

3. Les variables d'environnement ou le profil : qui gagne ?
<details><summary>Réponse</summary>

Les variables d'environnement.
</details>

4. Ordre des commandes dans une CI ?
<details><summary>Réponse</summary>

`validate -t <t>` → `deploy -t <t>` → `run -t <t> <clé>` (V-D-R).
</details>

5. Quelle commande montre ce qu'un deploy changerait sans rien modifier ?
<details><summary>Réponse</summary>

`databricks bundle plan -t <target>`.
</details>

6. Comment lancer une seule tâche d'un job du bundle ?
<details><summary>Réponse</summary>

`databricks bundle run -t <t> <job_key> --only <task_key>`.
</details>

7. Comment passer un job parameter au lancement ?
<details><summary>Réponse</summary>

`databricks bundle run -t <t> <job_key> --params k=v`.
</details>

8. Que fait `bundle destroy` ?
<details><summary>Réponse</summary>

Supprime définitivement les ressources déployées et les fichiers du target (confirmation sauf `--auto-approve`).
</details>

9. Comment reprendre un job créé dans l'UI sans doublon ?
<details><summary>Réponse</summary>

`bundle generate job --existing-job-id <id>`, puis `bundle deployment bind <clé> <id>` (ou `generate … --bind`), puis `bundle deploy`.
</details>

10. Quelle différence entre `--force` et `--force-lock` ?
<details><summary>Réponse</summary>

`--force` passe outre les validations bloquantes (branche Git…) ; `--force-lock` prend le verrou de déploiement de force.
</details>

## Sources
- https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands — toutes les sous-commandes `bundle` et leurs flags (`plan`, `deploy`, `run`, `summary`, `destroy`, `generate`, `deployment bind/unbind`)
- https://docs.databricks.com/aws/en/dev-tools/cli/reference/auth-commands — sous-commandes `databricks auth`, profil `DEFAULT`
- https://docs.databricks.com/aws/en/dev-tools/cli/authentication — `auth login`, ordre d'évaluation de l'auth, stockage des tokens, PAT legacy
- https://docs.databricks.com/aws/en/dev-tools/auth/config-profiles — emplacement de `.databrickscfg`, `DATABRICKS_CONFIG_PROFILE`
- https://docs.databricks.com/aws/en/dev-tools/bundles/settings — `workspace.host` et profils correspondants
- https://docs.databricks.com/aws/en/dev-tools/cli/install — installation du CLI
- https://docs.databricks.com/aws/en/dev-tools/bundles/migrate-resources — `generate`, `deployment bind`, doublons
- https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m — priorité des variables d'environnement sur le profil
