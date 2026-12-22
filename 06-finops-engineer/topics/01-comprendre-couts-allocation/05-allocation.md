# Allocation — FinOps Certified Engineer
> Fiche détaillée du sujet « Allocation » de la mind map de [01 — Comprendre les coûts et les allouer](../01-comprendre-couts-allocation.md). Domaine officiel : **Data** et **Automation** (thèmes du cours FCE, vus côté implémentation), capability **Allocation** du domaine *Understand Usage & Cost*.

## L'essentiel en 5 lignes
- **Principe** : la hiérarchie de comptes est le squelette, les tags le détail, une règle explicite le partagé ; le non alloué reste toujours visible.
- Définition Framework : *« Define strategies to assign and share cost and usage using accounts, tags, labels, and other metadata »*.
- Imposer les tags au provisioning : tags par défaut en IaC, policy as code en CI, Azure Policy `deny` ou `modify` avec remédiation de l'existant.
- Non taggable : hiérarchie, amortissement, règle de coût partagé, proxy, ou instrumentation (une clé d'API par équipe pour les API IA).
- KPIs : tagging compliance en coût effectif (repère > 90 %) ; Allocation Accuracy Index = coût directement attribué ÷ coût total ; partagé réparti = 100 %.

## Le cadre Framework
Bases Practitioner (méthodes de partage, showback / chargeback) : [Allocation FOCP](../../../03-finops-practitioner/topics/03-understand-usage-cost/03-allocation.md) et [Showback vs chargeback](../../../03-finops-practitioner/topics/03-understand-usage-cost/04-showback-chargeback.md).

| Activité | Ce que l'ingénieur livre |
|---|---|
| Maintain an allocation strategy | Liste des cibles d'allocation (équipes, produits, centres de coût) et leur vocabulaire |
| Maintain a tagging & hierarchy strategy | Clés, valeurs autorisées, conventions de nommage, structure de comptes |
| Maintain a shared cost strategy | Une politique par coût partagé : quoi, comment, qui |
| Validate allocation compliance | Contrôles automatiques, taxonomie et documentation de la répartition |

| Maturité | Description officielle |
|---|---|
| Crawl | *« Ownership and metadata are recorded manually and inconsistently, after deployment »* ; coûts partagés limités au support et aux taxes |
| Walk | *« Ownership and metadata fields are required in the provisioning template »*, conformité vérifiée périodiquement ; partage proportionnel, fixe ou égal |
| Run | *« Ownership and metadata fields are enforced as a precondition for provisioning »* ; coûts partagés distingués des dédiés ; allocation en quasi temps réel |

| KPI | Formule |
|---|---|
| **Allocation Accuracy Index** (AAI) | (Directly Attributed Costs / Total Infrastructure Costs) × 100 |
| Unallocated CSP cost | Effective costs of unallocated CSP resources / Total CSP costs |
| Apportionment validation | Total apportionment of shared costs / Total shared costs (cible 100 %) |
| **Tagging policy compliance** (KPI finops.org) | (Total Effective Costs of tagging-policy-compliant resources / Total CSP Effective Costs) × 100 |
| Autres | % de coût non catégorisable, % de déploiements sans métadonnées, délai d'investigation du non alloué, nombre de notifications |

Le seuil **« Overall Tagging Compliance is greater than 90% »** figure parmi les mesures de succès de la capability *Reporting & Analytics* ; la page Allocation ne fixe pas de cible chiffrée.

## Hiérarchie de comptes

| Fournisseur | Niveaux | Colonne FOCUS |
|---|---|---|
| AWS | Organization → OU → account | `SubAccountId` = compte |
| Azure | Billing account / profile → management group → subscription → resource group | `SubAccountId` = subscription |
| GCP | Organization → folder → project | `SubAccountId` = projet |

- Une **subscription / compte / projet par produit × environnement** donne une allocation fiable même pour les ressources non taggables (disques de cluster, ressources enfants).
- Le resource group Azure n'est pas un niveau de facturation FOCUS : il figure dans `ResourceId` et, dans l'export FOCUS Azure, dans la colonne `x_ResourceGroupName`.
- La hiérarchie se décide **au début** (voir [Cloud journey](01-cloud-journey.md)) : déplacer des ressources entre comptes plus tard est coûteux.
- Mapper la hiérarchie vers l'organisation dans une table de référence (compte → BU, centre de coût) plutôt que dans les noms de comptes.

## Tags obligatoires
- **Jeu minimal** : `CostCenter`, `Owner`, `Env`, `App` / `Product` (+ `DataClassification` si besoin).
- **Valeurs contrôlées** (liste fermée), casse normalisée, **mêmes clés** entre clouds et pour les **labels Kubernetes**.
- **Activer les tags côté facturation** :
  - AWS : les cost allocation tags (*AWS-generated* préfixés `aws:`, *user-defined*) doivent être **activés** séparément, par le **compte de gestion** de l'organisation ; apparition sous 24 h. Le **backfill** applique le statut d'activation actuel aux mois passés, à partir du 1er du mois courant ou de l'un des **12 mois précédents**, au plus une demande par 24 h ; il **n'ajoute pas** de tag aux usages passés.
  - Azure : **tag inheritance** de Cost Management (EA, MCA, MPA avec plan Azure) applique les tags de compte de facturation, subscription et resource group aux **enregistrements d'usage** (pas aux ressources) ; effet sur le **mois courant** sous 8 à 24 h ; la ressource gagne par défaut, option pour faire gagner le tag hérité ; les achats et ressources qui n'émettent pas d'usage au scope subscription ne reçoivent pas les tags.
- On ne retague pas le passé dans la donnée de facturation (hors backfill / héritage) : commencer tôt.

### Mesurer la couverture en SQL
```sql
-- Use case officiel FOCUS « Analyze tag coverage » (syntaxe MySQL) : % du coût effectif portant un tag
SELECT SUM(CASE WHEN JSON_CONTAINS_PATH(Tags, 'one', '$.CostCenter') THEN EffectiveCost ELSE 0 END)
       / SUM(EffectiveCost) * 100 AS TaggedPercentage
FROM focus_data_table
WHERE ChargePeriodStart >= ? AND ChargePeriodEnd < ? AND EffectiveCost > 0 AND ServiceProviderName = ?;

-- DuckDB, jeu du lab : couverture du tag team sur l'usage
SELECT SUM(EffectiveCost) AS total_usage,
       SUM(EffectiveCost) FILTER (WHERE json_extract_string(Tags,'$.team') IS NULL) AS untagged,
       ROUND(100.0 * SUM(EffectiveCost) FILTER (WHERE json_extract_string(Tags,'$.team') IS NOT NULL)
             / SUM(EffectiveCost), 1) AS tag_coverage_pct
FROM focus_lab WHERE ChargeCategory = 'Usage';
-- total 8 930 · untagged 500 · coverage 94,4 %

-- Lignes d'usage sans tag, à investiguer
SELECT ServiceName, ResourceId, SubAccountName, EffectiveCost
FROM focus_lab WHERE ChargeCategory = 'Usage' AND json_extract_string(Tags,'$.team') IS NULL
ORDER BY EffectiveCost DESC;
-- snap-old-42 250 (orphelin → optimisation) · vnet-hub 150 (coût partagé) · ligne Unused sans ResourceId 100 (gaspillage d'engagement)
```
- Calculer en **`EffectiveCost`**, sur l'**usage** (le dénominateur du KPI finops.org est le coût effectif total ; certaines équipes le restreignent au coût « taggable » : documenter le choix).
- Contrôler **la valeur**, pas seulement la présence de la clé : `CostCenter = "tbd"` n'alloue rien.

### Tag coverage n'est pas allocation
Sur le jeu du lab : coverage 94,4 %, mais les coûts **directement** attribuables à une équipe consommatrice sont web 1 980 + data 2 450 + ml 1 600 = 6 030 sur 9 830 → **AAI = 61,3 %**. L'écart vient du cluster tagué `platform` (2 400, partagé), des taxes, du support et des lignes non taguées.

## Imposer les tags au provisioning

| Niveau | Mécanisme | Effet |
|---|---|---|
| Code | Tags par défaut dans les modules IaC (Terraform `default_tags` du provider AWS, paramètres de tags Bicep) | Les ressources naissent taguées |
| CI/CD | Policy as code sur le plan (OPA / Conftest, Checkov…) | Le déploiement échoue avant l'appel au cloud |
| Plateforme Azure | Azure Policy `deny`, `modify`, `audit` | Bloquer, corriger, mesurer |
| Plateforme AWS | AWS Organizations **Tag Policies** (standardisation des clés et valeurs) + SCP avec condition `aws:RequestTag` | Normaliser, refuser la création sans tag |
| Plateforme GCP | Labels (repris dans l'export de facturation) et tags Resource Manager (hérités dans la hiérarchie) | Gouvernance au niveau organisation |

Détails et progressivité (audit → deny, dry-run, délai de grâce) : [Policy as code](../05-automatisation-gouvernance/03-policy-as-code.md) et [Guardrail ou gate](../05-automatisation-gouvernance/04-guardrail-ou-gate.md).

### Azure Policy appliquée aux tags

| Effet | Usage tag | Définitions intégrées |
|---|---|---|
| `deny` | Bloquer la création sans tag | *Require a tag on resource groups*, *Require a tag on resources* (ne s'applique pas aux RG), *Require a tag and its value on…* |
| `modify` | Ajouter / hériter un tag ; corrige l'existant via **remédiation** | *Add a tag to resources*, *Add or replace a tag on resources*, *Inherit a tag from the resource group if missing*, *Inherit a tag from the subscription if missing* |
| `append` | Ancien mécanisme d'ajout, sans remédiation de l'existant | *Append a tag and its value from the resource group* |
| `audit` | Mesurer sans bloquer (étape Crawl) | Politiques personnalisées |

```json
"policyRule": {
  "if": { "field": "tags['CostCenter']", "exists": "false" },
  "then": {
    "effect": "modify",
    "details": {
      "roleDefinitionIds": ["/providers/microsoft.authorization/roleDefinitions/b24988ac-6180-42a0-ab88-20f7382dd24c"],
      "operations": [{ "operation": "add", "field": "tags['CostCenter']",
                       "value": "[resourcegroup().tags['CostCenter']]" }]
    }
  }
}
```
- `add` n'écrase pas une valeur existante ; `addOrReplace` impose la valeur.
- Mode de la définition : **`All`** pour cibler les resource groups et subscriptions (ex. `deny` d'un RG sans `CostCenter`), **`Indexed`** pour les ressources qui portent des tags (ex. `modify` qui hérite le tag).
- `modify` agit sur les **créations et mises à jour** ; l'existant demande une **tâche de remédiation** avec une identité managée qui détient le rôle de `roleDefinitionIds` (ici Contributor).
- Mnémo : **« Deny le parent, Modify l'enfant, Remédier l'existant »** (exiger le tag sur le RG, le faire hériter aux ressources).

```bash
# Assigner la définition intégrée « Inherit a tag from the resource group if missing » puis remédier l'existant
az policy assignment create --name inherit-costcenter --scope /subscriptions/<sub-id> \
  --policy ea3f2387-9b95-492a-a190-fcdc54f7b070 --params '{"tagName":{"value":"CostCenter"}}' \
  --mi-system-assigned --location westeurope --role Contributor --identity-scope /subscriptions/<sub-id>
az policy remediation create --name rem-costcenter --policy-assignment inherit-costcenter
```

## Traiter le non taggable

| Cas | Exemple | Traitement |
|---|---|---|
| Ressource non taggable dans un compte dédié | Disques managés de cluster, ressources enfants | **Hiérarchie** : le compte / la subscription porte l'allocation |
| Charge sans ressource | Achat d'engagement, support, taxes | Engagement : via l'usage couvert (`EffectiveCost`) ; support / taxes : règle de **coût partagé** |
| Part inutilisée d'engagement | Lignes `CommitmentDiscountStatus = 'Unused'` sans `ResourceId` | Central (équipe qui a acheté) ou au prorata de l'usage couvert : décision documentée |
| Partage technique | Hub réseau, NAT, firewall, cluster K8s | **Proxy** (Go, flux, CPU) ou split fourni par le fournisseur (`Allocated*`, AWS split cost allocation) |
| Marketplace / SaaS | Licence tierce | Compte acheteur + `ServiceProviderName` ; mapping par contrat |
| API de modèles IA (tokens) | Facture directe, nouveaux SKU sans tags | **Une clé d'API par équipe / application / centre de coût**, passerelle IA qui journalise l'appelant ; FOCUS 1.5 `CredentialId` / `PrincipalId` ; showback avant chargeback |
| Vraiment inconnu | Ressource orpheline | Rester **visible** comme non alloué, enquête (journal d'activité, propriétaire du compte), KPI de coût non catégorisé |

## Coûts partagés
### Méthodes

| Méthode | Principe | Quand |
|---|---|---|
| Proportional | Au prorata de la dépense directe (ou d'une autre base) | Support, taxes, crédits globaux |
| Even split | Parts égales | Peu d'équipes de taille comparable |
| Fixed | Pourcentages négociés et figés | Accord explicite entre équipes |
| Proxy metric | Mesure d'usage (Go, requêtes, CPU, DBU) | Plateformes et réseau partagés |
| Informed ignore | Montré mais pas réparti | Montants faibles ou coût de calcul disproportionné |

### Exemple chiffré (jeu du lab)
Coûts partagés : support 600 + taxes 500 + hub réseau 150 = **1 250 €**. Base proportionnelle = usage effectif direct de chaque équipe.

| Équipe | Base | Part | Partagé alloué |
|---|---|---|---|
| web | 1 980 | 23,49 % | 293,59 |
| data | 2 450 | 29,06 % | 363,29 |
| ml | 1 600 | 18,98 % | 237,25 |
| platform | 2 400 | 28,47 % | 355,87 |
| **Total** | 8 430 | 100 % | **1 250,00** |

En parts égales, chaque équipe porterait 312,50 € : ml paierait plus que sa consommation relative. Validation : 1 250 réparti / 1 250 partagé = **100 %**. La part `platform` est ensuite redistribuée aux équipes consommatrices du cluster (voir [Kubernetes](06-kubernetes.md)).

### Split calculé par le fournisseur (FOCUS `Allocated*`, depuis 1.3)
- `AllocatedMethodId` non null = ligne issue d'un split du fournisseur ; méthode documentée par le fournisseur (`AllocatedMethodDetails` : JSON avec `Elements`, `AllocatedRatio`, `UsageQuantity`…).
- `ResourceId` reste la ressource **partagée** ; `AllocatedResourceId` / `AllocatedResourceName` = le consommateur ; `AllocatedResourceId` null = **reste non alloué** ; `AllocatedServiceName` (1.5) = service consommateur.

```sql
-- Coût effectif par consommateur d'une ressource partagée, avec le reste non alloué
SELECT ResourceId, COALESCE(AllocatedResourceId, 'Unallocated') AS target,
       SUM(EffectiveCost) AS effective
FROM CostAndUsage
WHERE ChargeCategory = 'Usage' AND AllocatedMethodId IS NOT NULL
GROUP BY ALL ORDER BY ResourceId, effective DESC;
```
Côté AWS CUR, les lignes de split s'**ajoutent** aux lignes de l'instance (*the shared resource's own line item keeps its total usage and cost*) : sommer les deux compte le coût deux fois (voir [Kubernetes](06-kubernetes.md)).

## Méthode d'allocation par type de ressource

| Type de ressource | Méthode recommandée | Donnée |
|---|---|---|
| Ressource dédiée à une équipe | Directe (tag ou compte) | `Tags`, `SubAccountName` |
| Environnement complet (dev, sandbox) | Hiérarchie | Subscription / account / project |
| Engagement (RI, savings plan, CUD) | Amorti sur l'usage couvert ; **Unused** au central ou au prorata | `EffectiveCost`, `CommitmentDiscountStatus` |
| Plateforme data partagée | Proxy : DBU ou temps de calcul par job / tag | `system.billing.usage`, tags de cluster / job (voir [Tables système](../06-azure-databricks-finops/05-tables-systeme.md)) |
| Cluster Kubernetes | Requests / usage / max + idle | OpenCost, split cost allocation |
| Réseau partagé, observabilité, sécurité | Proxy (Go, logs ingérés) ou proportionnel | Métriques de monitoring |
| Support, taxes, crédits globaux | Proportionnel à la dépense directe | `ChargeCategory` |

## Tableaux de comparaison / de décision

| Besoin | Réponse |
|---|---|
| Allouer sans dépendre des tags | Hiérarchie : un compte / subscription par produit × environnement |
| Bloquer les ressources sans `CostCenter` | `deny` (au niveau RG ou ressource) |
| Corriger sans bloquer les déploiements | `modify` (+ remédiation pour l'existant) ou `audit` pour mesurer |
| Tags d'abonnement visibles dans les coûts sans retaguer | Tag inheritance de Cost Management (Azure) |
| Rendre visibles des tags AWS déjà posés | Activer les cost allocation tags (+ backfill jusqu'à 12 mois) |
| Répartir le support | Proportionnel à la dépense directe |
| Répartir un hub réseau | Proxy (Go traités par spoke) |
| Allouer des API IA sans tags | Clé d'API par équipe + passerelle ; `CredentialId` / `PrincipalId` |

## Pièges d'examen
- « Tagué = alloué » → **non** : un cluster tagué `platform` reste un coût **partagé**.
- « Un tag ajouté aujourd'hui recolore l'historique » → non (hors backfill de statut AWS ou héritage Azure sur le mois courant).
- « `modify` corrige automatiquement toutes les ressources existantes » → non, il faut une **tâche de remédiation**.
- « Sans bloquer les déploiements » → `modify` ou `audit`, pas `deny`.
- « Exclure du showback ce qui ne se tague pas » → non : règle explicite de coût partagé.
- « Le backfill AWS ajoute le tag aux usages passés » → non, il change seulement l'activation des clés sur les mois passés.
- « L'héritage de tags Azure modifie les ressources » → non, seulement les enregistrements d'usage.
- Calculer la couverture en `BilledCost` : un engagement payé d'avance fausse le ratio ; utiliser `EffectiveCost`.
- Laisser les coûts d'API IA en non alloué : la réponse attendue est l'**instrumentation**.

## Questions flash
1. Définition Framework de l'Allocation ?
<details><summary>Réponse</summary>

*« Define strategies to assign and share cost and usage using accounts, tags, labels, and other metadata »*.
</details>

2. Formule de l'Allocation Accuracy Index ?
<details><summary>Réponse</summary>

(Directly Attributed Costs / Total Infrastructure Costs) × 100.
</details>

3. Quelle base de coût pour le KPI de tagging compliance de finops.org ?
<details><summary>Réponse</summary>

Les coûts **effectifs** (`EffectiveCost`) : coût effectif conforme / coût effectif total × 100.
</details>

4. Qui peut activer les cost allocation tags dans une organisation AWS ?
<details><summary>Réponse</summary>

Le compte de gestion (management account) ; un compte autonome pour lui-même.
</details>

5. Sur combien de mois le backfill AWS peut-il remonter ?
<details><summary>Réponse</summary>

Depuis le 1er du mois courant ou de l'un des 12 mois précédents.
</details>

6. Que fait l'héritage de tags de Cost Management Azure ?
<details><summary>Réponse</summary>

Il applique les tags de facturation, subscription et resource group aux enregistrements d'usage des ressources enfants, pour le mois courant, sans toucher aux ressources.
</details>

7. Une politique `modify` est assignée, les ressources existantes restent sans tag. Pourquoi ?
<details><summary>Réponse</summary>

`modify` agit à la création et à la mise à jour ; l'existant exige une tâche de remédiation avec identité managée.
</details>

8. Comment allouer la part Unused d'un savings plan ?
<details><summary>Réponse</summary>

Décision documentée : au central (équipe acheteuse) ou au prorata de l'usage couvert ; elle reste visible comme gaspillage d'engagement.
</details>

9. Dans un split FOCUS, que signifie `AllocatedResourceId` null ?
<details><summary>Réponse</summary>

La part de la ressource partagée qui n'a pas été attribuée à un consommateur (reste non alloué).
</details>

10. Coût partagé de 1 250 € entre 4 équipes de base 1 980 / 2 450 / 1 600 / 2 400 : part de data en proportionnel ?
<details><summary>Réponse</summary>

1 250 × 2 450 / 8 430 = **363,29 €**.
</details>

## Points non confirmés
- GCP : le moyen de **refuser** la création d'une ressource sans label (contraintes personnalisées d'Organization Policy) n'a pas été vérifié sur la documentation Google ; l'examen FCE reste neutre vis-à-vis des fournisseurs.

## Sources
- https://learn.microsoft.com/en-us/azure/cost-management-billing/dataset-schema/cost-usage-details-focus — colonne `x_ResourceGroupName` de l'export FOCUS Azure
- https://www.finops.org/framework/capabilities/allocation/ — définition, activités, KPIs (AAI, validation), Crawl/Walk/Run
- https://www.finops.org/framework/capabilities/reporting-analytics/ — « Overall Tagging Compliance is greater than 90% »
- https://www.finops.org/kpi/percentage-of-csp-cloud-costs-that-are-tagging-policy-compliant/ — formule en coûts effectifs, pas de cible imposée
- https://focus.finops.org/docs/use-cases/v1-4/analyze-tag-coverage/ — requête officielle de couverture
- https://focus.finops.org/docs/specification/v1-5/features/data-generator-calculated-split-cost-allocation/ — colonnes `Allocated*` et requêtes
- https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-alloc-tags.html — types de tags, activation, compte de gestion, 24 h
- https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-allocation-backfill.html — backfill 12 mois, pas de tags ajoutés au passé
- https://learn.microsoft.com/en-us/azure/cost-management-billing/costs/enable-tag-inheritance — tag inheritance
- https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-policies — définitions intégrées de tags (deny, modify, append), remédiation
- https://docs.aws.amazon.com/cur/latest/userguide/split-cost-allocation-data.html — split cost allocation dans CUR
- https://www.finops.org/wg/finops-for-ai-overview/ — allocation des API IA par clé et passerelle
