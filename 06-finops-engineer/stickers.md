# Stickers — FinOps Certified Engineer (FCE)

> Un post-it par topic : ce qu'il y a à apprendre, ce qu'il ne faut pas oublier. Une minute par sticker. Le détail est dans chaque topic.

| # | Topic | Poids |
|---|---|---|
| [01](#topic-01) | Comprendre les coûts et les allouer | — |
| [02](#topic-02) | Optimiser l'usage | — |
| [03](#topic-03) | Optimiser le tarif | — |
| [04](#topic-04) | Valeur, estimation et prévision | — |
| [05](#topic-05) | Automatisation et gouvernance (FinOps as code) | — |
| [06](#topic-06) | FinOps appliqué à Azure et Databricks | — |

---

<a id="topic-01"></a>
## 01 · Comprendre les coûts et les allouer

> **Le principe** : piloter le coût cloud demande une donnée fiable et normalisée, attribuée à un propriétaire, puis surveillée ; sans propriétaire, aucune action.

```mermaid
mindmap
  root((Coûts et allocation))
    Cloud journey et drivers
      Repérer les cost drivers
      Chiffrer egress et inter-zone
    Données de facturation
      Construire un pipeline idempotent
      Remplacer le mois, pas ajouter
    FOCUS
      Choisir Billed ou Effective
      Classer les ChargeCategory
    Allocation
      Imposer les tags au provisioning
      Choisir deny, modify ou audit
      Répartir les coûts partagés
    Kubernetes
      Allouer au max request, usage
      Montrer l'idle à part
    Anomalies
      Distinguer budget et anomalie
      Détecter par segment
      Corriger ou ajuster l'attendu
```

**À ne pas oublier**
- **Seul l'achat d'engagement** a `EffectiveCost = 0` ; un forfait de support garde `EffectiveCost = BilledCost`.
- Coût du mois doublé : export quotidien **ajouté au lieu de remplacé** ; Azure : charges tardives jusqu'à **72 h** après la clôture.
- Inter-AZ **0,01 $/Go dans chaque sens** sur AWS (GCP 0,01 $/GiB), **gratuit sur Azure** ; ingress gratuit, egress payant.
- Ratio sur `ListCost` = **taux d'économie total**, pas l'ESR (base **`ContractedCost`** en FOCUS).
- `deny` bloque, `modify` corrige l'existant **avec remédiation**, `audit` mesure ; un tag ajouté **ne recolore pas l'historique**.
- Kubernetes : allouer à l'usage réel laisse **l'idle à traiter** ; un cluster tagué `platform` reste un **coût partagé**.
- Un budget **n'arrête rien** ; anomalie légitime → **ajuster l'attendu et documenter** ; alertes d'anomalie Azure au **scope subscription** seulement.

**Phrase-clé** : « Billed raconte la facture, Effective raconte l'usage »

→ [Topic complet](topics/01-comprendre-couts-allocation.md)

---

<a id="topic-02"></a>
## 02 · Optimiser l'usage

> **Le principe** : payer seulement ce qui sert : supprimer l'inutile, éteindre, réduire, puis choisir une architecture qui suit la demande, sans casser les exigences.

```mermaid
mindmap
  root((Optimiser usage))
    Arbitrer et prioriser
      Tenir deux coins sur trois
      Classer gain, effort, payback
      Séparer savings et avoidance
    Rightsizing et extinction
      Dimensionner sur p95 et p99
      Désallouer le hors prod
      Choisir autoscaling ou scale-to-zero
    Gaspillage et stockage
      Notifier puis supprimer les orphelins
      Placer le bon tier
    Architecture
      Calculer le point de bascule
      Co-localiser calcul et données
    Kubernetes et IA
      Ajuster les requests
      Choisir le plus petit modèle
    Sustainability
      Distinguer les scopes 1, 2, 3
      Décaler dans le temps, l'espace
```

**À ne pas oublier**
- Rightsizer sur **p95 CPU / p99 mémoire**, cycle complet, **pas la moyenne** ; CPU bas et mémoire haute → **changer de famille**.
- **Stopped ≠ deallocated** : seule la désallocation coupe le compute ; hors prod en heures ouvrées = **60 h sur 168** (≈ 64 % économisé).
- Durées minimales Cool, Cold, Archive : **30, 90, 180 j** ; Archive : réhydratation **jusqu'à 15 h**, absent sur ZRS et GZRS.
- Serverless pas toujours moins cher : bascule = **fixe ÷ variable** ; à forte utilisation constante, le **provisionné engagé** gagne.
- **CDN** contre l'egress d'un cluster analytique cross-région → **faux** : co-localiser calcul et données.
- **Cost avoidance** jamais sur la facture, reportée à part ; les **offsets carbone ne baissent pas le SCI**.
- IA : provisioned throughput **payé même inutilisé** ; métrique de tête = **coût par résultat réussi**.

**Phrase-clé** : « La taille avant le tarif »

→ [Topic complet](topics/02-optimisation-usage.md)

---

<a id="topic-03"></a>
## 03 · Optimiser le tarif

> **Le principe** : payer moins cher chaque unité en s'engageant seulement sur la part d'usage qui durera, au bon niveau, sans s'enfermer.

```mermaid
mindmap
  root((Optimiser tarif))
    Leviers
      Choisir resource ou spend-based
      Réserver le spot au rejouable
      Séparer licences et engagement
    Application
      Appliquer R avant S
      Ordonner les scopes Azure
    Métriques
      Distinguer coverage et utilization
      Calculer ESR et break-even
    Portefeuille
      Engager sur le plancher
      Appliquer la règle 1 − d
      Échelonner les achats
    Règles
      Connaître échange et remboursement Azure
      Sortir d'un sur-engagement
    Partnerships
      Centraliser l'achat avec Procurement
      Compter la marketplace au commit
```

**À ne pas oublier**
- Remise affichée (**72 %**) = un **maximum**, l'ESR réel est plus bas ; viser l'**ESR maximal**, pas 100 % de couverture.
- Rentable si utilisation **> 1 − d** (30 % de remise → plus de **70 %**) ; baseline = **plancher**, jamais la moyenne.
- Couverture d'un savings plan : comparer à son **équivalent on-demand**, pas au montant engagé (7 $/h à 30 % couvrent 10 $/h).
- Azure : savings plan **non annulable** ; remboursement **50 000 USD / 12 mois glissants** ; reservations achetées après le **01/02/2027** : échange restreint.
- Les engagements compute **ne couvrent pas les licences** (Hybrid Benefit, **8 cœurs** min) ; une reservation classique **ne garantit pas la capacité**.
- Advisor : recommandations **par subscription**, en **3 ans** par défaut ; savings plan Azure recalculé sous **48 h**.
- Marketplace : seules les offres **éligibles**, achetées par le **bon canal**, comptent dans le commit.

**Phrase-clé** : « Payer 70, servir plus de 70 »

→ [Topic complet](topics/03-optimisation-tarif.md)

---

<a id="topic-04"></a>
## 04 · Valeur, estimation et prévision

> **Le principe** : rapporter chaque euro à ce qu'il produit, le chiffrer avant de construire, et donner à l'ingénieur un signal sur lequel il peut agir.

```mermaid
mindmap
  root((Valeur et prévision))
    Unit economics
      Choisir le bon dénominateur
      Joindre coût et télémétrie
    KPIs ingénierie
      Calculer waste et tags conformes
      Mesurer le coût par réussite
    Shift left
      Estimer avant de construire
      Afficher le diff en PR
    Prévision
      Combiner rolling, trend et drivers
      Intégrer expirations et lancements
      Calculer la Forecast Accuracy
    Budgets et dashboards
      Alerter sur le prévu
      Garder une marge de délai
      Donner un dashboard actionnable
    Décider
      Prendre le moins cher sous SLA
      Séparer run rate et avoidance
```

**À ne pas oublier**
- Unit economics sur **`EffectiveCost` amorti**, pas `BilledCost` ; diviser par les runs **réussis**, pas lancés.
- Forecast accuracy et variance budget : diviser par la **référence** (prévision, budget), **jamais par le réel** ; négatif = réel au-dessus.
- **20 / 15 / 12 %** = variance budget max Crawl / Walk / Run (Budgeting) ; la page Forecasting **ne fixe aucun pourcentage**.
- Driver-based (volume × coût unitaire) apparaît en **Run**, combiné à rolling et trend ; historique seul = Crawl.
- Budget Azure : données à **8–24 h**, évaluation **24 h**, **5** notifications max ; seuil réel à 100 % = alerte **après** le dépassement.
- Une estimation Infracost **n'est pas une prévision** : elle ignore l'usage réel et les remises négociées.
- Avoidance sans **baseline documentée avant l'action** = Crawl ; ne jamais l'additionner au run rate reduction.

**Phrase-clé** : « Total monte, unitaire baisse = on gagne »

→ [Topic complet](topics/04-valeur-prevision.md)

---

<a id="topic-05"></a>
## 05 · Automatisation et gouvernance (FinOps as code)

> **Le principe** : coder les règles FinOps pour que le coût soit contrôlé avant d'être engagé, et que ce qui passe quand même soit détecté et corrigé automatiquement.

```mermaid
mindmap
  root((FinOps as code))
    Quoi automatiser et maturité
      Trier réversible, fréquent, petit
      Garder l'achat d'engagement humain
      Situer script, nuit, pipeline, direct
    Policy as code
      Ordonner les effets Azure Policy
      Exiger un tag par SCP
    Guardrail ou gate
      Choisir glissière ou péage
      Tracer les exceptions
    CI CD
      Régler warn, fail ou gate
      Garder la politique runtime
    Remédiation
      Choisir événementiel ou planifié
      Dry-run, notifier, attendre, agir
      Brancher une action au budget
    Outillage et mesure
      Distinguer OpenCost, Custodian, Infracost
      Calculer FPR et ROI
```

**À ne pas oublier**
- **Achat d'engagement** jamais automatisé sans validation : irréversible, humain dans la boucle.
- AWS **tag policies ignorent le non-tagué** : pour exiger un tag, **SCP** (ou required tag keys en IaC, provider **≥ 6.22.0**).
- `modify` passe **avant** `deny` ; `modify` ne corrige l'existant **qu'avec une tâche de remédiation** ; `deny` ne corrige rien.
- Nouvelle règle : **audit / warn d'abord** ; bloquer dès le premier jour = risque de **Service Impact**.
- Un budget **notifie seulement** : l'arrêt passe par action group (Azure), Budgets actions (AWS) ou Pub/Sub (GCP).
- GCP : **une seule contrainte** par org policy ; AWS Config `required-tags` : **6 tags** max.
- Compute policies Databricks contournées par **unrestricted cluster creation** ; la CI/CD ne couvre que ce qui **passe par la CI**.

**Phrase-clé** : « Réversible, fréquent, petit = auto ; irréversible, rare, gros = humain »

→ [Topic complet](topics/05-automatisation-gouvernance.md)

---

<a id="topic-06"></a>
## 06 · FinOps appliqué à Azure et Databricks

> **Le principe** : Databricks classic a deux factures, DBU et VM Azure : mesurer tout, optimiser l'usage, engager la base stable, et répondre à l'examen en concepts neutres.

```mermaid
mindmap
  root((Azure et Databricks))
    Cost Management et carbone
      Exporter en FOCUS au bon scope
      Distinguer tag inheritance et modify
      Lire le carbone le 19
    Engagements Azure
      Appliquer reservation avant savings plan
      Réserver le DBCU aux DBU
    Gouvernance
      Borner l'auto-termination par policy
      Taguer le serverless par usage policy
    Tables système et outils
      Sommer usage_quantity, jamais compter
      Relier DBU et VM par tags
    Modèle de coût et leviers
      Comparer Photon au coût par run
      Passer les jobs en job compute
      Garder le driver on-demand
    Transposer au FCE
      Traduire produit en concept neutre
      Dire BilledCost et EffectiveCost
```

**À ne pas oublier**
- Classic = **deux factures**, DBU **+** VM Azure ; `system.billing.usage` au prix catalogue **n'est pas le coût complet**.
- Job planifié sur all-purpose : plus cher (**0,55 vs 0,30** DBCU par DBU) **et** `job_id` NULL, donc non attribuable.
- **SUM, jamais COUNT** : les retractions sont négatives ; lignes `ORIGINAL` disponibles en **~12 h**.
- Export FOCUS **impossible au scope management group** et en pay-as-you-go ; alertes d'anomalie Azure au **scope subscription** uniquement.
- DBCU **non remboursable, non échangeable**, sans effet VM ; reservation achetée après le **01/02/2027** : plus d'échange si le service a un savings plan.
- Aucun budget Azure ni budget Databricks « All » n'arrête le compute ; **seul le budget Unity Gateway bloque**.
- Spot sur le **driver** = job perdu à la première éviction ; Advisor ignore les reservations : un resize peut **augmenter** le coût.

**Phrase-clé** : « Le taxi : compteur Databricks, voiture Azure »

→ [Topic complet](topics/06-azure-databricks-finops.md)

---
