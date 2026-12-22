# Engagements Azure — FinOps Certified Engineer
> Fiche détaillée du sujet « Engagements Azure » de la mind map de [06 — FinOps appliqué à Azure et Databricks](../06-azure-databricks-finops.md). Domaine officiel : **hors programme officiel** (fiche d'application) ; thèmes FCE transposés : **Optimizations** (tarif), **Partnerships**.

## L'essentiel en 5 lignes
- **Principe** : optimiser l'usage d'abord, puis couvrir la **base stable** ; en général, plus l'engagement est rigide, plus il est remisé.
- **Reservation** : produit, région, taille, 1 ou 3 ans, appliquée **en premier** ; achetée après le 1er février 2027, plus échangeable si un savings plan couvre le service.
- **Savings plan** : montant en $ par heure, appliqué **après** les reservations ; l'heure non consommée est perdue ; ni annulation ni remboursement.
- **DBCU** : pool prépayé, décompté au ratio du prix catalogue, couvrant **seulement les DBU** ; achat définitif ; charge couverte à 0 dans l'actual.
- **VM du classic** : reservations et savings plans compute s'y appliquent comme à toute VM `Microsoft.Compute` ; jamais aux VM spot.

## Reservations : engagement sur une ressource, appliqué en premier

### Ce que c'est
- Remise en échange d'un engagement de **1 ou 3 ans** sur un produit précis (VM, SQL Database, Cosmos DB, App Service, Azure OpenAI PTU…), une **région** et une **taille**.
- **Instance size flexibility** (VM) : la remise s'applique aux autres tailles du même *groupe de flexibilité* de la série, au ratio de taille. Elle n'est pas touchée par la nouvelle politique d'échange.
- **Paiement** : upfront ou mensuel.
- **Scopes** : single resource group, single subscription, **management group**, **shared** (toutes les subscriptions éligibles du contexte de facturation ; en EA, l'enrollment).
- Remise **plus profonde** qu'un savings plan, mais plus rigide : convient aux charges **stables et prévisibles**.

### Ordre d'application
Azure applique d'abord les **reservations** (plus restrictives, en général plus remisées), ensuite les **savings plans** : si la VM X a la plus forte remise savings plan de l'heure mais qu'une reservation compatible existe, c'est la reservation qui est consommée. But : limiter le gaspillage.

### Échanges et remboursements (état au 16/12/2026)

| Règle | Détail |
|---|---|
| Nouvelle politique d'échange | Achats **après le 1er février 2027** : **non échangeables** si le service est couvert par les savings plans (VM, App Service, SQL Database…) |
| Achats antérieurs | Gardent le droit à **un dernier échange** |
| Exclus de ce changement | Produits en fin de vie, services non couverts par les savings plans (ex. **Azure VMware Solution**), clouds sans savings plans |
| Échange autorisé | Dans la **même famille** (VM ↔ Dedicated Host ↔ AVS ↔ Nutanix BareMetal ; SQL MI ↔ SQL DB ↔ Elastic Pool) ; peut changer région, terme, taille, quantité partielle |
| Valeur | Le nouvel engagement total doit être ≥ **l'engagement restant** de l'ancien ; nouveau terme qui démarre à l'échange |
| Remboursement | Total annulé ≤ **50 000 USD** par **12 mois glissants**, par billing profile ou enrollment (par client en CSP) ; calcul au prorata des jours restants, au plus bas du prix d'achat et du prix actuel |
| Frais | Pas de frais de résiliation aujourd'hui ; **12 %** possibles à l'avenir |
| Non échangeables ni remboursables | Plans **Red Hat**, **SUSE**, tous les **pre-purchase plans** (dont le DBCU) |
| Droits | **Owner** ou **Reservation administrator** sur la reservation order |
| Trade-in | Reservation → **savings plan** possible, politique inchangée |

- Règle à retenir : la date du **1er février 2027** (achats postérieurs non échangeables pour les services couverts par les savings plans).
- Exemple de plafond (doc) : reservation 3 ans à 3 000 USD par mois (108 000 USD au total). Avec le plafond de 50 000 USD, impossible d'annuler avant d'avoir payé 58 000 USD.
- Les remboursements issus d'un **échange** ne comptent pas dans le plafond de 50 000 USD.

### Les VM du compute classic Databricks sont-elles couvertes ?
Oui, comme toute VM Azure. La doc des reservations de VM précise que la remise s'applique automatiquement à tout usage de VM correspondant dont le *ConsumedService* est `Microsoft.Compute`, quel que soit le service qui a créé la VM. Les VM du managed RG sont des VM `Microsoft.Compute` : une reservation de même série, région et taille s'y applique si son scope les couvre (**shared**, **management group** ou **subscription**) ; un savings plan compute aussi.
- Contrôle : colonne *ConsumedService* des lignes du managed RG dans l'export de coûts.
- **Spot** : jamais couvert (Azure ne propose pas de reservations pour les Spot VMs).
- Le cluster peut changer de type de nœud au fil des policies et des runtimes : risque de reservation inutilisée. Pour ces VM changeantes, préférer un **savings plan** compute.
- Le scope *single resource group* viserait un RG géré par Databricks : préférer subscription ou shared.

## Savings plans : engagement horaire en dollars

### Types et couverture

| Type | Couvre | Remise max (doc) |
|---|---|---|
| **Compute** | Infrastructure : VM, App Service, Functions Premium, Container Instances, Dedicated Host, Container Apps, Spring Apps Enterprise | Jusqu'à **65 %** |
| **Databases** | Infrastructure et IP logicielle : SQL Database (dont Hyperscale, serverless), SQL MI, PostgreSQL, MySQL, Cosmos DB, DocumentDB, DMS, licences horaires SQL Server sur VM et Arc | Jusqu'à **35 %** |

- Compute : **ni logiciel, ni réseau, ni stockage** (la licence passe par Azure Hybrid Benefit).
- La remise dépend du produit et du terme, **pas du montant** engagé. Prix des savings plans en USD pour MCA / MPA, en devise locale pour EA ; facturé en devise locale.
- Contrats : EA (offres MS-AZR-0017P ou MS-AZR-0148P), MCA, MPA. Paiement upfront ou mensuel, **même coût total**.

### Application horaire
1. Chaque heure, Azure prend l'usage éligible du scope au **plus fort pourcentage de remise** et déduit (taux savings plan × quantité) de l'engagement horaire.
2. Il continue jusqu'à épuiser l'engagement ou l'usage éligible. Au-delà : prix à la demande.
3. L'engagement non consommé de l'heure **expire** (*use-it-or-lose-it*).
4. Plusieurs plans : le **3 ans** d'abord, puis le scope le **plus restrictif**.
5. Si une remise de consommation (ACD) donne un taux plus bas, Azure prend **le plus bas** des deux.
6. **Fenêtre de 48 h** : l'usage arrivant jusqu'à 48 h après l'heure est réintégré ; l'utilisation affichée peut dépasser temporairement 100 %.

- Prix des savings plans révisables le **1er du mois**, appliqués à tous les plans actifs. Pas de renouvellement automatique par défaut.
- **Annulation et remboursement : impossibles.** Seule voie d'entrée flexible : le **trade-in** de reservations.
- Recommandations d'achat : **Azure Advisor**, l'écran d'achat du portail, l'API *Benefit Recommendations*.

### Exemple chiffré d'application
Engagement compute de **10 $/h**. Pendant une heure : VM A (on-demand 8 $/h, taux savings plan 4 $/h, remise 50 %) et VM B (on-demand 10 $/h, taux 7 $/h, remise 30 %).
- A d'abord (50 % > 30 %) : 4 $ déduits, reste 6 $.
- B : 6 $ couvrent 6/7 de l'heure de B ; le reste (1/7 × 10 $ ≈ 1,43 $) est payé à la demande.
- Coût de l'heure : 10 $ (engagement) + 1,43 $ = **11,43 $** au lieu de 18 $.
- Heure creuse où seule A tourne : 4 $ consommés, **6 $ perdus**, coût 10 $ pour 8 $ d'usage à la demande : l'engagement surdimensionné coûte plus que l'on-demand.

## Pré-achat Databricks (DBCU) : les DBU seulement

### Fonctionnement

| Élément | Valeur |
|---|---|
| Achat | Portail → Reservations → *Azure Databricks* ; nombre de **DBCU** ; terme **1 ou 3 ans**, upfront |
| Couverture | **Tous les workloads et tiers** Databricks (classic, serverless, SQL, model serving…), **DBU seulement** ; ni compute (VM), ni stockage, ni réseau |
| Décompte | Au **ratio du prix catalogue** du workload : 1 DBU *All-purpose Premium* = **0,55 DBCU** ; 1 DBU *Jobs Premium* = **0,30 DBCU** |
| Expiration | **Pas horaire** : utilisable à tout moment pendant le terme ; le plan qui **expire le premier** est consommé d'abord |
| Attribution | Automatique, sans assigner le plan aux workspaces |
| Scopes | Single RG, single subscription, shared, management group |
| Après achat | Changement de scope et de RBAC possibles ; **pas de split ni de merge** |
| Annulation, échange | **Impossibles** (« all purchases are final ») |
| Droits | Owner de l'EA / MCA ou de la subscription, ou **Reservation Purchaser** ; en EA, l'option *Reserved Instances* doit être activée dans les policies |
| Suivi | Portail → Reservations → le plan : utilisation à date et unités restantes |
| Dans les données | La charge à la demande des DBU couverts apparaît **à 0** dans l'usage actual |

- **Photon augmente le nombre de DBU** consommés : il augmente donc la vitesse de consommation du pool.
- Le DBCU n'apparaît **pas** dans `system.billing.usage` ni `system.billing.cost` (prix catalogue, sans engagement) : la vérité est la facture Azure (voir [05 — Tables système](05-tables-systeme.md)).

### Dimensionner : normaliser 12 mois d'usage en DBCU (exercice Partnerships)
Méthode doc : calculer les DBU par workload et tier, les convertir en DBCU avec les ratios, puis projeter sur 1 ou 3 ans.

| Workload (12 derniers mois) | DBU | Ratio DBCU / DBU | DBCU |
|---|---|---|---|
| Jobs Premium | 400 000 | 0,30 | 120 000 |
| All-purpose Premium | 150 000 | 0,55 | 82 500 |
| Total | | | **202 500** |

Avant d'acheter : migrer les jobs planifiés de l'all-purpose vers le job compute ([07 — Leviers](07-leviers.md)). Si 100 000 DBU all-purpose deviennent du job compute : 100 000 × (0,55 − 0,30) = 25 000 DBCU de moins, soit une base d'environ **177 500 DBCU/an**. On engage une **fraction de cette base stable** (par exemple 80 %, soit 142 000 DBCU), pas le pic, parce que l'achat est définitif. Les ratios des autres SKU (serverless, SQL) se lisent sur la page de prix Azure Databricks.

```sql
-- DBU des 12 derniers mois par SKU, base de la normalisation DBCU (ratios à reporter à la main)
SELECT sku_name, ROUND(SUM(usage_quantity), 0) AS dbu_12m
FROM system.billing.usage
WHERE usage_unit = 'DBU' AND usage_date >= add_months(current_date(), -12)
GROUP BY sku_name
ORDER BY dbu_12m DESC;
```

## Azure Hybrid Benefit : réutiliser ses licences
- Concept neutre : **license optimization / BYOL** (capability *Licensing & SaaS*, voir [FOCP — Licensing & SaaS](../../../03-finops-practitioner/topics/05-optimize-usage-cost/04-licensing-saas.md)).
- Windows Server : licences cœur avec **Software Assurance** ou abonnement qualifiant ; **8 licences cœur minimum par VM** (même pour 4 cœurs), puis autant que de cœurs ; 1 licence processeur = 16 licences cœur.
- Activation : `licenseType = Windows_Server` ; changement **sans redémarrage** (simple drapeau de métadonnées). Retour au paiement à l'usage : `licenseType = None`.

```bash
az vm update -g rg-app -n vm-app01 --set licenseType=Windows_Server
az vm list --query "[?licenseType=='Windows_Server'].{name:name, rg:resourceGroup}" -o table
```
```powershell
$vm = Get-AzVM -ResourceGroupName rg-app -Name vm-app01
$vm.LicenseType = "Windows_Server"
Update-AzVM -ResourceGroupName rg-app -VM $vm
```
- Sans objet pour les VM **Linux** du compute classic Databricks. Cumulable avec une reservation ou un savings plan (qui ne couvrent pas la licence).

## Engagements pour l'IA (catégorie FinOps for AI)

| Option Foundry / Azure OpenAI | Facturation | Engagement |
|---|---|---|
| **Standard** | Au token | Aucun |
| **Batch** | Au token, taux remisé, résultats asynchrones | Aucun |
| **Priority processing** | Au token, taux prioritaire | Aucun |
| **Provisioned** (PTU) | **Par PTU et par heure, quel que soit le nombre de tokens** | **Azure reservation 1 mois ou 1 an** sur le meter PTU, par type (Global, Data Zone, Regional) |

- La reservation **ne garantit pas la capacité** : créer d'abord le déploiement (capacité confirmée), puis réserver. Quota ≠ capacité.
- **Spillover** : un déploiement provisionné saturé (429) renvoie le surplus vers un déploiement **standard** du même resource : base réservée + pics au token.
- Ne pas monter et descendre le PTU au fil du trafic pour rester en horaire : la capacité peut manquer au retour, et l'horaire à forte utilisation coûte plus que la reservation.
- Côté Databricks : *provisioned throughput* des foundation model APIs facturé en DBU par heure, couvrable par le DBCU puisqu'il s'agit de DBU (voir [06 — Modèle de coût](06-modele-de-cout.md)).

## Partnerships : avec qui négocier

| Interlocuteur | Sujet |
|---|---|
| **Finance et achats** (Procurement) | Budget d'engagement, upfront ou mensuel, amortissement, chargeback |
| **Équipe compte Microsoft** (EA / MCA) | Remises négociées (ACD), reservations, savings plans, échanges, MACC |
| **Équipe compte Databricks** | Pré-achat DBCU (ou contrat de commit direct), ratios, projection |
| **Ingénierie** | Plan d'optimisation et feuille de route (migration serverless, changement de séries) avant l'engagement |

Voir [FCE — Partnerships](../03-optimisation-tarif/06-partnerships.md) et [FCE — Leviers de tarif](../03-optimisation-tarif/01-leviers.md).

## Tableaux de comparaison / de décision

| | Reservation | Savings plan (compute / databases) | Databricks pre-purchase (DBCU) |
|---|---|---|---|
| Type FCE | *Resource-based commitment* | *Spend-based commitment* | *Prepaid commitment with a vendor* |
| Engagement | Produit, région, taille | $/h, 1 ou 3 ans | Pool de DBCU, 1 ou 3 ans |
| Couvre | La ressource réservée | Compute ou bases éligibles, toutes régions | **DBU seulement**, tous workloads |
| Application | **En premier** | Après les reservations, plus forte remise d'abord | Ratio du prix catalogue, plan qui expire en premier |
| Non consommé | Perdu à l'heure | Perdu à l'heure | **Pas d'expiration horaire** (perdu en fin de terme) |
| Annulation | ≤ 50 000 USD / 12 mois | Impossible | Impossible |
| Échange | Restreint après le 1er février 2027 | Non (trade-in entrant possible) | Non |
| Scopes | RG, subscription, MG, shared | Idem | Idem |

| Situation | Choix |
|---|---|
| VM stables, même série pendant 3 ans | Reservation |
| Parc qui change de série, de région ou passe aux conteneurs | Savings plan compute |
| DBU stables sur 12 mois, après optimisation | DBCU dimensionné sur la base stable |
| VM Windows avec licences SA | Hybrid Benefit (+ reservation ou savings plan) |
| Inférence IA à fort débit continu | PTU + reservation 1 mois ou 1 an, spillover pour les pics |
| Charge intermittente, tolérante aux interruptions | Spot (pas d'engagement) |

Métriques à suivre après achat (couverture, utilisation, taux de remise effectif) : [FCE — Métriques](../03-optimisation-tarif/03-metriques.md). En FOCUS : `CommitmentDiscountId`, `CommitmentDiscountStatus` (*Used* / *Unused*), `ChargeCategory` = *Purchase* pour l'achat, **EffectiveCost** pour l'usage amorti.

## Pièges d'examen
- Croire que le DBCU couvre les **VM** du compute classic : il ne couvre que les DBU.
- Croire qu'un savings plan couvre les **DBU** : c'est l'inverse, les DBU passent par le DBCU.
- Dimensionner un engagement sur le **pic** d'un parc surdimensionné, a fortiori un DBCU **définitif**.
- Penser qu'une reservation achetée en mars 2027 pour des VM reste échangeable : services couverts par les savings plans, donc non.
- Oublier que le savings plan s'applique **après** les reservations : un savings plan acheté en plus d'une reservation qui couvre déjà tout est perdu.
- Lire l'actual et conclure que Databricks « ne coûte rien » : la charge couverte apparaît à 0, il faut l'**amortized**.
- Mettre le **driver en spot** pour « couvrir » le reste par un engagement : un driver évincé tue le job.
- Activer Hybrid Benefit sur des VM Linux Databricks : sans objet.
- Supposer qu'une reservation PTU garantit la capacité.
- Au FCE : répondre « savings plan » au lieu de *spend-based commitment*, « DBCU » au lieu de *prepaid commitment*.

## Questions flash
1. Dans quel ordre Azure applique-t-il reservation et savings plan ?
<details><summary>Réponse</summary>

Reservation d'abord, puis savings plan sur l'usage restant, en commençant par la plus forte remise.
</details>

2. Que couvre un pré-achat Azure Databricks ?
<details><summary>Réponse</summary>

Seulement les DBU, pour tous les workloads et tiers ; ni VM, ni stockage, ni réseau.
</details>

3. Combien de DBCU consomme 1 DBU *Jobs Premium* ? et *All-purpose Premium* ?
<details><summary>Réponse</summary>

0,30 et 0,55 DBCU (ratio au prix catalogue).
</details>

4. Un DBCU peut-il être annulé ou échangé ?
<details><summary>Réponse</summary>

Non, « all purchases are final » ; pas de split ni de merge non plus.
</details>

5. Plafond de remboursement des reservations ?
<details><summary>Réponse</summary>

50 000 USD d'engagement annulé par 12 mois glissants, par billing profile ou enrollment.
</details>

6. Que change le 1er février 2027 ?
<details><summary>Réponse</summary>

Les reservations achetées après cette date ne sont plus échangeables si le service est couvert par les savings plans ; les achats antérieurs gardent un dernier échange.
</details>

7. Que devient l'engagement horaire non consommé d'un savings plan ?
<details><summary>Réponse</summary>

Il est perdu (use-it-or-lose-it), sans report.
</details>

8. Combien de licences cœur minimum pour Hybrid Benefit sur une VM Windows Server ?
<details><summary>Réponse</summary>

8 par VM ; le changement de `licenseType` ne redémarre pas la VM.
</details>

9. Une reservation de PTU garantit-elle la capacité ?
<details><summary>Réponse</summary>

Non : déployer d'abord, réserver ensuite ; termes 1 mois ou 1 an.
</details>

10. Comment voir le coût réel d'un workload couvert par un DBCU ?
<details><summary>Réponse</summary>

En amortized (EffectiveCost en FOCUS) : l'actual montre la charge à 0.
</details>

## Sources
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/exchange-and-refund-azure-reservations — 1er février 2027, 50 000 USD, familles, plans exclus, rôles
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/savings-plan-overview — types, services couverts, pas d'annulation, paiement, contrats
- https://learn.microsoft.com/en-us/azure/cost-management-billing/savings-plan/discount-application — 65 % / 35 %, ordre, reservations d'abord, 48 h, 3 ans d'abord
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepay-databricks-reserved-capacity — DBCU, ratios 0,55 / 0,30, Photon, scopes, achat définitif
- https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/reservation-discount-databricks — plan qui expire en premier, charge à 0
- https://learn.microsoft.com/en-us/azure/cost-management-billing/manage/understand-vm-reservation-charges — remise sur tout usage de VM `Microsoft.Compute`, pas de reservation pour les Spot VMs
- https://learn.microsoft.com/en-us/azure/virtual-machines/windows/hybrid-use-benefit-licensing — 8 cœurs, `licenseType`, sans redémarrage
- https://learn.microsoft.com/en-us/azure/foundry/openai/concepts/provisioned-throughput — PTU/heure, reservations 1 mois / 1 an, capacité, spillover
- https://learn.microsoft.com/en-us/azure/well-architected/service-guides/azure-databricks — DBCU pour les charges stables
