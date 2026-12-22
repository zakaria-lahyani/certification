# Concevoir l'ingestion : extraction, formats, outil, table — DP-750
> Fiche détaillée du sujet « Conception » de [03 — Modélisation et ingestion](../03-modelisation-ingestion.md). Objectif(s) officiel(s) : **Design logic for data ingestion and data source configuration, including extraction type and file type** ; **Choose an appropriate data ingestion tool, including Lakeflow Connect, notebooks, and Azure Data Factory** ; **Choose a data loading method, including batch and streaming** ; **Choose a data table format, such as Parquet, Delta, CSV, JSON, or Iceberg** ; **Choose between managed and external tables**.

## L'essentiel en 5 lignes
- Principe : on part des exigences (volume, fraîcheur, capacités de la source), puis on choisit l'extraction, le format, l'outil et le type de table.
- Quatre extractions : complète, incrémentale (colonne de changement), streaming (événements), CDC (inserts, updates **et deletes**, avec une séquence).
- Format de table : **Delta par défaut**, Iceberg si d'autres moteurs doivent lire et écrire, CSV/JSON seulement en zone d'atterrissage.
- Outil : le plus managé d'abord (Lakeflow Connect), puis Auto Loader / `COPY INTO` / Structured Streaming / notebooks ; ADF pour orchestrer ou déposer depuis l'écosystème Azure.
- Table **managée** recommandée ; **externe** seulement pour des fichiers existants non Delta/Iceberg, un accès direct par d'autres outils ou une migration.

## La démarche Microsoft : partir des exigences
Le module Microsoft Learn de la DP-750 propose une méthode en quatre étapes. Les questions d'examen suivent souvent ce raisonnement : un scénario d'entreprise, puis un choix.

| Étape | Ce qu'on fait | Questions à poser |
|---|---|---|
| 1. Recueillir les exigences | Volume, fraîcheur, capacités de la source, qualité, réseau, coût | Combien de lignes changent entre deux runs ? Quel SLA ? La source sait-elle tracer les changements ? Faut-il un VPN ou un Private Link ? |
| 2. Choisir l'extraction | Complète, incrémentale, streaming ou CDC | Voir le tableau ci-dessous |
| 3. Choisir le format source | Parquet, CSV/JSON, JSON/XML, Avro | Contrôle-t-on l'export amont ? |
| 4. Valider | Fraîcheur, montée en charge, capacités source, budget, contrôles qualité | Le design tient-il si le volume double ? |

## Types d'extraction
### Les quatre motifs

| Si les exigences disent… | Choisir… | Ce qu'il faut côté source |
|---|---|---|
| Petit volume, pas de suivi des changements, reconstruction acceptable | **Extraction complète** (*full*) | Rien ; on relit tout |
| Gros volume, colonne de changement fiable (timestamp, séquence), fraîcheur horaire ou quotidienne | **Extraction incrémentale** | Une colonne `updated_at` ou une séquence, un état (dernière position lue), une gestion des retards |
| Fraîcheur en secondes ou minutes, la source publie des événements | **Extraction en streaming** | Un bus (Event Hubs, Kafka) ou un flux de changements ; une infrastructure toujours active |
| Il faut répliquer les **deletes**, garder le type d'opération, une piste d'audit | **CDC** | Journal de transactions (CDC ou Change Tracking SQL Server), CDF Delta, ou snapshots à comparer ; une **colonne de séquence** |

- Le module cite un ordre de grandeur pour l'extraction complète : « < 100K rows ». C'est une heuristique pédagogique, pas une limite produit.
- **Incrémental ≠ CDC** : l'incrémental par colonne `updated_at` ne voit pas les lignes supprimées. Dès que l'énoncé parle de deletes à propager, il faut du CDC (connecteur Lakeflow Connect CDC, CDF + AUTO CDC, ou snapshots + `AUTO CDC FROM SNAPSHOT`).
- Le CDC demande un **ordre** : sans colonne de séquence (`SEQUENCE BY`), on ne sait pas quelle version gagne quand les événements arrivent en désordre.

### Exemple du module (à savoir refaire)
Commandes dans PostgreSQL, 50 000 nouvelles par jour, 2 millions au total, reporting **horaire**, pas de CDC natif, colonne `order_updated_at` fiable :
- **Incrémental** sur `order_updated_at`, planifié toutes les heures ;
- pas de full (relire 2 millions de lignes chaque heure gaspille du compute) ;
- pas de streaming (une heure de fraîcheur ne justifie pas un cluster toujours actif) ;
- pas de CDC (pas de deletes à suivre, et la source n'expose pas son journal dans ce scénario).

## Formats de fichiers source
| Famille | Formats | Forces | Faiblesses | Quand |
|---|---|---|---|---|
| Texte | **CSV**, **JSON** | Lisibles, universels | Pas de schéma fiable, coût de parsing, mauvaise compression | Source qui n'exporte que ça, petits volumes, zone d'atterrissage |
| Colonnaire | **Parquet**, **ORC** | Compression, *column pruning*, schéma embarqué | Non lisibles à l'œil | Gros jeux analytiques ; à préférer quand on contrôle l'export amont |
| Semi-structuré | **XML**, JSON imbriqué | Hiérarchies | Schéma variable, aplatissement à concevoir | Documents, API |
| Ligne binaire avec schéma | **Avro** (+ registre de schémas) | Évolution de schéma, streaming | Peu efficace pour l'analytique | Flux à haute fréquence ; format d'**Event Hubs Capture** |

- Auto Loader lit JSON, CSV, Parquet, Avro, ORC, XML, texte et binaire : le format source ne bloque presque jamais l'ingestion, il change seulement le coût et la robustesse.
- Le détail des options de lecture (`_rescued_data`, VARIANT, `binaryFile`) est dans les fiches DE Associate et DE Pro (voir la fiche de topic).

### Organiser la zone d'atterrissage ADLS Gen2
```text
/landing/erp/orders/year=2027/month=08/day=02/     <- par source, puis par date (style Hive key=value)
/landing/crm/customers/
/incoming/  /processing/  /archive/  /failed/      <- dossiers d'état (pattern classique)
```
- Le style **`key=value`** permet de retrouver la valeur de partition comme colonne sans lire le fichier.
- Une arborescence plate de milliers de fichiers ralentit le listing ; Auto Loader en *file events* évite ce coût (voir DE Pro).
- L'accès passe par une **external location** UC (storage credential adossé à l'**Access Connector for Azure Databricks**, identité managée), pas par une clé de compte dans le code.

## Choisir le format de table
### Format de fichier ou format de table ?
- Un **format de fichier** (Parquet, CSV, JSON) décrit le stockage physique.
- Un **format de table** (Delta Lake, Apache Iceberg) ajoute une couche de métadonnées : transactions ACID, time travel, évolution de schéma. Delta et Iceberg stockent leurs données en **Parquet**.

| Critère | Delta Lake | Apache Iceberg | CSV / JSON |
|---|---|---|---|
| Performance analytique | Excellente | Excellente | Faible |
| ACID, time travel | Oui | Oui | Non |
| Intégration Azure Databricks | Profonde (format par défaut) | Supportée | Basique |
| Compatibilité multi-moteurs | En progression | Large | Universelle |
| Production | **Oui (défaut)** | Oui, si l'interopérabilité l'exige | Non : zone d'atterrissage seulement |

- `CREATE TABLE` sans `USING` crée une table **Delta**. Pour Iceberg : `USING iceberg` explicitement (v2 par défaut, v3 dans les pipelines Lakeflow).
- Le **Change Data Feed** est propre à Delta. Liquid clustering et Predictive Optimization existent pour Delta et Iceberg managés.
- Parquet « nu » : possible en table **externe**, mais sans transactions ni time travel. Une question qui propose « stocker la silver en Parquet externe pour la performance » est presque toujours fausse : Delta est déjà du Parquet, avec un journal.

### Formats autorisés selon le type de table

| Type de table UC | Formats |
|---|---|
| **Managée** | Delta, Iceberg |
| **Externe** | DELTA, CSV, JSON, AVRO, PARQUET, ORC, TEXT |

## Choisir la méthode de chargement : batch ou streaming
| Besoin | Méthode | Outil typique |
|---|---|---|
| Rechargement ponctuel ou petit volume | Batch complet | CTAS + `read_files`, `CREATE OR REPLACE TABLE` |
| Nouveaux fichiers chaque jour, exactly-once | Incrémental **en batch** | `COPY INTO`, ou streaming avec `trigger(availableNow=True)` planifié par Lakeflow Jobs |
| Événements à traiter en continu | Streaming | Structured Streaming ou pipeline Lakeflow en mode *continuous* |

- `availableNow` combine les deux mondes : la sémantique du streaming (checkpoint, exactly-once, uniquement le nouveau) et le coût d'un batch planifié. C'est la seule option de trigger en serverless.
- Le choix « batch ou streaming » se fait sur la **fraîcheur exigée** et le coût d'un compute toujours actif, pas sur le format de la source.

## Choisir l'outil d'ingestion
### Le cadre de décision Microsoft

| Source | Premier choix | Alternative |
|---|---|---|
| Applications SaaS (Salesforce, ServiceNow, SharePoint, Dynamics 365…) | **Lakeflow Connect**, connecteur managé | Partenaire, ADF si la politique d'entreprise l'impose |
| Base relationnelle avec CDC possible (SQL Server, Azure SQL, PostgreSQL, MySQL) | **Lakeflow Connect**, connecteur CDC (gateway + staging, ou integrated CDC) | Connecteur **query-based** (colonne curseur) si pas de CDC |
| Base non supportée, logique d'extraction spécifique | **Notebook** JDBC/ODBC, secrets, planifié par Lakeflow Jobs | ADF Copy activity vers ADLS |
| Base **on-premises** sans réseau direct | **ADF + Self-hosted Integration Runtime** qui dépose dans ADLS, puis Auto Loader | ExpressRoute/VPN + Lakeflow Connect ou JDBC |
| Fichiers dans ADLS Gen2 | **Auto Loader** (ou streaming table + `read_files`) | `COPY INTO` pour un chargement batch ou SQL-first |
| Bus de messages (Event Hubs, Kafka) | **Structured Streaming** ou pipeline Lakeflow avec le connecteur Kafka | Connecteur managé Kafka (Beta) ; Event Hubs Capture + Auto Loader |
| Coordination avec d'autres services Azure | **ADF** pour orchestrer et déposer | Lakeflow Jobs si tout est dans Databricks |

- Règle de la doc : « *Databricks recommends starting with the most managed layer* ». On ne descend d'un niveau que si la source ou la logique ne sont pas couvertes.
- Rôle d'ADF selon Microsoft : **orchestration** multi-services, **dépôt initial** depuis des sources Azure, **politique d'entreprise**. À éviter : la transformation ETL principale dans ADF. On laisse ADF déposer, et Databricks transformer. Détail : [fiche Azure Data Factory](02-azure-data-factory.md).
- Query-based vs CDC : query-based si pas de CDC ni de binlog mais une colonne curseur fiable ; CDC si l'on veut chaque état intermédiaire ou le suivi des suppressions. Le query-based charge davantage la source.

## Table managée ou externe sur Azure
| Critère | Managée | Externe |
|---|---|---|
| Emplacement des données | Stockage managé du schéma, du catalogue ou du metastore | `LOCATION 'abfss://<conteneur>@<compte>.dfs.core.windows.net/<dossier>'` dans une external location |
| Formats | Delta, Iceberg | Delta, CSV, JSON, Avro, Parquet, ORC, texte |
| Optimisation automatique | Predictive Optimization, liquid clustering automatique, cache de métadonnées | Non |
| `DROP TABLE` | Fichiers supprimés après la période de récupération (**7 jours** par défaut), `UNDROP` possible | Fichiers conservés ; seules les métadonnées partent |
| Accès par chemin | Non supporté (contourne UC) | Possible, mais les privilèges UC ne s'appliquent pas aux accès directs au stockage |

```sql
-- Prérequis : CREATE EXTERNAL TABLE sur l'external location, USE CATALOG, USE SCHEMA, CREATE TABLE
CREATE TABLE prod.bronze.legacy_orders
LOCATION 'abfss://raw@stdatalake.dfs.core.windows.net/legacy/orders'
AS SELECT * FROM prod.landing.orders_snapshot;
```

- La doc recommande les tables **managées** « dans la plupart des cas ». Externe pour : des données existantes non compatibles (JSON, Avro…), des clients non Databricks qui lisent les fichiers directement, une migration depuis le Hive metastore. Ensuite, on convertit avec `ALTER TABLE ... SET MANAGED` (détail dans DE Associate).
- Bonnes pratiques Microsoft pour l'externe : écritures uniquement via Databricks, une external location par schéma, ne pas enregistrer la même table externe dans plusieurs metastores.

## Brancher la zone d'atterrissage ADLS Gen2 sur Unity Catalog
Avant toute ingestion, le stockage Azure doit être déclaré dans Unity Catalog. La chaîne est toujours la même :

| Étape | Objet | Où |
|---|---|---|
| 1 | Compte de stockage **ADLS Gen2** (espace de noms hiérarchique activé) | Azure |
| 2 | **Access Connector for Azure Databricks** (identité managée) avec le rôle **Storage Blob Data Contributor** sur le compte ou le conteneur | Azure |
| 3 | **Storage credential** qui référence l'access connector | Catalog Explorer, CLI ou API |
| 4 | **External location** = storage credential + chemin `abfss://` | SQL ou Catalog Explorer |
| 5 | Volume externe ou table externe dans l'external location ; ou stockage managé d'un catalogue ou schéma | SQL |

```sql
CREATE EXTERNAL LOCATION landing_erp
  URL 'abfss://landing@stdatalake.dfs.core.windows.net/erp'
  WITH (STORAGE CREDENTIAL ac_datalake);

GRANT READ FILES ON EXTERNAL LOCATION landing_erp TO `data-engineers`;

-- Un volume pour lire les fichiers déposés par ADF avec un chemin /Volumes/...
CREATE EXTERNAL VOLUME prod.landing.erp
  LOCATION 'abfss://landing@stdatalake.dfs.core.windows.net/erp';

SELECT * FROM read_files('/Volumes/prod/landing/erp/orders/', format => 'parquet') LIMIT 10;
```
- Sans espace de noms hiérarchique, pas de chemin `abfss://` exploitable par Unity Catalog. Détail des rôles RBAC et de l'access connector : topic 02 de la DP-750 et AZ-104.
- La zone d'atterrissage reste en **fichiers** (volume) ; la première **table** est le bronze, de préférence managée.

## Tableaux de comparaison / de décision
| L'énoncé dit… | Réponse |
|---|---|
| « Deletes de la source à refléter » | CDC, pas un incrémental sur `updated_at` |
| « Pas de CDC sur la base, mais une colonne `modified_at` fiable, chargement horaire » | Connecteur query-based ou incrémental par watermark |
| « Réutilisé par Snowflake et Trino qui écrivent aussi » | Table **Iceberg managée** (REST catalog UC) |
| « Fichiers JSON historiques déjà dans ADLS, à exposer sans les copier » | Table **externe** au format JSON |
| « Optimisation automatique, coût minimal, données propres à Databricks » | Table **managée** Delta |
| « Données on-premises derrière un pare-feu, l'équipe utilise déjà ADF » | ADF + **Self-hosted IR** → ADLS → Auto Loader |
| « Fraîcheur d'une heure suffisante, coût à minimiser » | Incrémental planifié (`availableNow` ou `COPY INTO`), pas de streaming continu |

## Pièges d'examen
- Choisir l'extraction incrémentale par timestamp alors que l'énoncé exige la propagation des **deletes** : seul le CDC les voit.
- Proposer le streaming continu pour une fraîcheur horaire : `availableNow` planifié suffit et coûte moins cher.
- Croire qu'un CSV ou un JSON peut être une table **managée** : managée = Delta ou Iceberg seulement.
- Choisir Iceberg « par défaut » : Delta reste le défaut recommandé ; Iceberg se justifie par l'interopérabilité multi-moteurs.
- Mettre la transformation métier dans une Mapping Data Flow ADF alors que Databricks est disponible : Microsoft recommande ADF pour déposer et orchestrer, pas pour l'ETL principal.
- Croire que `DROP TABLE` sur une table externe supprime les fichiers : seules les métadonnées partent.
- Écrire dans une table managée par son chemin `abfss://` : l'accès par chemin aux tables managées n'est pas supporté.
- Oublier qu'un CDC a besoin d'une **colonne de séquence** pour ordonner les événements désordonnés.

## Questions flash
1. Quels sont les quatre types d'extraction du module Microsoft ?
<details><summary>Réponse</summary>

Complète (*full*), incrémentale, streaming et CDC.
</details>

2. Quelle est la différence clé entre extraction incrémentale et CDC ?
<details><summary>Réponse</summary>

Le CDC conserve le type d'opération (insert, update, delete) et voit donc les suppressions ; l'incrémental par colonne de changement ne les voit pas.
</details>

3. Quel format privilégier pour un dépôt analytique volumineux dont on contrôle l'export ?
<details><summary>Réponse</summary>

Parquet (colonnaire, compressé, schéma embarqué), puis conversion en table Delta à l'ingestion.
</details>

4. Quels formats une table managée UC accepte-t-elle ?
<details><summary>Réponse</summary>

Delta Lake et Apache Iceberg seulement.
</details>

5. Quels formats une table externe UC accepte-t-elle ?
<details><summary>Réponse</summary>

DELTA, CSV, JSON, AVRO, PARQUET, ORC et TEXT.
</details>

6. Quels privilèges faut-il pour créer une table externe ?
<details><summary>Réponse</summary>

`CREATE EXTERNAL TABLE` sur l'external location, `USE CATALOG`, `USE SCHEMA` et `CREATE TABLE` sur le schéma parent.
</details>

7. Quand Microsoft recommande-t-il ADF dans une architecture Databricks ?
<details><summary>Réponse</summary>

Pour orchestrer des workflows multi-services Azure, pour le dépôt initial de données depuis des sources Azure (ou on-premises via self-hosted IR), et quand la politique d'entreprise l'impose. Pas pour l'ETL principal.
</details>

8. Quel trigger donne la sémantique du streaming avec le coût d'un batch ?
<details><summary>Réponse</summary>

`trigger(availableNow=True)`, planifié par Lakeflow Jobs.
</details>

9. Pourquoi le style de dossiers `year=2027/month=08` est-il recommandé en zone d'atterrissage ?
<details><summary>Réponse</summary>

Il permet de récupérer les valeurs comme colonnes de partition sans lire les fichiers et limite le listing aux dossiers utiles.
</details>

10. Combien de temps une table managée supprimée reste-t-elle récupérable par défaut ?
<details><summary>Réponse</summary>

7 jours (`UNDROP TABLE`), période réglable au niveau catalogue ou schéma (0 h, ou 7 à 30 jours, Public Preview).
</details>

## Points non confirmés
- Le module Microsoft Learn sur les tables managées indique que les fichiers sont supprimés « 8 days » après un `DROP`. La documentation Azure Databricks actuelle donne une période de récupération par défaut de **7 jours**. C'est la doc qui fait foi ; à revérifier avant l'examen.
- Le seuil « < 100K rows » pour l'extraction complète vient du module de formation, pas de la documentation produit.

## Sources
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/2-design-data-ingestion-logic — types d'extraction, CDC, formats source, organisation des dossiers, cadre en 4 étapes, exemple PostgreSQL
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/3-choose-data-ingestion-tool — paysage des outils, query-based vs CDC, rôle d'ADF, cadre de décision
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/4-choose-data-table-format — format de fichier vs format de table, tableau Delta / Iceberg / CSV-JSON
- https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/10-choose-managed-vs-unmanaged-tables — critères managée / externe, bonnes pratiques
- https://learn.microsoft.com/en-us/azure/databricks/ingestion/overview — couches d'ingestion, « start with the most managed layer », types de connecteurs
- https://learn.microsoft.com/en-us/azure/databricks/tables/external — formats des tables externes, privilèges, exemple `abfss://`
- https://learn.microsoft.com/en-us/azure/databricks/tables/managed — formats des tables managées, fonctionnalités exclusives, période de récupération de 7 jours, accès par chemin non supporté
- https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/ — storage credential, access connector, external location, volume externe sur ADLS Gen2
