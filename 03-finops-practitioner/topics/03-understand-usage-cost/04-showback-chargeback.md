# Showback vs Chargeback — FinOps Certified Practitioner
> Fiche détaillée du sujet « Showback vs Chargeback » de la mind map de [03 — Understand Usage & Cost](../03-understand-usage-cost.md). Domaine officiel : **Understand Usage & Cost** (Allocation, Reporting & Analytics, qui produisent le showback) et **Manage the FinOps Practice** (capability *Invoicing & Chargeback*).

## L'essentiel en 5 lignes
- **Principe** : le showback **montre** la consommation réelle ; le chargeback l'**impute** aux budgets P&L. La différence officielle : la **formalité**.
- **Showback toujours requis** dans toute pratique FinOps ; **chargeback** seulement si la politique comptable de l'organisation l'exige.
- **Aucun n'est plus mature** que l'autre ; chaque capability a sa propre échelle Crawl, Walk, Run.
- Le chargeback relève d'**Invoicing & Chargeback** (*Manage the FinOps Practice*) ; le showback, d'Allocation et de Reporting & Analytics.
- Showback en coût **amorti** ; rapprochement de facture en **BilledCost** ; une ligne Correction sur période close déclenche un **ajustement** (true-up).

## Définitions officielles

| Terme | Terminologie FinOps | En pratique |
|---|---|---|
| **Showback** | Rapport sur la consommation IT réelle ; *« is used for awareness and visibility across the organization »* | Dashboard ou rapport par équipe, produit, environnement |
| **Chargeback** | *« charges actual consumption spend of IT services to P&L budgets »* | Écriture comptable vers les cost centers ; rapports parfois appelés **« invoices »** en interne |
| Point commun | Les deux sont des **stratégies d'allocation** et s'appuient sur la **même allocation** | Sans allocation fiable, ni l'un ni l'autre ne tient |

- Phrases officielles (page Invoicing & Chargeback) :
  - *« The primary difference … is the formality »* : le chargeback passe par une **écriture formelle** dans les budgets comptables officiels ;
  - *« Showback is always required in any FinOps practice, but chargeback is dependent on organizational accounting policies. »*
- Le **showback** est cité comme cas d'usage de *Reporting & Analytics* (*« Showback reporting »*), et la maturité Walk de cette capability parle de *« granular reporting supports KPI tracking and showback »*. Voir [05 — Reporting & Analytics](05-reporting-analytics.md).
- L'**Allocation strategy** décrit comment les coûts sont rattachés à l'organisation : showback aux équipes, chargeback à la finance, cost centers. Voir [03 — Allocation](03-allocation.md).

## Le showback, toujours requis
### Pourquoi le showback est toujours requis
- Il met en œuvre deux principes : **« Everyone takes ownership for their technology usage »** (on ne peut pas être responsable de ce qu'on ne voit pas) et **« FinOps data should be accessible, timely, and accurate »**.
- Il est possible **à toute granularité** (équipe, application, environnement, ressource), indépendamment des unités budgétaires.
- Il sert de base à tout le reste : unit economics, anomalies routées vers le bon propriétaire, forecasts par équipe.
- En **Walk** (Allocation), les propriétaires de plateformes partagées font du **showback** à leurs clients internes ; en **Run**, ils passent au **chargeback complet**.

### Ce qu'un bon rapport de showback contient
- Coût **amorti** (EffectiveCost) par propriétaire : un achat d'engagement payé d'avance ne doit pas créer un pic sur le mois d'achat.
- **Part des coûts partagés** répartis, distinguée des coûts directs.
- Ligne **non alloué** visible.
- Métadonnées du rapport (KPI de Reporting & Analytics) : **périmètre, devise, base de coût, dernier rafraîchissement réussi**, distinction **réel / estimé / prévision**, périodes **périmées ou incomplètes** signalées.

## Le chargeback, selon la politique comptable
### Quand faire du chargeback
- Seulement si la **politique comptable** de l'organisation l'exige (ex. chaque BU porte ses coûts IT dans son P&L).
- Granularité limitée à celle des **unités budgétaires** (cost centers) et du **plan comptable** (codes GL).
- Délais imposés par la **clôture comptable** : le chargeback suit le calendrier de la Finance.

### La capability Invoicing & Chargeback (Manage the FinOps Practice)
- **Définition** : *« Developing specific reporting, service provider invoice reconciliation workflows and chargeback models »* en coordination avec la Finance, pour l'aider à imputer le coût **facturé** aux cost centers dans les **formats et délais** de la comptabilité.
- **Activités** :
  - **Invoicing** : gérer les **bons de commande** (PO) avec les fournisseurs, comprendre les formats de facture, définir les procédures et la politique de **rapprochement** ;
  - **Chargeback** : coordonner les décisions de finance et de comptabilité, rapporter les chargebacks aux propriétaires de budget, soutenir la **clôture**, traiter **ajustements et corrections**.
- Détails côté pratique (délais de facture, estimations puis *true-up*) : [Manage the FinOps Practice — Rules and Money](../06-manage-finops-practice/03-rules-and-money.md).

### Personas d'Invoicing & Chargeback

| Persona | Responsabilités |
|---|---|
| **FinOps Practitioner** | Reçoit et route les factures, les **valide chaque mois avec la Finance**, maintient la source de données d'allocation, fournit les données de **true-up** pour la clôture |
| **Finance** | **Passe les écritures** de chargeback, explique les écarts budgétaires, fournit le **codage GL** et les écritures de true-up |
| **Procurement** | PO et conditions de paiement ; conseil sur les achats **marketplace** |
| **Engineering** | Suit les politiques de tags et de comptes, revoit les coûts alloués, **valide le chargeback des services partagés** qu'il possède |
| **Product** | Revoit ses coûts mensuels, comprend l'impact budgétaire, priorise l'optimisation |
| **Leadership** | Revoit les dépenses dont il est responsable, fixe les **métriques de succès** du chargeback |

### Maturité d'Invoicing & Chargeback

| Crawl | Walk | Run |
|---|---|---|
| Chargeback via **tableurs** et **écritures manuelles** | **Conversion de devise** intégrée au fichier de chargeback mensuel | Chargeback **entièrement automatisé** chaque mois dans le système financier |
| Coûts partagés (ex. support entreprise) **gardés au central** | Stratégie de coûts partagés lancée ; la plupart des achats d'engagement imputés **à la consommation** | Les équipes voient coûts directs **et** partagés alloués selon la consommation réelle |
| Fichier de chargeback **haut niveau**, sans détail des coûts partagés | Hiérarchie de cost centers plus **granulaire** ; factures validées **à la main** | La Finance rapproche et répond aux questions **sans** l'équipe FinOps centrale |

### KPIs d'Invoicing & Chargeback

| KPI | Ce qu'il mesure |
|---|---|
| **Chargeback Processing Time** | Efficacité entre coût engagé et allocation |
| **% of Invoices Paid On-Time** | Respect des conditions de paiement des fournisseurs |
| **General Ledger Recharge Rate** (total et par cost center) | Dépense dans l'outil de gestion vs montants imputés au **grand livre** |
| **% Accuracy of Chargebacks** | *« Proper charges allocated to the correct cost center »* |
| **% Variance in chargeback estimates vs actuals** | Écart entre estimation et réel |

### Exemple chiffré (illustratif)
Dépense du mois dans l'outil FinOps : **500 000 €**. Imputé au grand livre : **485 000 €**, dont **4 850 €** sur un mauvais cost center. Estimation de chargeback envoyée le J+3 : **470 000 €**.
1. GL Recharge Rate = 485 000 / 500 000 = **97 %** → 15 000 € non imputés (non alloué ou coûts gardés au central) à expliquer.
2. % Accuracy = (485 000 − 4 850) / 485 000 = **99 %**.
3. Variance estimation vs réel = (485 000 − 470 000) / 485 000 ≈ **3,1 %**.
Les formules exactes ne sont pas données par la page : ce sont des calculs de travail.

## Aucun n'est plus mature que l'autre
- Phrase officielle : *« Neither type of reporting should be considered more mature than the other »*.
- Une organisation **Run** peut rester en **showback seul** si sa politique comptable ne demande pas de chargeback ; une organisation **Crawl** peut faire du chargeback (à la main, au tableur).
- La maturité se lit **dans la capability** : chargeback manuel (Crawl) → automatisé (Run) ; showback haut niveau (Crawl) → self-service granulaire (Run).
- Ne pas confondre avec l'Allocation, où la maturité Walk → Run passe du **showback** au **chargeback complet** pour les propriétaires de **plateformes partagées** : c'est un exemple de mise en œuvre, pas une hiérarchie générale des deux méthodes.

## Exemple complet : du showback au chargeback
Mois de mars (EUR). Données FOCUS : BilledCost total **26 300**, EffectiveCost total **15 300** (écart = réservation 1 an de 12 000 € payée d'avance, dont 1 000 € amortis en mars).

### Étape 1 : rapport de showback (base amortie)

| Équipe | Coût direct | Part du support (proportional) | Total montré |
|---|---|---|---|
| web | 3 000 | 432 | **3 432** |
| data | 6 500 | 936 | **7 436** |
| ml | 3 000 | 432 | **3 432** |
| Non alloué (sans tag) | 1 000 | — | **1 000** |
| **Total** | 13 500 | 1 800 | **15 300** |

En-tête du rapport : *périmètre* = comptes cloud de production et hors production ; *devise* = EUR ; *base de coût* = amortie (EffectiveCost) ; *dernier rafraîchissement* = 2 avril 06:00 ; *mars clos* = oui.

### Étape 2 : rapprochement de la facture (Invoicing)
- Somme BilledCost par InvoiceId = **26 300 €** = montant payable : la facture est validée (FinOps Practitioner + Finance).
- Les 11 000 € d'écart entre billed et amorti sont la part de la réservation **non encore consommée** (avril → février).

### Étape 3 : chargeback (si la politique comptable l'exige)
- La Finance décide de la règle : en **Walk**, la plupart des achats d'engagement sont imputés **à la consommation** (1 000 € par mois sur le cost center de web) plutôt qu'au mois d'achat.
- Le support peut être imputé selon la même clé que le showback, ou gardé au **central** (Crawl, ou *informed ignore* explicite).
- Les 1 000 € non alloués : imputés à un cost center « IT central » en attendant l'enquête, ou laissés en suspens selon la politique (choix à documenter).
- Écritures : la Finance passe les écritures avec le **codage GL** ; le Practitioner fournit le fichier.

### Étape 4 : correction en mai
- Un remboursement de **−200 €** sur l'usage data de mars arrive en mai, avec `ChargeClass = Correction` (mars est clos).
- Showback : le rapport de mars est **réédité** ou la correction est affichée comme ajustement en mai, avec une mention claire.
- Chargeback : écriture d'**ajustement** (true-up) sur le cost center de data ; la page cite *« handle adjustments and corrections »* parmi les activités.

## Passer du showback seul au chargeback : points d'attention

| Point | Pourquoi | Qui |
|---|---|---|
| Allocation fiable et acceptée | Une erreur d'allocation devient une **erreur comptable** | Practitioner, Engineering |
| Règles de partage validées | Les équipes contestent ce qu'elles paient | **Finance** (décide des % de partage) |
| Correspondance cost centers ↔ regroupements | Le chargeback ne descend pas plus bas que les unités budgétaires | Finance |
| Base de coût et traitement des engagements | Facturé au mois d'achat ou à la consommation ? | Finance, Practitioner |
| Devise | Conversion intégrée au fichier mensuel (Walk) | Finance |
| Calendrier de clôture | Fichier livré à temps pour la clôture | Practitioner |
| Processus de contestation et de correction | Ajustements, true-up | Finance, Practitioner |

## Anciens noms et correspondances

| Ancien nom (banque de questions) | Nom actuel | Domaine actuel |
|---|---|---|
| Data Analysis and Showback | **Reporting & Analytics** | Understand Usage & Cost |
| Cost Allocation (Metadata & Hierarchy) | **Allocation** | Understand Usage & Cost |
| Managing Shared Cost | fusionné dans **Allocation** | Understand Usage & Cost |
| Chargeback & Finance Integration | **Invoicing & Chargeback** | **Manage the FinOps Practice** |

## Showback et chargeback dans les phases et la maturité
- Phase **Inform** : le showback donne la visibilité et l'allocation ; c'est la condition de l'accountability. Voir [Inform](../02-phases-maturite/01-inform.md).
- Le chargeback ne fait pas « monter » la pratique d'un niveau : il répond à une **exigence comptable**.
- Une organisation peut avoir un showback **Run** (self-service, quasi temps réel) et aucun chargeback, ou un chargeback **Crawl** (tableur) avec un showback **Walk** : chaque capability a sa propre maturité.
- Signal d'alerte : un chargeback sans showback préalable fait payer des équipes qui n'ont **jamais vu** leurs coûts ; elles contestent au lieu d'optimiser.

## Comparaison détaillée

| | **Showback** | **Chargeback** |
|---|---|---|
| Action | **Montrer** les coûts | **Imputer** la dépense aux budgets et au P&L |
| Écriture comptable | Non | Oui, intégration avec la Finance |
| Obligatoire ? | **Toujours requis** | Si la **politique comptable** l'exige |
| Granularité | Toute granularité | Celle des unités budgétaires |
| Base de coût usuelle | **Amortie** (EffectiveCost) | Coût **facturé** rapproché, imputé selon les règles de la Finance (synthèse) |
| Rythme | Quotidien à mensuel, self-service | Calendrier de **clôture** comptable |
| Capability | Allocation + Reporting & Analytics | **Invoicing & Chargeback** |
| Domaine | Understand Usage & Cost | **Manage the FinOps Practice** |
| Maturité | **Aucun n'est plus mature que l'autre** | idem |

### Chaîne de bout en bout
1. **Data Ingestion** : données FOCUS (BilledCost, EffectiveCost).
2. **Allocation** : tags + hiérarchie + règles de partage → coût par propriétaire.
3. **Reporting & Analytics** : rapports de **showback**.
4. **Invoicing & Chargeback** : rapprochement des **factures** (BilledCost par InvoiceId), puis écritures de **chargeback** vers les cost centers (si la politique l'exige).
5. **Corrections** : une ligne `ChargeClass = Correction` (période close) déclenche un **ajustement** du chargeback déjà passé.

## Tableaux de comparaison / de décision

| Situation | Réponse |
|---|---|
| L'entreprise veut responsabiliser les équipes, sans changer la comptabilité | **Showback** |
| Les BU doivent porter leurs coûts IT dans leur P&L | **Chargeback** (en plus du showback) |
| Question « quelle méthode est la plus mature ? » | **Aucune** |
| Chargeback fait au tableur, écritures manuelles | **Crawl** d'Invoicing & Chargeback |
| Chargeback automatisé chaque mois dans le système financier | **Run** |
| Pic de showback le mois d'un achat upfront | Passer le rapport en **amorti** |
| Le support entreprise n'apparaît dans aucun chargeback | Crawl (gardé au central) ou *informed ignore* explicite |
| Écart entre l'outil FinOps et le grand livre | **GL Recharge Rate** à analyser |

## Pièges d'examen
- « Le chargeback est plus mature que le showback » → **faux**.
- « Le showback est optionnel une fois le chargeback en place » → **faux** : **toujours requis**.
- « Le chargeback est une capability d'Understand Usage & Cost » → **faux** : **Invoicing & Chargeback**, *Manage the FinOps Practice*.
- « Le showback passe des écritures au grand livre » → **faux** : c'est le **chargeback**.
- « Il faut un chargeback avant de définir une stratégie d'allocation » → **inverse** : l'allocation vient d'abord.
- « Showback et chargeback diffèrent par la granularité » → la différence officielle est la **formalité** (écriture dans les budgets).
- Une question ancienne peut citer *Data Analysis and Showback* (→ Reporting & Analytics) ou *Chargeback & Finance Integration* (→ Invoicing & Chargeback).
- « En Crawl, le support entreprise est réparti dans le chargeback » → **non** : en Crawl il est **gardé au central** ; fichier haut niveau sans détail du partagé.
- « Un remboursement sur un mois clos ne touche pas le chargeback » → **faux** : ligne `ChargeClass = Correction` → **ajustement** (true-up) à passer.
- « La Finance applique les tags pour le chargeback » → **non** : Engineering suit les politiques de tags ; Finance fournit le **codage GL** et passe les écritures.

## Questions flash
1. Quelle est la différence principale entre showback et chargeback selon le Framework ?
<details><summary>Réponse</summary>

La **formalité** : le chargeback envoie la dépense dans les **budgets comptables officiels**.
</details>

2. Le showback est-il obligatoire ?
<details><summary>Réponse</summary>

Oui, **toujours requis** dans toute pratique FinOps.
</details>

3. De quoi dépend le chargeback ?
<details><summary>Réponse</summary>

Des **politiques comptables** de l'organisation.
</details>

4. Dans quelle capability et quel domaine se trouve le chargeback ?
<details><summary>Réponse</summary>

**Invoicing & Chargeback**, domaine **Manage the FinOps Practice**.
</details>

5. Lequel est le plus mature ?
<details><summary>Réponse</summary>

**Aucun** : *neither … should be considered more mature*.
</details>

6. Marque Crawl du chargeback ?
<details><summary>Réponse</summary>

**Tableurs** et **écritures manuelles** ; coûts partagés gardés au central ; fichier haut niveau.
</details>

7. Marque Run du chargeback ?
<details><summary>Réponse</summary>

Chargeback **entièrement automatisé** chaque mois dans le système financier ; la Finance rapproche sans l'équipe FinOps.
</details>

8. Que compare le General Ledger Recharge Rate ?
<details><summary>Réponse</summary>

La dépense dans l'outil de gestion et les montants **imputés au grand livre** (total et par cost center).
</details>

9. Quelle persona passe les écritures de chargeback et fournit le codage GL ?
<details><summary>Réponse</summary>

**Finance**.
</details>

10. Comment appelle-t-on parfois les rapports de chargeback en interne ?
<details><summary>Réponse</summary>

Des **« invoices »** (factures internes).
</details>

## Sources
- https://www.finops.org/framework/capabilities/invoicing-chargeback/ — définition, formalité, showback toujours requis, aucun plus mature, activités, personas, maturité, KPIs, domaine Manage the FinOps Practice
- https://www.finops.org/assets/terminology/ — définitions de showback et chargeback, « invoices » internes
- https://www.finops.org/framework/capabilities/allocation/ — allocation strategy (showback, chargeback, cost centers), showback puis chargeback des plateformes partagées
- https://www.finops.org/framework/capabilities/reporting-analytics/ — showback reporting, métadonnées des rapports
- https://www.finops.org/framework/previous-capabilities/analysis-showback/ — ancienne capability Data Analysis and Showback
