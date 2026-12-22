# Clean Rooms — Databricks DE Professional
> Fiche détaillée du sujet « Clean Rooms » de la mind map de [02 — Data Ingestion & Acquisition](../02-ingestion-acquisition.md). Section(s) du guide officiel : **Section 2 — Data Ingestion & Acquisition** (« *Implement OpenSharing (D2D and Databricks-to-Open) and Clean Rooms for privacy-preserving collaboration* »).

## L'essentiel en 5 lignes
- **Principe** : une Clean Room fait **calculer ensemble** plusieurs organisations dans un espace neutre ; chacune voit les colonnes des autres, jamais leurs données.
- **Central clean room** : serverless isolé ; **cloud imposé** (celui du workspace créateur), **région au choix** ; aucun collaborateur n'est admin.
- **Prérequis** : chaque collaborateur a un workspace Databricks avec UC, serverless et OpenSharing ; **10 collaborateurs** max, 100 clean rooms par metastore.
- **Notebooks** : approuvés par tous sauf l'uploader, dernière version seulement, lancés par le **runner désigné** ; toute modification relance les approbations.
- **Output tables** : lecture seule, conservées **30 jours** ; audit dans `system.access.clean_room_events`.

## Principe et architecture

| Élément | Détail |
|---|---|
| Central clean room | Plan de compute serverless isolé et éphémère, géré par Databricks ; le code des notebooks y tourne ; « *Neither party has admin privileges* » |
| Cloud et région | Cloud = **celui du workspace créateur** ; **région au choix** à la création |
| Partage des assets | Via **OpenSharing**, **vers la clean room uniquement**, « *but not between participants* » |
| Visibilité | Métadonnées (noms et types de colonnes) visibles, **données invisibles** |
| Résultats | Seulement ce que le notebook approuvé écrit (output tables) ou affiche |
| Cross-cloud / cross-region | Collaborateurs possibles dans d'autres régions ou clouds (SecureConnect pour atteindre un stockage protégé) ; volumes en *default storage* accessibles seulement si la central clean room est dans le même cloud et la même région |

- Cas d'usage : mesure d'audience publicitaire (overlap annonceur/éditeur), recherche médicale multi-établissements, lutte anti-fraude inter-banques, enrichissement de données avec un tiers sans transfert.
- Différence avec OpenSharing ([05](05-opensharing.md)) : OpenSharing **donne à lire** des données ; une Clean Room permet de **calculer ensemble** sans montrer.

## Prérequis et création
### Prérequis
- Workspace **UC** + **serverless** activés ; **OpenSharing** activé sur le metastore.
- Clean Rooms **non disponibles en Databricks Free Edition** (listées parmi les fonctionnalités non supportées).
- Privilège **`CREATE CLEAN ROOM`** sur le metastore (ou metastore admin) pour créer.
- Cloud et région de la central clean room : « *The cloud must match your workspace's cloud, but the region can be different.* » Le créateur choisit donc seulement la **région**.

### Création (Catalog Explorer)
- « *To create a clean room, you must use Catalog Explorer* » (une API REST existe aussi).
- Informations : nom (sans espaces, points ni `/`, **non modifiable**), région (le cloud est celui du workspace créateur), **Clean Room sharing identifier** de chaque collaborateur, politique d'accès réseau (*Full Access* ou *Restricted Access*, **non modifiable**), type de clean room.
- **Sharing identifier de clean room** = **global metastore ID + workspace ID + email du contact**. Différent du sharing identifier OpenSharing simple (`cloud:region:uuid`).
- Côté collaborateur, l'email attaché à l'identifiant devient automatiquement **owner** de la clean room dans son organisation.
- Profil de sécurité hérité du workspace à la création.

### Types de clean rooms

| Type | Modèle |
|---|---|
| **Approval-based** (défaut) | « *no trust* » : tous les collaborateurs approuvent chaque notebook |
| **Packaged** | Modèle fournisseur / consommateur, privilèges inégaux ; pas d'auto-approbation |
| **Genie Clean Rooms** | **Beta**, fournisseur / consommateur |

## Assets partageables

| Asset | Règle |
|---|---|
| **Tables** | **Delta** ou **Iceberg managée** ; **pas** de tables externes Parquet, ORC, CSV ou JSON |
| **Vues** | Oui |
| **Volumes** | Oui (default storage : même cloud/région que la central clean room) |
| **Notebooks** | Oui ; code exécuté dans la clean room |

- Convertir : Parquet → `CONVERT TO DELTA` en place ; ORC, CSV, JSON → copie par `CREATE TABLE ... AS SELECT`.
```sql
CONVERT TO DELTA parquet.`s3://bucket/crm/customers/`;
CREATE TABLE main.cr.customers_delta AS SELECT * FROM csv_ext.customers;
```
- Ajouter/retirer des assets : **`MODIFY CLEAN ROOM`** (ou owner).

## Notebooks : approbation et exécution
### Cycle de vie
1. Un collaborateur **dépose** (upload) un notebook et désigne **un seul runner** (lui-même ou un autre).
2. « *Every notebook requires approval from all collaborators, except the uploader, before executing it.* » Le notebook du créateur doit donc lui aussi être approuvé par les autres.
3. « *only the collaborator designated by the uploader as the runner can run it* ». L'auto-approbation est le **défaut** quand on est le runner désigné du notebook d'un autre ; des **règles d'auto-approbation** (une par runner) se configurent dans *Configure auto-approvals* (owner ou `MANAGE`), sauf en *packaged*.
4. Toute modification crée une **nouvelle version** et **réinitialise** toutes les revues ; **seule la dernière version** peut être approuvée, rejetée ou exécutée ; **10 versions** max.
5. On peut rejeter son propre notebook (il faut le réapprouver ensuite) ; une revue peut être changée **9 fois**, mais on peut **toujours** rejeter.

### Privilèges

| Action | Privilège |
|---|---|
| Créer la clean room | `CREATE CLEAN ROOM` (metastore) |
| Ajouter/retirer assets et notebooks, commentaires, **approuver/rejeter** | `MODIFY CLEAN ROOM` |
| **Exécuter** un notebook, voir les détails | `EXECUTE CLEAN ROOM TASK` |
| Grants, changement d'owner, suppression, règles d'auto-approbation | Owner ou `MANAGE` |
| Uploader quand un **autre** collaborateur est runner | `MODIFY CLEAN ROOM` |

### Paramètres et exécution (approfondissement)
- Paramètres injectés : `cr_central_id`, `cr_runner_global_metastore_id`, `cr_runner_alias`, `cr_<alias>_input_catalog` (données de chaque collaborateur), `cr_output_catalog`, `cr_output_schema`, `cr_shared_output_schema` (si shared output).
```python
out_cat = dbutils.widgets.get("cr_output_catalog")
out_sch = dbutils.widgets.get("cr_output_schema")
adv     = dbutils.widgets.get("cr_advertiser_input_catalog")
pub     = dbutils.widgets.get("cr_publisher_input_catalog")

overlap = spark.sql(f"""
  SELECT a.segment, count(*) AS n
  FROM {adv}.crm.customers a JOIN {pub}.audience.users p
    ON a.email_sha256 = p.email_sha256
  GROUP BY a.segment HAVING count(*) >= 50     -- seuil d'agrégation : pas de petites cellules
""")
overlap.write.saveAsTable(f"{out_cat}.{out_sch}.campaign_overlap")
```
- En SQL : `SELECT :cr_output_catalog`.
- Compute : **serverless** (CPU par défaut ; GPU via *Clean Rooms AI Runtime* activé par un account admin, régions listées ; environnements ML et AI en Beta).
- Orchestration : tâche de job **Clean Room notebook** ; en aval, `{{tasks.<task>.output.catalog_name}}` et `{{tasks.<task>.output.schema_name}}` ; historique dans *Runs* ou *Jobs & Pipelines → Job runs*. Max **10** tâches de notebook simultanées par clean room.
- Bonnes pratiques de confidentialité (conception du notebook, pas imposées par la plateforme) : agrégats avec seuil minimal, hachage des identifiants, pas de `display` de lignes individuelles.

## Output tables : 30 jours en lecture seule
- « *temporary read-only tables generated by a notebook run and shared to the notebook runner's metastore* » ; stockées dans le **default storage de la central clean room**, gardées **30 jours** après la fin du run.
- Accessibles au **runner** dans un **catalogue de sortie** ; il peut les partager aux utilisateurs de son workspace. Avec **shared output**, un schéma de sortie partagé rend les résultats lisibles par **tous** les collaborateurs.
- **100 output tables max** par exécution de notebook. Résultats d'exécution (sorties de notebook) gardés jusqu'à **60 jours** (expiration de l'historique des runs).
- Pour conserver au-delà de 30 jours : **copier** l'output table dans une table de son propre catalogue (CTAS) dans le délai.
```sql
CREATE TABLE main.marketing.campaign_overlap_2026q4 AS
SELECT * FROM cr_output_catalog_xyz.output_schema.campaign_overlap;   -- catalogue de sortie du runner
```

## Dix collaborateurs au maximum
- « *A clean room can have ten parties, including the creator and up to nine other collaborators.* »
- Après création, la clean room est **verrouillée** : impossible d'ajouter de nouveaux collaborateurs (en recréer une).
- Supprimer la clean room invalide la central clean room : plus aucune tâche ne peut tourner. Les **commentaires** ajoutés dans un workspace ne se propagent pas aux autres.

## Limites et audit

| Élément | Valeur |
|---|---|
| Collaborateurs | **10** (créateur inclus) |
| Clean rooms par metastore | **100** (non relevable) |
| Tâches de notebook simultanées | 10 par clean room |
| Output tables | 100 par run ; 30 jours |
| Versions de notebook | 10 |
| Historique des runs | jusqu'à 60 jours |

- Audit : table système **`system.access.clean_room_events`**, logs d'audit service **`clean-room`** ; changements de permissions sur les securables de clean room : service `unityCatalog`. Voir [04 — Tables système](../04-monitoring-alerting/01-tables-systeme.md).
```sql
SELECT event_time, clean_room_name, event_type, initiator_collaborator_alias
FROM system.access.clean_room_events
WHERE event_date >= current_date() - 7;
```
- Facturation : page de tarification Clean Rooms (serverless) ; la doc ne détaille pas les coûts.

## Scénario de bout en bout (annonceur × éditeur)
1. **Prérequis** : les deux organisations vérifient UC + serverless + OpenSharing sur leur metastore ; l'éditeur envoie son **Clean Room sharing identifier** (global metastore ID + workspace ID + email).
2. **Création** par l'annonceur (`CREATE CLEAN ROOM`) dans Catalog Explorer : nom définitif, cloud = celui de son workspace, région proche des données, politique réseau, type *approval-based*.
3. **Assets** : l'annonceur ajoute `crm.customers` (Delta, emails hachés) ; l'éditeur ajoute `audience.users` (Iceberg managée) ; chacun voit les colonnes de l'autre, pas les lignes.
4. **Notebook** : l'annonceur dépose `overlap.py`, se désigne runner ; l'éditeur relit le code (agrégats, seuils) et **approuve** (`MODIFY CLEAN ROOM`).
5. **Exécution** par le runner (`EXECUTE CLEAN ROOM TASK`) sur serverless ; l'output table `campaign_overlap` apparaît dans le catalogue de sortie de l'annonceur.
6. **Récupération** : CTAS vers une table permanente avant 30 jours ; planification hebdomadaire par une tâche *Clean Room notebook* dans un job.
7. **Évolution** : toute modification du notebook crée une nouvelle version et **relance le cycle d'approbation**.
8. **Audit** : chaque partie consulte `system.access.clean_room_events` pour voir qui a déposé, approuvé, exécuté.

| Rôle | Ce qu'il peut faire | Ce qu'il ne peut pas faire |
|---|---|---|
| Uploader | Déposer, désigner le runner, rejeter son notebook | Faire tourner sans l'approbation des autres |
| Autre collaborateur | Lire le code, approuver ou rejeter | Voir les données brutes des autres |
| Runner désigné | Exécuter, lire les output tables | Exécuter une version non approuvée |
| Databricks (plateforme) | Héberger la central clean room | — ; aucun collaborateur n'est admin |

## Clean Room ou autre technique de confidentialité ?

| Technique | Ce qu'elle protège | Limite |
|---|---|---|
| **Clean Room** | Les données brutes de **chaque partie** vis-à-vis des autres ; seul du code approuvé tourne | Tous les participants sur Databricks ; 10 max |
| OpenSharing d'une **vue agrégée** | Le détail ligne à ligne côté fournisseur | Le fournisseur décide seul du calcul ; pas de jointure avec les données privées du destinataire sans les lui donner |
| Masquage / pseudonymisation (column masks, hachage) | Colonnes sensibles **dans une organisation** | Ne permet pas une jointure inter-entreprises sans échange ; détails : [06 — Anonymisation](../06-security-compliance/04-anonymisation.md) |
| Row filters / ABAC | Lignes visibles selon l'utilisateur | Interne au metastore ; tables filtrées non partageables en OpenSharing |

- Règle d'examen : « **deux organisations**, **calcul commun**, **personne ne voit les données de l'autre** » → Clean Room ; « **une** organisation protège des colonnes » → masquage / ABAC.

## Tableaux de comparaison / de décision

| Besoin | Clean Room | OpenSharing | Federation |
|---|---|---|---|
| Partenaire lit mes tables | Inutilement lourd | **Oui** | Non (il faudrait des identifiants) |
| Calcul conjoint sans exposer les données | **Oui** | Non | Non |
| Partenaire sans Databricks | **Impossible** | D2O | — |
| Contrôle du code exécuté | Approbation de chaque notebook | Aucun (le destinataire fait ce qu'il veut) | — |
| Résultat | Output tables 30 jours | Accès continu aux données | Requêtes live |

| Énoncé | Réponse |
|---|---|
| « *without either party seeing the other's raw data* » | Clean Room |
| Partenaire n'utilise pas Databricks | Pas de clean room ; D2O pour partager des données |
| Résultat à garder 6 mois | Copier l'output table avant 30 jours |
| Ajouter un 11e partenaire | Impossible (10 max, liste verrouillée) |
| Table externe CSV à apporter | La copier en Delta (CTAS) |
| Lancer le notebook chaque semaine | Tâche Clean Room notebook dans un job |

## Pièges d'examen
- **Clean Room avec une organisation sans Databricks** : impossible.
- **Notebook exécutable dès l'upload** : il faut l'approbation de tous les autres collaborateurs, et seul le runner désigné l'exécute.
- **Approuver une ancienne version** : seule la dernière version compte ; toute modification réinitialise les revues.
- **Croire qu'un collaborateur peut `SELECT` les tables de l'autre** dans la clean room : il ne voit que noms et types de colonnes.
- **Output tables permanentes ou modifiables** : lecture seule, 30 jours.
- **Ajouter une table externe Parquet/CSV/JSON** : non supporté (Delta ou Iceberg managée).
- **Clean Room quand une simple lecture suffit** : OpenSharing.
- **Créer la clean room par un collaborateur sans `CREATE CLEAN ROOM`** ou ajouter des assets sans `MODIFY CLEAN ROOM`.
- **Renommer la clean room ou changer sa politique réseau** : impossible après création.
- **Choisir un autre cloud que celui du workspace créateur** pour la central clean room : impossible, seule la région est libre.

## Questions flash
1. Combien de collaborateurs max dans une clean room ?
<details><summary>Réponse</summary>

**10**, créateur inclus ; liste verrouillée après création.
</details>

2. Que doit avoir chaque collaborateur ?
<details><summary>Réponse</summary>

Un workspace Databricks avec **Unity Catalog** et **serverless**, et **OpenSharing** activé sur le metastore.
</details>

3. Qui doit approuver un notebook avant exécution ?
<details><summary>Réponse</summary>

Tous les collaborateurs **sauf celui qui l'a déposé** ; ensuite seul le **runner désigné** peut l'exécuter.
</details>

4. Que voit un collaborateur des tables des autres ?
<details><summary>Réponse</summary>

Les **noms et types de colonnes**, jamais les données.
</details>

5. Durée de conservation et nature des output tables ?
<details><summary>Réponse</summary>

**30 jours** après la fin du run, **lecture seule**, dans le catalogue de sortie du runner (ou partagées à tous avec shared output).
</details>

6. Formats de tables acceptés comme assets ?
<details><summary>Réponse</summary>

**Delta** et **Iceberg managée** ; pas de tables externes Parquet, ORC, CSV, JSON.
</details>

7. Privilèges pour exécuter un notebook et pour l'approuver ?
<details><summary>Réponse</summary>

Exécuter : `EXECUTE CLEAN ROOM TASK`. Approuver/rejeter : `MODIFY CLEAN ROOM`.
</details>

8. De quoi se compose le Clean Room sharing identifier ?
<details><summary>Réponse</summary>

Global metastore ID + workspace ID + email du contact.
</details>

9. Où auditer l'activité des clean rooms ?
<details><summary>Réponse</summary>

`system.access.clean_room_events` et les logs d'audit du service `clean-room`.
</details>

10. Combien de clean rooms par metastore ?
<details><summary>Réponse</summary>

**100** (quota fixe).
</details>

## Sources
- https://docs.databricks.com/aws/en/clean-rooms/ — principe, prérequis, 10 collaborateurs, assets Delta/Iceberg managée, approbation, output tables 30 jours, audit, types
- https://docs.databricks.com/aws/en/clean-rooms/create-clean-room — Catalog Explorer, sharing identifier, `MODIFY CLEAN ROOM`, `EXECUTE CLEAN ROOM TASK`, éléments immuables
- https://docs.databricks.com/aws/en/clean-rooms/clean-room-notebook — approbation sauf uploader, runner désigné, auto-approbation, versions, paramètres `cr_*`, output tables, tâche de job
- https://docs.databricks.com/aws/en/data-governance/unity-catalog/access-control/privileges-reference — `CREATE CLEAN ROOM`, `MODIFY CLEAN ROOM`, `EXECUTE CLEAN ROOM TASK`, `MANAGE`
- https://docs.databricks.com/aws/en/resources/limits — 100 clean rooms par metastore, 10 tâches simultanées, 100 output tables, 10 versions
- https://docs.databricks.com/aws/en/admin/system-tables/clean-rooms — colonnes de `system.access.clean_room_events`
- https://docs.databricks.com/aws/en/getting-started/free-edition-limitations — Clean Rooms non supportées en Free Edition
