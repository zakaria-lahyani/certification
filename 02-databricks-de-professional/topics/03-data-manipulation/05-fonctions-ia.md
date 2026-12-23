# Les fonctions IA dans un pipeline — Databricks DE Professional
> Fiche détaillée du sujet « Fonctions IA » de la mind map de [03 — Data Manipulation](../03-data-manipulation.md). Section(s) du guide officiel : **Section 3 — Data Manipulation** (« Apply AI functions, including ai_query, to perform model inference within data pipelines for enrichment and classification tasks »).

## L'essentiel en 5 lignes
- **Principe** : une fonction IA appelle un modèle ligne par ligne depuis SQL ; chaque ligne coûte une inférence, à ne payer qu'une fois.
- Fonction spécialisée d'abord (`ai_classify`, `ai_extract`, `ai_mask`, `ai_analyze_sentiment`…) ; `ai_query` pour un prompt libre, un modèle précis ou custom.
- `ai_query(endpoint, request, …)` : `failOnError` vaut `true` par défaut ; à `false`, retour `STRUCT<response, errorMessage>` et la requête continue.
- Prérequis : pas de SQL warehouse Classic ; minimum actuel DBR 15.4 LTS, qui passera à 17.3 LTS (18.2+ recommandé) ; `ai_classify` / `ai_extract` GA, `ai_mask` en Public Preview.
- Enrichir dans une **streaming table**, tout le dataset en une requête ; coûts dans `system.billing.usage` (`MODEL_SERVING` ou `AI_FUNCTIONS`).

## ai_query : la fonction généraliste
### Syntaxe et paramètres
```sql
ai_query(endpoint, request)
ai_query(endpoint, request, returnType, failOnError)
ai_query(endpoint => ..., request => ..., returnType => ..., failOnError => ...,
         modelParameters => ..., responseFormat => ..., files => ...)
```

| Paramètre | Défaut | DBR mini | À retenir |
|---|---|---|---|
| `endpoint` | — | — | **Littéral `STRING`** : endpoint de foundation model hébergé, **externe** ou **custom** du même workspace |
| `request` | — | — | `STRING` (prompt) pour foundation / externe ; **colonne ou `STRUCT`** (champs = features) pour un modèle custom |
| `returnType` | inféré | 15.2+ (inférence) | Obligatoire pour un endpoint custom en ≤ 15.1 ; ex. `'BOOLEAN'`, `'FLOAT'` |
| `failOnError` | `true` | 15.3+ | Littéral booléen |
| `modelParameters` | `null` (défauts du modèle) | 15.3+ | `named_struct('max_tokens', 100, 'temperature', 0.0)` ; **constant**, pas dépendant de la ligne ; `temperature` défaut **0.0** |
| `responseFormat` | — | 15.4 LTS+ | Modèles **chat** uniquement ; DDL (`'STRUCT<...>'`) ou JSON `text` / `json_object` / `json_schema` |
| `files` | — | — | Multimodal (`files => content`) : **JPEG et PNG** seulement |

### Nommage des endpoints
- La référence actuelle de `ai_query` et la page batch nomment les modèles hébergés **`system.ai.<modèle>`** (ex. `system.ai.meta-llama-3-3-70b-instruct`, `system.ai.llama-4-maverick`, `system.ai.gpt-oss-20b`), routés par Unity Gateway. La page de synthèse AI Functions parle encore de modèles « prefixed `databricks-` » (ex. `databricks-meta-llama-3-3-70b-instruct`). Reconnais les deux formes à l'examen.
- Modèles **externes** (OpenAI, Anthropic… derrière un endpoint externe) et **custom** (MLflow servi) : nom d'endpoint libre (`my-external-model-openai-chat`, `spam-classification-endpoint`).
- Pour le batch : modèles hébergés « batch-optimized », **pas** de provisioned throughput sauf modèle fine-tuné ; AI Functions gère le scaling batch.
- Requêtes vers des endpoints custom / externes : activées par défaut dans les régions supportées, désactivables par un admin dans *Manage previews* (erreur de permission sinon).

### Exemples
```sql
-- Foundation model sur une table
SELECT ticket_id,
       ai_query('system.ai.meta-llama-3-3-70b-instruct',
                'Return the product area of this ticket in one word: ' || body,
                modelParameters => named_struct('max_tokens', 10, 'temperature', 0.0)) AS area
FROM silver.tickets;

-- Modèle ML custom : requête STRUCT + type de retour
SELECT text, ai_query(endpoint => 'spam-classification-endpoint',
                      request  => named_struct('timestamp', ts, 'sender', from_number, 'text', text),
                      returnType => 'BOOLEAN') AS is_spam
FROM messages;

-- Sortie structurée (modèle chat)
SELECT ai_query('system.ai.gpt-oss-20b',
                'Extract title and authors: ' || abstract,
                responseFormat => 'STRUCT<paper:STRUCT<title:STRING, authors:ARRAY<STRING>>>') AS r
FROM research_papers;

-- Multimodal
SELECT path, ai_query('system.ai.llama-4-maverick', 'Describe this image.', files => content) AS caption
FROM READ_FILES('/Volumes/main/raw/images/', format => 'binaryFile');
```
- Encapsuler dans une **fonction UC** pour gouverner l'usage : `CREATE FUNCTION correct_grammar(text STRING) RETURNS STRING RETURN ai_query(...)` puis `GRANT EXECUTE ON FUNCTION ... TO ...`.
- Le prompt est une chaîne : la concaténation avec `||` / `concat` porte la donnée de la ligne ; ce sont les `modelParameters` qui doivent rester constants.

## Gérer les erreurs : failOnError, response et errorMessage

| `failOnError` | Type de retour | Ligne en erreur côté endpoint |
|---|---|---|
| `true` (défaut) | Réponse parsée (type du modèle / `returnType`) | **Toute la requête échoue** |
| `false` | `STRUCT<response, errorMessage>` | `response = NULL`, `errorMessage` renseigné ; les succès ont `errorMessage = NULL` |

- Avec `false`, une erreur **qui ne vient pas de l'endpoint** (ex. erreur de cast, de syntaxe) fait quand même échouer la requête.
- Avec `responseFormat` + `failOnError => false` : `response` contient la chaîne (`text`) ou une **chaîne JSON** (`json_object`, `json_schema`) à parser (`from_json` ou `parse_json`).
- Pattern production : table enrichie + table de rejeu.
```sql
CREATE OR REFRESH STREAMING TABLE silver_tickets_enriched AS
SELECT t.*,
       ai_query('system.ai.meta-llama-3-3-70b-instruct',
                concat('Return the product category of this ticket as one word: ', body),
                failOnError => false) AS category_raw          -- STRUCT<response, errorMessage>
FROM STREAM(bronze_tickets) t;

CREATE OR REFRESH MATERIALIZED VIEW tickets_to_retry AS
SELECT ticket_id, body, category_raw.errorMessage AS err
FROM silver_tickets_enriched WHERE category_raw.errorMessage IS NOT NULL;
```
- Les AI Functions gèrent des **retries** internes, mais pas à l'infini : les erreurs persistantes (limites de débit, timeouts, contenu refusé) remontent par ligne.
- Suivi d'exécution : le **query profile** (ouvert depuis le SQL editor) affiche une section *AI Query* : inférences réussies / échouées, temps total de requêtes (la doc cite DBR 16.1 ML+).

## Les fonctions spécialisées : ai_classify, ai_extract, ai_mask
### Panorama des fonctions spécialisées

| Fonction | Signature | Retour |
|---|---|---|
| `ai_analyze_sentiment` | `(content)` | `positive` / `negative` / `neutral` / `mixed` ; `NULL` si non détectable |
| `ai_classify` | `(content, labels [, options])` | v1.0 `STRING` ; v2.x `VARIANT` |
| `ai_extract` | `(content, labels ou schema [, options])` | v1.0 `STRUCT` ; v2.x `VARIANT` |
| `ai_mask` | `(content, labels [, options])` | v1.0 `STRING` ; v2.0 `VARIANT` |
| `ai_summarize` | `(content [, max_words])` | `STRING` ; **50 mots** par défaut, `0` = sans limite |
| `ai_translate` | `(content, to_lang)` | `STRING` |
| `ai_fix_grammar`, `ai_gen(prompt)`, `ai_similarity(a, b)` | — | `STRING` / score |
| `ai_parse_document` | `(content [, options])` | `VARIANT` (`document.pages`, `document.elements`, `error_status`, `metadata`) |
| Autres | `ai_forecast`, `ai_top_drivers`, `ai_embed` (Beta), `ai_detect_anomalies` (Beta), `ai_transcribe` (Beta), `vector_search` | — |

### ai_classify

| | v1.0 (legacy) | v2.0 / **v2.1 (recommandée)** |
|---|---|---|
| `content` | `STRING` | `STRING` ou `VARIANT` (sortie d'`ai_parse_document` / `ai_extract`) |
| `labels` | `ARRAY('a','b')` littéral, **2 à 20**, ≤ 50 caractères | Chaîne JSON : tableau ou objet `label → description`, **2 à 500**, ≤ 100 caractères ; peut venir d'une colonne Delta |
| Options | `version`, `instructions`, `multilabel` | + v2.1 : `enableConfidenceScores`, `enableRationales` |
| Retour | `STRING` (un des labels), `NULL` si non classable | `VARIANT` : `response` (labels), `metadata.version`, `error_message` |
| Contexte | < 128 000 tokens | jusqu'à 1 M tokens |

```sql
SELECT ai_classify(body, '{"billing": "Payment, invoice or refund", "bug": "Crash or error", "feedback": "Opinion"}',
                   MAP('version', '2.1', 'multilabel', 'false')) AS c
FROM silver.tickets;
-- c:response[0].value::string = label (v2.1 : chaque label est un objet {"value": ...})

SELECT ai_classify(body, ARRAY('bug', 'billing', 'feedback')) AS label FROM silver.tickets;   -- v1.0 -> STRING
```
- v2.0 → v2.1 **non compatible en sortie** (`response` = liste d'objets avec `value`).
- `content NULL` en v2.x → `VARIANT` non nul avec `response` et `error_message` `null` : tester `is_variant_null(c:response)`.
- Version par défaut : **déduite des types d'entrée, repli sur 1.0** ; **fixe `version` explicitement** en production (`'2.1'`, recommandée) : une montée de version change le type de retour.

### ai_extract
- v1.0 : `ai_extract(text, array('person', 'location'))` → `STRUCT` (une valeur par label).
- v2.x : schéma JSON simple (`'["invoice_id", "vendor_name"]'`) ou avancé (types `string`, `integer`, `number`, `boolean`, `enum`, `object`, `array`, `description`) → `VARIANT` ; v2.1 : `enableCitations`, `enableConfidenceScores`, `mode = precision`.
- Limites v2.x : **256 champs**, noms ≤ 150 caractères, **12 niveaux** d'imbrication, enum ≤ 500 valeurs, 1 M tokens ; mauvais type → erreur dans le résultat.
- Ni `ai_classify` ni `ai_extract` ne s'utilisent dans une **vue** (doc).

### ai_mask

| | v1.0 (défaut, Public Preview) | v2.0 (Beta, recommandée pour du neuf) |
|---|---|---|
| Activation | — | `options => map('version', '2.0')` + preview *Ai Mask V2* activée par un admin |
| Entrée | `labels` libres (`array('person', 'email')`), 1 à 20 | `classifiers` système (`NAME`, `EMAIL_ADDRESS`, `US_SSN`, `IBAN_CODE`…), 18 par défaut, 90 au total |
| Jeton | `[MASKED]` | `[NAME]`, `[NAME_1]`, `[NAME_2]`… |
| Retour | `STRING` | `VARIANT` (`:response::string`) |
| Erreur ligne | `NULL` | `response = NULL` + `error_message` |

- Sans l'option `version`, des noms de classifiers passés en argument sont traités comme des **labels v1.0** (`[MASKED]`).
- Un `response` nul **ne signifie pas** « pas de donnée sensible » : filtrer sur `error_message`. Angle conformité (détection / masquage PII dans un pipeline, masques de colonnes) : [05 — Pipeline PII](../06-security-compliance/05-pipeline-pii.md).

### ai_parse_document → ai_extract
```sql
WITH parsed AS (
  SELECT path, ai_parse_document(content, map('version', '2.0')) AS doc
  FROM READ_FILES('/Volumes/finance/raw/invoices/', format => 'binaryFile'))
SELECT path,
       ai_extract(doc, '{"invoice_id": {"type": "string"}, "total": {"type": "number"}}',
                  map('version', '2.1', 'instructions', 'Vendor invoices.')) AS inv
FROM parsed;
```
- `ai_parse_document` : entrée **BINARY** ; PDF, JPG/PNG, TIFF, DOC/DOCX, PPT/PPTX ; **≤ 500 pages** (sinon `pageRange`), **≤ 100 Mo** ; DBR **17.3+** ; options `imageOutputPath`, `descriptionElementTypes`, `pageRange` ; coûts sous `AI_FUNCTIONS`.

## Prérequis et statut des fonctions

| Contexte | AI Functions |
|---|---|
| SQL warehouse **Classic** | **Non disponible** |
| SQL warehouse **Pro** / **Serverless** | Oui |
| Serverless compute (notebooks, jobs, pipelines) | Oui |
| Cluster classique | Minimum actuel DBR **15.4 LTS**, qui passera à **17.3 LTS** (18.2+ recommandé) |
| Workspace | Région supportant Model Serving / l'inférence batch des AI Functions ; ESC : vérifier la conformité régionale |
| Endpoint | `CAN QUERY` pour celui qui définit la requête |

- Utilisables en SQL, notebooks, **Lakeflow pipelines**, jobs et **Structured Streaming**. Tâche de job *AI Function* (Beta) et API asynchrone (Beta) pour `ai_parse_document`, `ai_extract`, `ai_classify`.
- **UDF Python + `requests`** vers un endpoint : pas de gouvernance UC, pas de parallélisation / retries gérés, sérialisation Python → mauvaise réponse face à `ai_query`.

### Statut, versions et DBR minimum (état de la doc au 21/12/2026)

| Fonction | Statut | Version sans option `version` | DBR minimum |
|---|---|---|---|
| `ai_query` | Aucune mention de preview sur la page de référence | — | 15.4 LTS+ |
| `ai_classify`, `ai_extract` | **GA** depuis le 11 juin 2026 ; v1.0 = interface legacy | Déduite des types d'entrée, **repli sur 1.0** | 15.4 LTS+ |
| `ai_mask` | **Public Preview** (v1.0) ; v2.0 en **Beta** | **1.0** | 15.4 LTS+ |
| `ai_analyze_sentiment`, `ai_summarize` | **Public Preview** | — | 15.4 LTS+ |
| `ai_parse_document` | Pas de statut sur la page de référence | Schéma de sortie `'2.0'` | **17.3+** (serverless : environnement 3+) |

- Historique `ai_classify` / `ai_extract` : signatures v2 en Public Preview le 27 mars 2026, GA le 11 juin 2026 (description des labels, multilabel, schéma imbriqué, citations, scores de confiance).
- Version par défaut : ne dis pas « v1.0 par défaut » pour `ai_classify` / `ai_extract`. Les exemples v1.0 de la doc passent un `ARRAY` de labels sans option ; les exemples à labels JSON sans option renvoient `metadata.version = 2.0`. Seul `ai_mask` tourne toujours en v1.0 sans option.
- Pour toutes les AI Functions, la doc annonce que **17.3 LTS** deviendra le minimum (sans date) et recommande **18.2+**.
- Paramètres d'`ai_query` : `returnType` facultatif dès 15.2, `failOnError` et `modelParameters` dès 15.3, `responseFormat` dès 15.4 LTS.

## Où placer l'inférence : une streaming table, une inférence par ligne
### Comparaison des objets Lakeflow

| Objet Lakeflow | Comportement avec une fonction IA | Verdict |
|---|---|---|
| **Streaming table** (`FROM STREAM(...)`) | Chaque nouvelle ligne source traitée **une fois** | Recommandé pour l'enrichissement |
| Materialized view | Le refresh incrémental refuse les fonctions non déterministes (sauf fonctions de temps dans un `WHERE`) ; une fonction IA y est traitée comme telle → risque de **recalcul complet** et de ré-inférence de l'historique | À éviter |
| Vue temporaire | Recalculée à chaque lecture | À éviter |

```python
from pyspark import pipelines as dp
from pyspark.sql import functions as F

@dp.table(comment="Tickets enrichis, une inférence par ticket")
@dp.expect("sentiment_found", "sentiment IS NOT NULL")
def silver_tickets_enriched():
    return (spark.readStream.table("bronze_tickets")
            .withColumn("sentiment", F.expr("ai_analyze_sentiment(body)"))
            .withColumn("area", F.expr("""ai_classify(body, '["billing","bug","feedback"]', map('version','2.1'))""")))
```
### Bonnes pratiques batch
- **Soumettre tout le dataset dans une seule requête** : découper en lots manuels (boucle de 1 000 lignes) **réduit** le débit.
- Choisir un modèle hébergé **optimisé batch** ; `failOnError => false` sur les gros volumes.
- Réduire l'entrée : filtrer les lignes inutiles, tronquer les textes, `max_tokens` bas, `temperature` 0 pour la reproductibilité.
- Les performances ne passent pas linéairement de très petits à très gros volumes (doc).

### Coûts

| `system.billing.usage` | Fonctions |
|---|---|
| `billing_origin_product = 'MODEL_SERVING'`, `product_features.model_serving.offering_type = 'BATCH_INFERENCE'` | `ai_query`, `ai_embed`, `ai_similarity`, `ai_analyze_sentiment`, `ai_summarize`, `ai_translate`, `ai_fix_grammar`, `ai_mask` |
| `billing_origin_product = 'AI_FUNCTIONS'` (filtre `product_features.ai_functions.ai_function`) | `ai_classify`, `ai_extract`, `ai_parse_document`, `ai_search`… |
| Pas d'inférence séparée | `ai_forecast`, `ai_detect_anomalies`, `ai_predict_class`, `ai_predict_value`, `ai_top_drivers` (compute de la requête) |

- Le compute qui exécute la requête est **toujours** facturé en plus. Attribution : jointure avec `system.workflow.jobs`, `system.lakeflow.pipelines`, `system.compute.warehouses` (voir [01 — Tables système](../04-monitoring-alerting/01-tables-systeme.md)).

## Évaluer la qualité d'un agent IA (objectif léger de la section 4)
L'objectif officiel est en section 4 : « Use Databricks Lakehouse alerts to monitor […] AI agent quality […] ». L'examen teste donc surtout l'**alerte** ; il faut savoir d'où vient le score de qualité. La chaîne : **traces MLflow → scorers (juges LLM ou code) → feedback attaché à chaque trace → alerte SQL sur un taux** (alerte : [04 — Alertes SQL](../04-monitoring-alerting/04-alertes-sql.md)).

### En développement : mlflow.genai.evaluate
```python
import mlflow
from mlflow.genai.scorers import RelevanceToQuery, Safety, Correctness

results = mlflow.genai.evaluate(
    data=eval_dataset,        # lignes {inputs, expectations} ; EvaluationDataset, liste de dicts ou DataFrame
    predict_fn=my_agent,      # point d'entrée de l'agent, appelé avec **inputs
    scorers=[RelevanceToQuery(), Safety(), Correctness()])   # Correctness lit les expectations
```
- Dataset : `inputs` (obligatoire), `expectations` (vérité terrain, facultative), `outputs` / `trace` seulement si l'on évalue des réponses déjà produites (« answer sheet », sans `predict_fn`).
- Résultat : un **evaluation run** dans l'expérience MLflow, avec une trace par ligne annotée par chaque juge ; on compare deux versions de l'agent run contre run. Prérequis : `mlflow[databricks]>=3.1.0`.
- MLflow 3 remplace l'ancienne Mosaic AI Agent Evaluation (MLflow 2) : `mlflow.evaluate()` devient `mlflow.genai.evaluate()`, et les juges ne sont plus choisis automatiquement.

### Les juges LLM et leurs critères

| Juge (scorer prédéfini) | Ce qu'il vérifie | Vérité terrain requise |
|---|---|---|
| `RelevanceToQuery` | La réponse traite la question posée | Non |
| `Safety` | Pas de contenu nuisible ou toxique | Non |
| `RetrievalGroundedness` | La réponse s'appuie sur le contexte récupéré (hallucination) | Non |
| `RetrievalRelevance` | Le contexte récupéré concerne la question | Non |
| `Correctness` | La réponse concorde avec la réponse de référence | **Oui** (`expectations`) |
| `RetrievalSufficiency` | Le contexte contient les faits de la réponse de référence | **Oui** |
| `Guidelines` | Respect de critères écrits en langage naturel (ton, format, périmètre) | Non |
| `ToolCallCorrectness` / `ToolCallEfficiency` | Appels d'outils pertinents / sans redondance | Oui / Non |

- Variantes : `ExpectationsGuidelines` (critères propres à chaque exemple), juges **multi-tours** sur une conversation (`ConversationCompleteness`, `UserFrustration`…), **juges LLM personnalisés** ou **scorers en code Python** quand les juges prédéfinis ne suffisent pas.

### En production : monitoring puis alerte
- Les mêmes scorers tournent sur un **échantillon du trafic** (Beta) : `Safety().register(name="safety")` puis `.start(sampling_config=ScorerSamplingConfig(sample_rate=0.7))`.
- Un job évalue les scorers actifs toutes les **15 min** par défaut (réglable de 1 à 60 min) ; **20 scorers** au plus par expérience ; les évaluations s'attachent aux traces (onglet *Traces*, dashboards de monitoring).
- L'alerte Lakehouse interroge ces résultats (taux de réponses jugées correctes ou sûres) et notifie sous un seuil : voir [04 — Alertes SQL](../04-monitoring-alerting/04-alertes-sql.md).
- À ne pas confondre : `ai_query` **produit** des inférences dans un pipeline ; MLflow **juge** la qualité des réponses d'un agent.

## Tableaux de comparaison / de décision

| Besoin | Réponse |
|---|---|
| Sentiment, résumé, traduction, masquage | Fonction spécialisée |
| Catégoriser en labels connus | `ai_classify` (v2.1, labels avec descriptions) |
| Champs structurés depuis du texte / PDF | `ai_parse_document` → `ai_extract` |
| Prompt libre, modèle précis, modèle custom ML | `ai_query` |
| Sortie JSON contrainte d'un LLM | `ai_query` + `responseFormat` (modèle chat) |
| Ne pas casser le batch sur quelques erreurs | `failOnError => false` + table de rejeu |
| Historique + flux quotidien, coût minimal | Streaming table |
| Requête sur warehouse Classic | Passer en Pro / Serverless |
| Mesurer la qualité des réponses d'un agent | `mlflow.genai.evaluate` + juges LLM ; en production, scorers sur échantillon + alerte SQL |

## Pièges d'examen
- UDF Python appelant l'endpoint avec `requests` au lieu d'`ai_query` / d'une fonction spécialisée.
- `ai_query` sur un SQL warehouse **Classic** : indisponible.
- `modelParameters` calculés par ligne : doivent être constants.
- `responseFormat` sur un modèle non chat (embedding, custom ML) : non supporté.
- Lots manuels de N lignes « pour aller plus vite » : moins de débit.
- `ai_query` dans une MV sur toute la table historique : ré-inférences et coût répétés → streaming table.
- Croire que `failOnError => false` renvoie un `NULL` muet : c'est un `STRUCT` avec `errorMessage`.
- Croire que `failOnError => false` absorbe toute erreur : seules les erreurs d'endpoint par ligne.
- Laisser `ai_classify` / `ai_extract` sans `version` : le type de retour dépend de la version déduite.
- `ai_mask` v2.0 sans `map('version','2.0')` : traité en v1.0 (`[MASKED]`).
- Dire que `ai_classify` / `ai_extract` sont « v1.0 par défaut » : la version est déduite des types d'entrée (repli 1.0).
- Évaluer un agent avec `ai_query` ou une UDF maison : la réponse attendue est `mlflow.genai.evaluate` + juges LLM, puis une alerte SQL.
- `Correctness` sans réponses de référence (`expectations`) : ce juge en a besoin ; `RelevanceToQuery`, `Safety`, `Guidelines` non.

## Questions flash
1. Quelle famille de fonctions IA la doc recommande-t-elle d'essayer en premier ?
<details><summary>Réponse</summary>

Les fonctions spécialisées (task-specific) ; `ai_query` quand aucune ne convient.
</details>

2. Type de retour de `ai_query(..., failOnError => false)` ?
<details><summary>Réponse</summary>

`STRUCT` avec `response` (null en cas d'erreur d'endpoint) et `errorMessage` (null en cas de succès).
</details>

3. Valeur par défaut de `temperature` dans `modelParameters` ?
<details><summary>Réponse</summary>

0.0.
</details>

4. Sur quels types de SQL warehouse les AI Functions ne sont-elles pas disponibles ?
<details><summary>Réponse</summary>

Classic.
</details>

5. Permission requise sur l'endpoint pour `ai_query` ?
<details><summary>Réponse</summary>

`CAN QUERY`.
</details>

6. Différence de retour entre `ai_classify` v1.0 et v2.x ?
<details><summary>Réponse</summary>

v1.0 : `STRING` (un label d'un `ARRAY` de 2 à 20) ; v2.x : `VARIANT` (`response`, `metadata`, `error_message`), labels JSON de 2 à 500.
</details>

7. Jeton de remplacement de `ai_mask` v1.0 et v2.0 ?
<details><summary>Réponse</summary>

v1.0 : `[MASKED]` ; v2.0 : nom du classifier, ex. `[NAME]`, `[EMAIL_ADDRESS_1]`.
</details>

8. Limites d'`ai_parse_document` ?
<details><summary>Réponse</summary>

Entrée `BINARY`, 500 pages et 100 Mo max, DBR 17.3+.
</details>

9. Pourquoi enrichir dans une streaming table plutôt qu'une MV ?
<details><summary>Réponse</summary>

Chaque ligne source n'est inférée qu'une fois ; une MV avec fonction non déterministe risque un recalcul complet à chaque refresh.
</details>

10. Où suivre le coût de `ai_classify` ?
<details><summary>Réponse</summary>

`system.billing.usage` avec `billing_origin_product = 'AI_FUNCTIONS'`.
</details>

11. Quel juge MLflow vérifie qu'une réponse s'appuie sur le contexte récupéré, et lequel exige une réponse de référence ?
<details><summary>Réponse</summary>

`RetrievalGroundedness` (hallucination) ; `Correctness` exige des `expectations` (vérité terrain).
</details>

12. Version de `ai_mask` sans option `version`, et statut de `ai_classify` en décembre 2026 ?
<details><summary>Réponse</summary>

`ai_mask` tourne en v1.0 (Public Preview) ; `ai_classify` est GA depuis le 11 juin 2026.
</details>

## Sources
- https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_query — syntaxe, paramètres, défauts, versions DBR, `failOnError`, `system.ai.*`, `CAN QUERY`, Classic exclu
- https://docs.databricks.com/aws/en/large-language-models/ai-functions — familles, recommandation, prérequis, facturation (`MODEL_SERVING` / `AI_FUNCTIONS`), pipelines, batch, préfixe `databricks-`
- https://docs.databricks.com/aws/en/large-language-models/ai-query — batch : modèles `system.ai`, une seule requête, `failOnError => false`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_classify — v1.0 / v2.0 / v2.1, limites de labels, options, version par défaut
- https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_extract — schémas, limites v2.x, chaînage avec `ai_parse_document`
- https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_mask — v1.0 / v2.0, classifiers, jetons, erreurs
- https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_parse_document — formats, 500 pages, 100 Mo, DBR 17.3
- https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_summarize — 50 mots, 0 = sans limite
- https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_analyze_sentiment — quatre valeurs
- https://docs.databricks.com/aws/en/ldp/incremental-refresh — fonctions non déterministes et refresh incrémental
- https://docs.databricks.com/aws/en/release-notes/product/2026/june — `ai_classify` et `ai_extract` GA (11 juin 2026) ; https://docs.databricks.com/aws/en/release-notes/product/2026/march — signatures v2 en Public Preview (27 mars 2026)
- https://www.databricks.com/sites/default/files/2026-10/Databricks-Certified-Data-Engineer-Professional-Exam-Guide-9-Oct-2026.pdf — libellé de l'objectif « AI agent quality » (section 4)
- https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/concepts/eval-harness — `mlflow.genai.evaluate`, champs du dataset, evaluation run
- https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/concepts/judges/ — juges prédéfinis et vérité terrain
- https://docs.databricks.com/aws/en/mlflow3/genai/eval-monitor/production-monitoring — monitoring de production (Beta), 15 min, 20 scorers
- https://docs.databricks.com/aws/en/mlflow3/genai/agent-eval-migration — passage d'Agent Evaluation (MLflow 2) à MLflow 3
