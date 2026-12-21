# Sécurité et pipeline CI/CD — Databricks DE Associate
> Fiche détaillée du sujet « Sécurité » de la mind map de [05 — CI/CD](../05-cicd.md). Section du guide officiel : **Section 5 — Implementing CI/CD**, objectif 4 (utiliser le Databricks CLI pour valider, déployer et gérer bundles et assets dans une CI/CD automatisée).

## L'essentiel en 5 lignes
1. En CI, on s'authentifie avec un **service principal** en **OAuth M2M** : `DATABRICKS_HOST` + `DATABRICKS_CLIENT_ID` (application ID) + `DATABRICKS_CLIENT_SECRET`, lus dans le **coffre de la CI**.
2. Sur GitHub Actions, Databricks recommande la **workload identity federation** (`DATABRICKS_AUTH_TYPE: github-oidc`, `permissions: id-token: write`) : **aucun secret Databricks stocké**.
3. Une valeur secrète dont le bundle a besoin au déploiement = **variable déclarée** + **`BUNDLE_VAR_<nom>`** injectée par la CI. Jamais dans `databricks.yml`. `databricks bundle encrypt` **n'existe pas**.
4. À l'exécution, le code lit ses secrets dans un **secret scope** : `dbutils.secrets.get(scope, key)` ou `{{secrets/<scope>/<key>}}` ; la valeur affichée est **`[REDACTED]`**.
5. Pipeline type : **PR** → `validate` + `deploy -t test` + `run -t test` ; **merge sur `main`** → `deploy -t prod` avec le SP.

## Service principal et OAuth M2M
### Pourquoi un service principal
- Identité **non humaine**, indépendante du départ d'un employé, avec des droits minimaux.
- Recommandé pour la CI/CD, les jobs planifiés, le Git folder de prod, et comme **`run_as`** des targets de prod (voir [02 — Bundles](02-bundles.md)).
- Le SP doit avoir les droits nécessaires dans le workspace cible : accès au workspace, droits sur le dossier de déploiement, sur les catalogs/schémas utilisés, sur les clusters ou warehouses.

### Créer un secret OAuth
1. **Settings > Identity and access > Service principals > Manage** → choisir le SP.
2. Onglet **Secrets** → **Generate secret**.
3. Durée de vie en jours (**365 max** ; jusqu'au 15 mars 2027, jusqu'à 730 jours possibles).
4. Optionnel : restreindre les **scopes** d'API.
5. **Generate** → copier **le secret et le client ID** : le secret n'est affiché **qu'une fois**.

- Côté compte : account console → **User management** → SP → **Credentials & secrets**.
- Le CLI échange `client_id` + `client_secret` contre un **access token valable 1 heure**, renouvelé automatiquement.
- Token de **workspace** (`https://<workspace>/oidc/v1/token`) vs token de **compte** (`https://accounts.cloud.databricks.com/oidc/accounts/<account-id>/v1/token`, SP admin de compte pour les API de compte).

### Variables d'environnement (workspace)
```bash
export DATABRICKS_HOST=https://dbc-a1b2c3d4-e5f6.cloud.databricks.com   # sans /api
export DATABRICKS_CLIENT_ID=<application-id-du-SP>
export DATABRICKS_CLIENT_SECRET=<oauth-secret>
databricks bundle deploy -t prod
```
- Les **variables d'environnement passent avant** un profil de `.databrickscfg`.
- Équivalent en profil (machine de build privée) : `host`, `client_id`, `client_secret` dans une section de `.databrickscfg` ; jamais commité.
- **PAT** (`DATABRICKS_TOKEN`) : possible mais **legacy** ; un PAT de **développeur** dans la CI est une faute (lié à un humain, souvent trop de droits).

## Workload identity federation (OIDC)
- Principe : la CI présente un **token OIDC** émis par son fournisseur (GitHub, Azure DevOps, GitLab…) ; Databricks l'échange contre un token OAuth **si une federation policy du SP l'autorise**. Plus de secret longue durée à stocker ni à faire tourner.
- **Federation policy** du SP pour GitHub Actions :

| Champ | Valeur |
|---|---|
| Issuer URL | `https://token.actions.githubusercontent.com` |
| Subject | Doit correspondre exactement au claim `sub`, ex. `repo:my-org/my-repo:environment:prod` (format avec IDs numériques pour les repos créés, renommés ou transférés depuis le 15 juillet 2026) |
| Audiences | Recommandé : l'**account ID** Databricks (valeur par défaut si omis) |
| Entity type | Défaut *Branch* ; Databricks recommande *Environment* |

```bash
databricks account service-principal-federation-policy create <SP_ID> --json '{...}'
```

- Dans le workflow : `permissions: id-token: write` (+ `contents: read`), `DATABRICKS_AUTH_TYPE: github-oidc`, `DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID` ; **pas** de `DATABRICKS_CLIENT_SECRET` ni de `DATABRICKS_TOKEN`. Si le job déclare `environment: prod`, il doit correspondre au subject de la policy.
- Autres fournisseurs documentés : **Azure DevOps** (`DATABRICKS_AUTH_TYPE: azure-devops-oidc`) et **GitLab CI/CD** (`DATABRICKS_AUTH_TYPE: env-oidc` avec un bloc `id_tokens`) *(à vérifier : valeurs lues dans des extraits de recherche, pages non ouvertes en entier)*.

## Exemple GitHub Actions
### Variante fédération (recommandée)
```yaml
# .github/workflows/deploy.yml
name: deploy-bundle
on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

permissions:
  id-token: write
  contents: read

jobs:
  test:
    if: github.event_name == 'pull_request'
    runs-on: ubuntu-latest
    environment: test
    env:
      DATABRICKS_AUTH_TYPE: github-oidc
      DATABRICKS_HOST: ${{ vars.DATABRICKS_HOST }}
      DATABRICKS_CLIENT_ID: ${{ vars.DATABRICKS_CLIENT_ID }}
      BUNDLE_VAR_db_password: ${{ secrets.DB_PASSWORD }}
    steps:
      - uses: actions/checkout@v4
      - uses: databricks/setup-cli@main
      - run: databricks bundle validate -t test
      - run: databricks bundle deploy -t test
      - run: databricks bundle run -t test integration_tests

  prod:
    if: github.event_name == 'push'
    runs-on: ubuntu-latest
    environment: prod
    env:
      DATABRICKS_AUTH_TYPE: github-oidc
      DATABRICKS_HOST: ${{ vars.DATABRICKS_HOST_PROD }}
      DATABRICKS_CLIENT_ID: ${{ vars.DATABRICKS_CLIENT_ID_PROD }}
      BUNDLE_VAR_db_password: ${{ secrets.DB_PASSWORD_PROD }}
    steps:
      - uses: actions/checkout@v4
      - uses: databricks/setup-cli@main
      - run: databricks bundle validate -t prod
      - run: databricks bundle deploy -t prod --auto-approve
```

### Variante secret OAuth M2M
```yaml
    env:                          # au niveau du job : valable pour validate ET deploy
      DATABRICKS_HOST: ${{ vars.DATABRICKS_HOST }}
      DATABRICKS_CLIENT_ID: ${{ secrets.SP_CLIENT_ID }}
      DATABRICKS_CLIENT_SECRET: ${{ secrets.SP_CLIENT_SECRET }}
      BUNDLE_VAR_db_password: ${{ secrets.DB_PASSWORD }}
```

Points clés :
- **`databricks/setup-cli`** installe le CLI dans le runner.
- Les variables `DATABRICKS_*` au niveau du **job** (ou du workflow) : `validate` a aussi besoin d'auth (lookups, `current_user`).
- `-t` explicite **à chaque commande** (ou `DATABRICKS_BUNDLE_TARGET`).
- `--auto-approve` : pas de prompt possible dans un runner.
- Le checkout est sur `main` après le merge → le contrôle `git.branch: main` du mode production passe.
- Les **environments** GitHub (`test`, `prod`) portent leurs propres secrets et peuvent exiger une approbation manuelle avant la prod.

## Exemple Azure DevOps
```yaml
# azure-pipelines.yml (YAML équivalent à l'exemple « release pipeline » de la doc)
trigger:
  branches:
    include: [main]
pool:
  vmImage: ubuntu-latest
variables:
  - group: databricks-prod        # DATABRICKS_HOST, DATABRICKS_CLIENT_ID, DATABRICKS_CLIENT_SECRET (secret)
steps:
  - checkout: self
  - script: curl -fsSL https://raw.githubusercontent.com/databricks/setup-cli/main/install.sh | sh
    displayName: Install Databricks CLI
  - script: |
      databricks bundle validate -t prod
      databricks bundle deploy -t prod --auto-approve
    displayName: Validate and deploy
    env:
      DATABRICKS_HOST: $(DATABRICKS_HOST)
      DATABRICKS_CLIENT_ID: $(DATABRICKS_CLIENT_ID)
      DATABRICKS_CLIENT_SECRET: $(DATABRICKS_CLIENT_SECRET)   # une variable secrète doit être mappée explicitement
      BUNDLE_VAR_db_password: $(DB_PASSWORD)
```
- L'exemple officiel utilise un **SP Microsoft Entra ID** avec un **secret OAuth Databricks**, des variables de pipeline `BUNDLE_TARGET`, `DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID`, `DATABRICKS_CLIENT_SECRET`, puis `databricks bundle validate -t $(BUNDLE_TARGET)`, `deploy`, et `run` pour les tests.
- Dans Azure Pipelines, une variable marquée secrète n'est pas exposée automatiquement aux scripts : il faut la mapper dans `env:` (comportement Azure DevOps).

## Secrets au déploiement : `BUNDLE_VAR_`
```yaml
# databricks.yml
variables:
  db_password:
    description: Mot de passe de la base source (fourni par la CI)
    sensitive: true
resources:
  jobs:
    ingest_job:
      tasks:
        - task_key: ingest
          notebook_task:
            notebook_path: ../src/ingest.py
            base_parameters:
              db_password: ${var.db_password}
```
- La CI exporte `BUNDLE_VAR_db_password` depuis GitHub Secrets, une variable secrète Azure DevOps ou Azure Key Vault.
- Variable sans `default` → si la CI oublie de la fournir, le déploiement **échoue** (comportement souhaitable).
- `sensitive: true` masque la valeur dans `bundle validate -o json`.
- Limite : la valeur finit **dans la définition de la ressource déployée** (paramètre visible par qui peut voir le job). C'est la réponse « examen » ; en pratique, préférer qu'on ne transporte que **le nom du scope et de la clé**.

## Secrets à l'exécution : secret scopes
### Créer et remplir un scope
```bash
databricks secrets create-scope kv-sales
databricks secrets put-secret kv-sales db_pwd            # valeur lue sur l'entrée standard
databricks secrets put-acl kv-sales data-engineers READ
databricks secrets list-scopes
databricks secrets list-secrets kv-sales
```
- Scope de workspace : nom **unique** dans le workspace, **128 caractères max**, insensible à la casse.
- Permissions **au niveau du scope** (pas par secret) : `READ`, `WRITE`, `MANAGE` (`MANAGE` = lire, écrire, donner des droits).
- Les admins du workspace, le créateur du secret et les principaux autorisés peuvent lire les secrets.
- Sur Azure : scopes **adossés à Azure Key Vault** possibles. Nouveauté : **secrets Unity Catalog** (gérés par Databricks ou adossés à AWS Secrets Manager), contrôlés par des privilèges UC.
- Un bundle peut aussi **déclarer** un scope (`resources.secret_scopes`) et ses permissions, mais pas y mettre la valeur en clair.

### Lire un secret
```python
pwd = dbutils.secrets.get(scope="kv-sales", key="db_pwd")
print(pwd)                      # affiche [REDACTED]
dbutils.secrets.list("kv-sales")   # noms des clés, jamais les valeurs
```
```sql
SELECT secret('kv-sales', 'db_pwd');   -- valeur masquée dans le résultat
```
Dans une conf Spark ou une variable d'environnement de cluster :
```text
spark.hadoop.fs.azure.account.key.<account>.dfs.core.windows.net {{secrets/kv-sales/storage_key}}
DB_PASSWORD={{secrets/kv-sales/db_pwd}}
```

### Redaction
- Databricks tente de **masquer** les valeurs lues via `dbutils.secrets.get()` ou référencées dans une conf Spark : l'affichage montre **`[REDACTED]`**.
- Ne s'applique qu'aux **valeurs littérales** : une transformation volontaire (caractère par caractère, encodage) contourne la redaction. Ce n'est pas une frontière de sécurité contre un utilisateur qui a le droit `READ`.
- Les valeurs renvoyées par l'**API REST / CLI** (`get-secret`, en base64) ne sont **pas** masquées.

## Où mettre quoi
| Information | Où | Jamais |
|---|---|---|
| Identifiants Databricks de la CI | Coffre de la CI (ou rien avec la fédération) | `databricks.yml`, `.databrickscfg` commité |
| Mot de passe dont le bundle a besoin au déploiement | Variable + `BUNDLE_VAR_` depuis le coffre CI | Valeur dans `default` |
| Mot de passe utilisé par le code à l'exécution | Secret scope + `dbutils.secrets.get` / `{{secrets/…}}` | Notebook, fichier texte, `spark.conf.set` en clair |
| ID de warehouse ou de cluster | `lookup` (ce n'est pas un secret) | Secret scope |
| Catalog / schéma par environnement | `targets.<t>.variables` | Secret |

## Pipeline de promotion complet
1. **Dev** : le développeur déploie en `mode: development` depuis son poste ou son Git folder (`bundle deploy`, target par défaut).
2. **Pull request** vers `main` : la CI lance `bundle validate`, `bundle deploy -t test`, `bundle run -t test <tests>`. Résultat affiché dans la PR.
3. **Revue et merge** chez le provider Git.
4. **Push sur `main`** : la CI lance `bundle deploy -t prod` avec le SP (fédération ou M2M), `run_as` = SP, `root_path` partagé en lecture seule.
5. Option : approbation manuelle via l'environment GitHub `prod`.
6. Variante « code seulement » : la CI met à jour un Git folder de prod (`databricks repos update`), voir [01 — Git folders](01-git-folders.md).

## Tableaux de comparaison / de décision
| Méthode d'auth | Interactif ? | Secret stocké ? | Usage |
|---|---|---|---|
| OAuth U2M (`auth login`) | Oui | Token en cache local | Développeur |
| OAuth M2M (SP + client secret) | Non | Oui (coffre CI, rotation ≤ 365 j) | CI/CD, automatisation |
| Workload identity federation | Non | **Non** | CI/CD (recommandé sur GitHub Actions) |
| PAT | Non | Oui | Legacy, à éviter |

| Question | Réponse |
|---|---|
| Fournir un mot de passe au bundle en CI | `BUNDLE_VAR_<nom>` depuis les secrets de la CI |
| Lire un mot de passe dans un notebook | `dbutils.secrets.get(scope, key)` |
| Identité pour déployer en prod | Service principal |
| Identité pour exécuter en prod | `run_as.service_principal_name` |
| Ne stocker aucun secret Databricks dans GitHub | Workload identity federation (`github-oidc`) |

## Pièges d'examen
- Mettre un mot de passe dans `databricks.yml`, dans un `passwords.txt` du repo, ou faire `spark.conf.set("pwd", "…")` en clair.
- Inventer `databricks bundle encrypt` : n'existe pas.
- `databricks auth login` dans le runner : interactif, impossible.
- Commiter un `.databrickscfg` ou un PAT de développeur.
- Mettre les variables `DATABRICKS_*` sur l'étape `deploy` seulement : `validate` échoue aussi sans auth.
- Croire que `[REDACTED]` empêche toute fuite : la redaction ne couvre que les valeurs littérales.
- Croire que `dbutils.secrets.get` marche dans le YAML : il s'exécute dans le code, au run.
- Mettre un ID de warehouse dans un secret scope : c'est un `lookup`.
- Penser que la fédération demande quand même `DATABRICKS_CLIENT_SECRET` : non, `client_id` + `github-oidc` + `id-token: write`.
- Oublier que le secret OAuth d'un SP **expire** (365 jours max) et ne s'affiche qu'une fois.

## Questions flash
1. Quelles variables d'environnement pour l'OAuth M2M d'un SP ?
<details><summary>Réponse</summary>

`DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID` (application ID), `DATABRICKS_CLIENT_SECRET`.
</details>

2. Combien de temps vit un access token OAuth M2M ?
<details><summary>Réponse</summary>

1 heure (renouvelé automatiquement par le CLI).
</details>

3. Durée de vie maximale d'un secret OAuth de SP ?
<details><summary>Réponse</summary>

365 jours (730 jours tolérés jusqu'au 15 mars 2027) ; affiché une seule fois.
</details>

4. Quels réglages GitHub Actions pour la workload identity federation ?
<details><summary>Réponse</summary>

`permissions: id-token: write`, `DATABRICKS_AUTH_TYPE: github-oidc`, `DATABRICKS_HOST`, `DATABRICKS_CLIENT_ID`, et une federation policy sur le SP (issuer `https://token.actions.githubusercontent.com`, subject exact).
</details>

5. Comment la CI fournit-elle `db_password` au bundle ?
<details><summary>Réponse</summary>

Variable `db_password` déclarée dans `variables:`, valeur via `BUNDLE_VAR_db_password` lue dans les secrets de la CI.
</details>

6. Que montre `print(dbutils.secrets.get("kv", "pwd"))` ?
<details><summary>Réponse</summary>

`[REDACTED]`.
</details>

7. Syntaxe d'un secret dans une conf Spark de cluster ?
<details><summary>Réponse</summary>

`{{secrets/<scope>/<key>}}`.
</details>

8. Quels niveaux de permission sur un secret scope ?
<details><summary>Réponse</summary>

`READ`, `WRITE`, `MANAGE`, au niveau du scope entier.
</details>

9. Quelle action GitHub installe le CLI ?
<details><summary>Réponse</summary>

`databricks/setup-cli`.
</details>

10. Que lance la CI sur une PR, et sur le merge ?
<details><summary>Réponse</summary>

PR : `validate`, `deploy -t test`, `run -t test <tests>`. Merge sur `main` : `deploy -t prod` avec le service principal.
</details>

## Sources
- https://docs.databricks.com/aws/en/dev-tools/auth/oauth-m2m — création du secret OAuth, durée de vie, variables `DATABRICKS_*`, token 1 h, priorité des variables d'environnement
- https://docs.databricks.com/aws/en/dev-tools/auth/provider-github — federation policy GitHub (issuer, subject, audience), `github-oidc`, `id-token: write`
- https://docs.databricks.com/aws/en/dev-tools/auth/provider-azure-devops — fédération Azure DevOps
- https://docs.databricks.com/aws/en/dev-tools/auth/provider-gitlab — fédération GitLab
- https://docs.databricks.com/aws/en/dev-tools/ci-cd/github — `databricks/setup-cli`, workflows d'exemple, fédération recommandée, `DATABRICKS_BUNDLE_TARGET`
- https://docs.databricks.com/aws/en/dev-tools/ci-cd/azure-devops — pipeline Azure DevOps, SP Entra ID + secret OAuth, `bundle validate/deploy/run -t $(BUNDLE_TARGET)`
- https://docs.databricks.com/aws/en/dev-tools/cli/authentication — PAT legacy, ordre d'évaluation
- https://docs.databricks.com/aws/en/dev-tools/bundles/variables — `BUNDLE_VAR_`
- https://docs.databricks.com/aws/en/dev-tools/bundles/reference — `sensitive`
- https://docs.databricks.com/aws/en/security/secrets/ — scopes de workspace vs secrets Unity Catalog, valeurs API non masquées
- https://docs.databricks.com/aws/en/security/secrets/workspace-secret-scopes — CLI `databricks secrets`, `dbutils.secrets.get`, permissions, redaction `[REDACTED]` et ses limites
- https://docs.databricks.com/aws/en/dev-tools/bundles/permissions — niveaux `READ` / `WRITE` / `MANAGE` des secret scopes
