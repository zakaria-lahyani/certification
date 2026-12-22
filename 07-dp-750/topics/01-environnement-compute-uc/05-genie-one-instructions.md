# Genie One : instructions et découverte des données — DP-750
> Fiche détaillée du sujet « Genie One » de [01 — Environnement Azure Databricks](../01-environnement-compute-uc.md). Objectif(s) officiel(s) : **Configure Genie One instructions for data discovery**.

## L'essentiel en 5 lignes
- Principe : Genie One répond en langage naturel à partir de **Genie Agents** et de métadonnées UC ; on améliore ses réponses par des **instructions**, pas par des droits.
- **Genie One** (ex-*Databricks One*) = interface des métiers ; **Genie Agents** (ex-*Genie Spaces*) = espaces configurés par les data teams ; **Genie Code** = assistant des développeurs.
- Instructions de workspace pour le chat Genie One : fichier **`/Workspace/.genie_workspace_instructions.md`**, moins de **20 000** caractères, partagé en **CAN VIEW**.
- Instructions d'un Genie Agent : texte général, **exemples SQL** (paramétrés = réponses vérifiées), fonctions SQL UC, jointures, expressions SQL ; **100** instructions et **200** snippets au plus.
- Les requêtes tournent **sous l'identité de l'utilisateur** : privilèges UC, row filters et column masks s'appliquent ; une instruction ne contourne jamais un droit.

## La famille Genie et le vocabulaire

| Nom actuel | Ancien nom | Pour qui | Rôle |
|---|---|---|---|
| **Genie One** | Databricks One | Utilisateurs métier | Point d'entrée unique : chat, dashboards AI/BI, Genie Agents, apps, tables partagés avec eux |
| **Genie Agents** | Genie Spaces | Analystes et data teams | Espace de domaine : tables, métriques, règles métier et exemples SQL qui alimentent les réponses |
| **Genie Code** | (assistant) | Développeurs | Assistant de code dans notebooks, pipelines, dashboards |
| **Unity Ontology** | — | Toute la famille | Couche de contexte métier partagée ; Genie One n'en utilise que ce qui vient d'actifs visibles par l'utilisateur |

- Genie One existe au niveau **workspace** et au niveau **compte** (vue sur tous les workspaces, sans RBAC de rôles).
- Accès workspace : au moins un entitlement **Consumer access**, **Databricks SQL access** ou **Workspace access**. Créer un Genie Agent exige l'entitlement **Databricks SQL** (Consumer access ne suffit pas).
- Le chat exige **CAN USE** sur au moins un SQL warehouse ; le compute **Auto** choisit un warehouse disponible.
- Facturation : Genie One et Genie Agents sont gratuits pour les utilisateurs jusqu'au **31 janvier 2027** ; l'usage par des **service principals** est facturé.

## Comment le chat Genie One trouve la réponse
1. Il cherche un **Genie Agent** pertinent pour la question.
2. S'il en trouve un, il répond avec cet agent (ses tables, ses exemples, ses instructions).
3. Sinon, il cherche des **actifs de données** pertinents (tables, metric views, dashboards, requêtes) et écrit le SQL lui-même.
4. Il cite ses sources ; il ne trouve, ne cite et n'ouvre que les actifs que l'utilisateur a le droit de voir.

Conséquence pour l'examen : pour une **bonne découverte**, on agit à trois niveaux :
- les **instructions de workspace** du chat (conventions globales) ;
- les **Genie Agents** de domaine, bien décrits et curés ;
- les **métadonnées Unity Catalog** (commentaires, tags, certification, clés), lues par tous les agents.

## Niveau 1 : les instructions de workspace du chat Genie One
### Mise en place
1. Un **workspace admin** crée un fichier Markdown à ce chemin exact :

```text
/Workspace/.genie_workspace_instructions.md
```

2. Il le **partage** : clic droit → **Share** → groupe `All account users` en **CAN VIEW**.

### Règles

| Règle | Détail |
|---|---|
| Portée | Toutes les conversations de **chat** du workspace ; **pas** les Genie Agents ni Genie Code |
| Lecture | Avec les permissions de l'**utilisateur qui chatte** : sans CAN VIEW sur le fichier, il n'a pas les instructions, et aucune erreur ne s'affiche |
| Délai | Les modifications arrivent en général en **30 secondes** |
| Taille | Moins de **20 000** caractères ; au-delà, rien n'est utilisé |
| Format | Markdown : titres pour regrouper, puces pour séparer les consignes |

### Instructions sensibles à l'utilisateur
- Ajouter en tête : `Load the user's info to get their group memberships`, puis décrire le comportement par groupe.
- Ces consignes **personnalisent** les réponses ; elles **ne remplacent pas** les permissions Unity Catalog.

```markdown
# Business terminology
- "CA" means net revenue: use the metric view sales_prod.gold.revenue_metrics.
- Fiscal year starts on February 1.
- Prefer certified tables; never use tables in *_dev catalogs.

# User-aware behavior
- Load the user's info to get their group memberships.
- If the user belongs to the Finance group, include gross margin in financial summaries.
- If the user belongs to the Sales group, include bookings and pipeline in performance summaries.
```

### Ne pas confondre avec les instructions de Genie Code

| Fichier | Produit | Qui l'écrit | Portée |
|---|---|---|---|
| `/Workspace/.genie_workspace_instructions.md` | **Genie One** (chat) | Workspace admin | Chat du workspace |
| `/Workspace/.assistant_workspace_instructions.md` | **Genie Code** | Workspace admin | Genie Code dans tout le workspace |
| `/Users/<utilisateur>/.assistant_instructions.md` | **Genie Code** | Chaque utilisateur | Ses propres interactions |
| `AGENTS.md`, `CLAUDE.md` | **Genie Code** | Développeurs | Dossiers du workspace, lus automatiquement |

Les fichiers Genie Code sont aussi limités à 20 000 caractères ; les instructions de workspace priment en général sur celles de l'utilisateur.

## Niveau 2 : configurer un Genie Agent
### Prérequis et limites

| Élément | Valeur |
|---|---|
| Données | Enregistrées dans UC ; **50** tables, vues ou metric views au plus |
| Compute | SQL warehouse **pro ou serverless** (serverless recommandé) ; l'auteur a CAN USE ; ses identifiants de **compute** sont embarqués |
| Accès aux données | Toujours évalué avec les droits **UC de l'utilisateur final** ; il lui faut `SELECT` sur **toutes** les tables et vues attachées |
| Capacité | **200 000** conversations par agent, **10 000** messages par conversation |
| Instructions | **100** par agent : chaque exemple SQL, chaque fonction SQL et le bloc d'instructions générales comptent pour une |
| Knowledge store | **200** snippets : descriptions de tables, jointures, expressions SQL |
| Sous-agents (Beta) | 50 au plus, 5 niveaux |

### Les types de contexte, du plus fiable au plus global

| Contexte | Où (*Configure*) | Usage |
|---|---|---|
| **Exemples SQL** (recommandé) | *Examples* | La question type en titre + la requête qui y répond ; Genie la réutilise ou s'en inspire |
| **Exemples paramétrés** | *Examples* → *Add parameter* (`:param`) | Réponse **vérifiée** (*trusted asset*) quand le texte exact est utilisé |
| **Fonctions SQL UC** | *Examples* | Logique complexe ou cachée ; l'utilisateur a besoin d'`EXECUTE` ; réponse vérifiée |
| **Expressions SQL** | *Examples* → *Filter*, *Measure*, *Field* | Définir un KPI, un filtre métier, un champ calculé, avec synonymes |
| **Jointures** | *Examples* → *Joins* | Condition et cardinalité (*Many to one*, *One to many*, *One to one*) |
| **Métadonnées locales** | *Sources* → table | Description propre à l'agent, synonymes de colonnes, colonnes masquées |
| **Prompt matching** | *Sources* → colonne → *Advanced* | *Format assistance* et *Entity matching* (valeurs réelles, ex. `FL` pour « Florida ») |
| **Instructions générales** | *Text* | Seulement ce qui vaut pour **toutes** les questions (exercice fiscal, format, langue) |

- Règle de la doc : une consigne qui ne concerne qu'une partie des questions va dans un **exemple SQL**, une **fonction** ou un **commentaire de table**, pas dans le texte général.
- Une expression SQL donne des résultats plus constants qu'une instruction en texte, car Genie applique la logique telle qu'elle est écrite.
- Éviter les consignes contradictoires : Genie n'est pas déterministe.
- Entity matching : colonnes **texte** seulement, **120** colonnes au plus, **1 024** valeurs distinctes par colonne, **127** caractères par valeur. Une table avec **row filter** est exclue du prompt matching ; avec **column mask**, seules les colonnes masquées sont exclues.
- **Knowledge mining** : les clés primaires et étrangères déclarées dans UC deviennent automatiquement des jointures de l'agent.

### Partager et certifier
- ACL d'un Genie Agent : **CAN VIEW / CAN RUN** (poser des questions), **CAN EDIT** (instructions, tables, questions types), **CAN MANAGE** (monitoring, droits, conversations des autres, suppression).
- **Agent Overview** : *Prepare context* → *Evaluation* (au moins **5** questions de benchmark, **80 %** de bonnes réponses) → *Ready*.
- Certifier un agent : tag gouverné **`system.certification_status`** (*Certified* ou *Deprecated*), permission **ASSIGN** sur ce tag.
- Restreindre les lignes par utilisateur dans un même agent : **row filters et column masks** UC, pas des instructions.

## Niveau 3 : les métadonnées UC qui servent la découverte
- **Commentaires** de tables et colonnes : Genie et la recherche les lisent ; la description de table de l'agent part du commentaire UC (bouton *Reset* pour y revenir). Détail : [DE Pro — Commentaires](../../../02-databricks-de-professional/topics/07-governance/01-commentaires.md).
- **`BROWSE`** sur le catalogue pour `All account users` : on découvre les métadonnées sans lire les données, et on peut demander l'accès. Détail : [DE Pro — Découverte](../../../02-databricks-de-professional/topics/07-governance/04-decouverte.md).
- **Certification** des tables et des agents (tag `system.certification_status`) : signale aux utilisateurs les actifs de confiance ; on peut filtrer la recherche par statut.
- **Metric views** : une définition unique d'un KPI que Genie One, Genie Code et les dashboards partagent.
- Tables **fédérées** : les commentaires synchronisés depuis la source (ex. OneLake) servent aussi de contexte (à vérifier pour chaque source).

## Gouvernance et sécurité de Genie One
- Pas de système de permission propre : la requête SQL tourne **en tant qu'utilisateur** ; privilèges UC, row filters, column masks et workspace-catalog bindings s'appliquent.
- **Rôles (RBAC)** au niveau workspace : quand un utilisateur endosse un rôle, Genie One n'utilise que les données du rôle. Non disponible en Genie One de niveau compte.
- **Traces** : si un workspace admin active le tracing Genie, prompts, réponses et résultats d'outils (dont résultats de requêtes) sont copiés dans la table de traces unifiée de Unity Gateway ; supprimer une conversation ne supprime pas ses traces.
- Cross-workspace (niveau compte) : un catalogue **lié** à un workspace n'est pas accessible dans le chat multi-workspaces.

## Exemple de bout en bout : rendre le domaine Ventes découvrable
Étape 1 — Métadonnées UC lisibles par Genie et la recherche :

```sql
COMMENT ON TABLE sales_prod.gold.orders IS 'One row per customer order. Amounts in EUR, net of VAT.';
ALTER TABLE sales_prod.gold.orders ALTER COLUMN region COMMENT 'Sales region code: EMEA, AMER, APAC';

-- Clés déclarées : Genie les transforme en jointures (knowledge mining)
ALTER TABLE sales_prod.gold.customers ADD CONSTRAINT customers_pk PRIMARY KEY (customer_id);
ALTER TABLE sales_prod.gold.orders ADD CONSTRAINT orders_customers_fk
  FOREIGN KEY (customer_id) REFERENCES sales_prod.gold.customers;

-- Découverte sans lecture des données
GRANT BROWSE ON CATALOG sales_prod TO `account users`;
-- Lecture réelle pour les utilisateurs du futur Genie Agent
GRANT USE CATALOG ON CATALOG sales_prod TO `grp-sales-analysts`;
GRANT USE SCHEMA, SELECT ON SCHEMA sales_prod.gold TO `grp-sales-analysts`;
```

Étape 2 — Une fonction SQL UC comme *trusted asset* :

```sql
CREATE OR REPLACE FUNCTION sales_prod.gold.revenue_by_region(p_year INT)
RETURNS TABLE (region STRING, revenue DECIMAL(18,2))
COMMENT 'Net revenue per region for a fiscal year'
RETURN
  SELECT region, SUM(amount) AS revenue
  FROM sales_prod.gold.orders
  WHERE year(order_date) = p_year
  GROUP BY region;

GRANT EXECUTE ON FUNCTION sales_prod.gold.revenue_by_region TO `grp-sales-analysts`;
```

Étape 3 — Le Genie Agent « Sales » : ajouter `orders`, `customers` et la fonction ; un SQL warehouse serverless ; une mesure *Net revenue* (expression SQL) ; deux exemples SQL dont un paramétré ; un bloc d'instructions générales court (exercice fiscal, arrondis) ; entity matching sur `region`.

Étape 4 — Évaluer (au moins 5 benchmarks, 80 % de bonnes réponses), certifier, partager en CAN RUN au groupe.

Étape 5 — Dans `/Workspace/.genie_workspace_instructions.md`, une ligne qui oriente le chat : « For sales questions, prefer the certified Sales Genie agent. »

Ce qui se passe ensuite : quand un commercial pose une question au chat Genie One, celui-ci trouve d'abord l'agent Sales, répond avec ses exemples et sa mesure, et exécute le SQL sous l'identité du commercial (un row filter sur `region` s'appliquerait).

## Tableaux de comparaison / de décision

| Besoin | Réponse |
|---|---|
| Tous les chats doivent utiliser le vocabulaire maison et l'exercice fiscal | `/Workspace/.genie_workspace_instructions.md`, partagé en CAN VIEW |
| Les financiers doivent voir la marge, les commerciaux le pipeline | Instructions **user-aware** (groupes) dans ce fichier |
| « Chiffre d'affaires » mal calculé par un agent | **Expression SQL** de type *Measure*, ou metric view |
| Une question fréquente doit donner une réponse garantie | **Exemple SQL paramétré** ou **fonction SQL** (trusted asset) |
| Genie écrit `ILIKE '%Florida%'` alors que la colonne contient `FL` | **Entity matching** sur la colonne |
| Genie joint mal deux tables | Jointure définie dans l'agent, ou PK/FK dans UC |
| Un commercial ne doit voir que sa région | **Row filter** UC, pas une instruction |
| Les instructions ne s'appliquent pas à certains utilisateurs | Ils n'ont pas **CAN VIEW** sur le fichier |
| Les règles de code Python de l'équipe dans l'assistant | `.assistant_workspace_instructions.md` (Genie Code) |

## Pièges d'examen
- Croire que le fichier d'instructions de workspace modifie les Genie Agents ou Genie Code : il ne concerne que le **chat** Genie One.
- Oublier de partager le fichier : les utilisateurs sans CAN VIEW n'ont pas les instructions, sans message d'erreur.
- Écrire un fichier de plus de 20 000 caractères : le surplus est ignoré.
- Utiliser une instruction pour **restreindre l'accès** aux données : seuls les grants, row filters et column masks protègent.
- Tout mettre dans les instructions générales d'un agent au lieu d'exemples SQL, de fonctions ou de commentaires.
- Donner Consumer access à un analyste qui doit **créer** un Genie Agent : il faut Databricks SQL access.
- Attacher une table à un agent alors que des utilisateurs n'ont pas `SELECT` dessus : ils ne peuvent plus envoyer de messages à l'agent.
- Choisir un warehouse **classic** pour un Genie Agent : pro ou serverless.
- Confondre `.genie_workspace_instructions.md` (Genie One) et `.assistant_workspace_instructions.md` (Genie Code).

## Questions flash
1. Quel est l'ancien nom de Genie One ? Et des Genie Agents ?
<details><summary>Réponse</summary>

Databricks One ; Genie Spaces.
</details>

2. Chemin du fichier d'instructions de workspace du chat Genie One ?
<details><summary>Réponse</summary>

`/Workspace/.genie_workspace_instructions.md`.
</details>

3. À qui partager ce fichier et avec quelle permission ?
<details><summary>Réponse</summary>

Au groupe `All account users` (ou aux utilisateurs visés), en CAN VIEW.
</details>

4. Limite de taille de ce fichier ?
<details><summary>Réponse</summary>

Moins de 20 000 caractères ; au-delà, les instructions ne sont pas utilisées.
</details>

5. Quelle phrase rend les instructions sensibles aux groupes de l'utilisateur ?
<details><summary>Réponse</summary>

`Load the user's info to get their group memberships`, placée avant les consignes par groupe.
</details>

6. Combien d'instructions et de snippets de knowledge store un Genie Agent accepte-t-il ?
<details><summary>Réponse</summary>

100 instructions et 200 snippets.
</details>

7. Qu'est-ce qu'un *trusted asset* ?
<details><summary>Réponse</summary>

Un exemple SQL paramétré ou une fonction SQL UC ; quand Genie l'utilise, la réponse est marquée vérifiée.
</details>

8. Quel compute pour un Genie Agent, et sous quelle identité les données sont-elles lues ?
<details><summary>Réponse</summary>

Un SQL warehouse pro ou serverless (identifiants de compute de l'auteur embarqués) ; les données sont lues avec les droits UC de l'utilisateur final.
</details>

9. Quelle permission faut-il pour utiliser le chat Genie One ?
<details><summary>Réponse</summary>

Un entitlement (Consumer access, Databricks SQL access ou Workspace access) et CAN USE sur au moins un SQL warehouse.
</details>

10. Quel tag gouverné marque un Genie Agent comme certifié ?
<details><summary>Réponse</summary>

`system.certification_status`, qui exige la permission ASSIGN sur le tag.
</details>

## Points non confirmés
- Le guide d'étude dit « Genie One instructions » sans préciser s'il vise le fichier de workspace du chat ou les instructions des Genie Agents : la fiche couvre les deux (à vérifier avec l'évaluation d'entraînement Microsoft).
- Le statut (Beta ou GA) des instructions de workspace de Genie One n'est pas affiché sur la page consultée (à vérifier).
- L'exemple de bout en bout (noms, fonction, consigne « prefer the certified Sales Genie agent ») est illustratif : la doc ne dit pas comment le chat arbitre entre plusieurs agents à part la pertinence (à vérifier). La clé primaire suppose une colonne `customer_id` `NOT NULL`.
- Les fonctionnalités Genie évoluent vite : la version traduite de l'examen peut garder les anciens noms (Databricks One, Genie spaces).

## Sources
- https://learn.microsoft.com/en-us/azure/databricks/genie/ — famille Genie (One, Agents, Code), Unity Ontology, gratuité jusqu'au 31 janvier 2027 sauf service principals
- https://learn.microsoft.com/en-us/azure/databricks/genie-one/ — Genie One, ancien nom Databricks One, requêtes exécutées en tant qu'utilisateur
- https://learn.microsoft.com/en-us/azure/databricks/genie-one/chat — fonctionnement du chat, CAN USE sur un warehouse, compute Auto
- https://learn.microsoft.com/en-us/azure/databricks/genie-one/workspace-instructions — chemin du fichier, partage CAN VIEW, 30 s, 20 000 caractères, chat seulement, instructions user-aware
- https://learn.microsoft.com/en-us/azure/databricks/genie-one/admin-guide — gouvernance, RBAC, traces
- https://learn.microsoft.com/en-us/azure/databricks/genie-one/enable-genie-one — entitlements, niveau compte, catalogues liés exclus du chat multi-workspaces
- https://learn.microsoft.com/en-us/azure/databricks/genie-agents/set-up — prérequis et limites (50 tables, 200 000 conversations), warehouse, SELECT sur toutes les tables, Agent Overview, certification
- https://learn.microsoft.com/en-us/azure/databricks/genie-agents/tune-quality — 100 instructions et 200 snippets, exemples SQL, trusted assets, expressions SQL, jointures, prompt matching (120 colonnes, 1 024 valeurs, 127 caractères), knowledge mining
- https://learn.microsoft.com/en-us/azure/databricks/genie-code/instructions — fichiers d'instructions de Genie Code
- https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ — ACL des Genie Agents
