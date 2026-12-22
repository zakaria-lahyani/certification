# Révision express J-1 — DP-750 Azure Databricks Data Engineer Associate

> Une page à relire la veille (jeu. 12 août 2027 ; examen le **vendredi 13 août 2027**). Le détail est dans la [fiche de synthèse](fiche-synthese.md) et les topics.

## L'examen en 3 lignes

- **120 min**, nombre de questions non publié, QCM avec des composants interactifs possibles. Pearson VUE (OnVUE ou centre), compte Microsoft **personnel** (MSA). Français proposé, mais le vocabulaire est celui de la doc anglaise.
- Score de réussite **700/1000** : vise ≥ 80 % à l'[examen blanc](examen-blanc.md). Programme du guide au **14 janv. 2027**.
- Poids : Environnement **15–20 %** · Sécurité et gouvernance **15–20 %** · Prepare and process data **30–35 %** (topics 03 et 04) · Deploy and maintain **30–35 %** (topics 05 et 06).

## Les principes (un par topic)

| Topic | Le principe en une phrase | La question à se poser |
|---|---|---|
| [01 — Environnement, compute et objets UC](topics/01-environnement-compute-uc.md) | Le compute le plus géré qui satisfait la contrainte, des catalogues UC qui isolent sur ADLS Gen2, des données trouvables sans contourner les grants. | « Quelle contrainte m'empêche de prendre l'option la plus gérée, et quel privilège exact manque ? » |
| [02 — Sécurité et gouvernance](topics/02-securite-gouvernance.md) | Privilèges à des groupes, filtres, masques et ABAC ; identités Azure sans secret ; documenter, tracer, partager le strict nécessaire. | « Autorisation (UC), authentification (Entra ID) ou traçabilité ? La réponse est-elle centralisée et sans secret ? » |
| [03 — Modélisation et ingestion](topics/03-modelisation-ingestion.md) | Partir des exigences, puis choisir l'extraction, l'outil le plus managé, le format, le type de table, le layout et l'historique. | « Supprimer, rejouer, interopérer, réduire le coût, cacher un secret, garder l'historique ? Quelle option la plus managée le fait ? » |
| [04 — Transformation et qualité](topics/04-transformation-qualite.md) | Mesurer, corriger, transformer, charger ; des règles placées au bon endroit décident de ce qui passe. | « Règle sur une ligne ou sur plusieurs ? Garder, écarter ou tout arrêter la ligne fautive ? » |
| [05 — Pipelines, jobs et CI/CD](topics/05-pipelines-jobs-cicd.md) | Un DAG de tâches idempotentes, résistant (retries, alertes, restarts), qui vit par Git, des tests et un bundle. | « Existe-t-il un réglage natif ? Qui exécute, avec quelle identité, dans quel environnement ? » |
| [06 — Supervision et optimisation](topics/06-supervision-optimisation.md) | Observer, agir au bon niveau (run, tâche, compute, table), prévenir par le bon canal. | « Coût, run, Spark, table ou exploitation Azure ? Quel geste natif corrige sans tout relancer ? » |

## Les 20 chiffres clés

| Chiffre | Ce que c'est |
|---|---|
| 10 à 43 200 min | Auto termination d'un compute ; `0` la **désactive** |
| 50 / 100 / 200 | Tables, instructions, snippets d'un Genie Agent |
| DBR 13.3 LTS / 18.0 | Compute minimal pour la query federation / pour OneLake |
| 7 jours | `deletedFileRetentionDuration` (fenêtre avant `VACUUM`) et fenêtre d'`UNDROP` |
| 30 jours | `logRetentionDuration` du Delta log (prérequis de `VACUUM LITE`) |
| 395 jours | Rétention par défaut des tables système (audit, lineage) |
| 15 min | Latence typique des diagnostic settings, sans garantie |
| DBR 16.4 | Runtime minimal (hors serverless) pour lire une table sous ABAC |
| 1 an / 25/02/2027 | Bearer token D2O max / expiration forcée des anciens tokens |
| 9093 | Port Kafka d'Event Hubs (pas d'endpoint Kafka en Basic) |
| 1 j / 7 j / 90 j | Rétention Event Hubs : Basic / Standard / Premium et Dedicated |
| 2 Mo | `runOutput` max d'un notebook lancé par ADF |
| 1 To / 1 Go | Pas de partition sous 1 To ; au moins 1 Go par partition |
| 4 | Clés de liquid clustering au maximum |
| DBR 15.4 LTS | Type widening ; `MERGE WITH SCHEMA EVOLUTION` |
| 38 / (10,0) | Précision max d'un `DECIMAL` / `DECIMAL` sans paramètre |
| 0 | Retries par défaut d'une tâche classique (pas 3) |
| 3 | Destinations système max par type d'événement d'un job |
| 2 tâches | Minimum pour un Repair run (sinon Run now) |
| 1 min à 24 h / 2 j | Fréquence d'une log search alert / données lues au plus |

## Les 10 pièges majeurs

1. **Piège** : *shared compute* pour du GPU, du runtime ML ou du R → **Réponse** : le mode Standard les refuse ; all-purpose **Dedicated**.
2. **Piège** : pool « gratuit » à l'arrêt, tags du compute sur ses VM → **Réponse** : VM Azure facturées ; seuls les tags du workspace et du **pool** arrivent sur les VM.
3. **Piège** : scope Key Vault-backed sur un vault en Azure RBAC → **Réponse** : *Vault access policy* obligatoire ; scope en lecture seule, qui ouvre tout le coffre.
4. **Piège** : Contributor pour l'Access Connector, ou clé de compte et mount → **Réponse** : **Storage Blob Data Contributor** + storage credential + external location.
5. **Piège** : SP de CI en Contributor sur le workspace « pour déployer » → **Réponse** : il devient **workspace admin** à sa première connexion.
6. **Piège** : incrémental par `updated_at` pour répliquer des suppressions → **Réponse** : il ne voit pas les deletes ; **CDC**.
7. **Piège** : Event Hubs Basic, port 9092 ou `format("eventhubs")` dans un pipeline → **Réponse** : Standard ou plus, **9093**, connecteur **Kafka**.
8. **Piège** : `PRIMARY KEY` pour bloquer les doublons, `CHECK` qui rejette une seule ligne → **Réponse** : PK informative ; `CHECK` fait échouer toute la transaction.
9. **Piège** : `dbutils.notebook.exit("FAILED")`, ou « 3 retries par défaut » → **Réponse** : `raise` pour échouer ; **aucun** retry par défaut.
10. **Piège** : alerte Azure Monitor sans diagnostic setting, ou lectures Delta Sharing cherchées dans Log Analytics → **Réponse** : diagnostic setting (Premium) d'abord ; partage et compte dans `system.access.audit`.

## Les noms qui ont changé

- Mode d'accès Shared → **Standard** (le programme dit *shared compute*)
- DLT → **Lakeflow Spark Declarative Pipelines**
- Databricks Asset Bundles (DABs) → **Declarative Automation Bundles**
- Delta Sharing (programme) → **OpenSharing** (doc learn.microsoft.com), même produit
- Databricks One / Genie Spaces → **Genie One** / **Genie Agents**
- Z-order et partition par défaut → **liquid clustering**
- `format("eventhubs")` (`azure-eventhubs-spark`) → **connecteur Kafka** sur l'endpoint Event Hubs
- Trigger `once` → **`availableNow`**

## Réflexes du jour J

- Traduis d'abord le vocabulaire : *shared compute* = Standard, *warehouse* = SQL warehouse, *precedence constraints* = `depends_on` + Run if.
- Repère la contrainte : coût, sécurité, effort minimal, sans secret, outil Azure ou outil Databricks.
- Élimine ce qui contourne UC (clé de stockage, mount, secret en clair, une table par population) et le manuel (polling, export) : la réponse la plus managée gagne.
- ADF dépose et orchestre, Databricks transforme et valide ; Azure Monitor pour l'exploitation centralisée, notification du job pour prévenir vite.
- Séries oui/non et études de cas : pas de retour en arrière une fois validées. Marque les autres questions douteuses et reviens-y.
