# IA et GenAI — FinOps Certified Engineer
> Fiche détaillée du sujet « IA et GenAI » de la mind map de [02 — Optimiser l'usage](../02-optimisation-usage.md). Domaine officiel : **Optimizations** (thème du cours FCE), avec des KPIs de **Data-Driven Decision Making** ; Framework : catégorie technologique **AI**, capabilities **Usage Optimization** et **Rate Optimization** (domaine *Optimize Usage & Cost*). Le contenu exact du cours FCE sur l'IA n'a pas pu être consulté (à vérifier) : la source principale est le paper *AI FinOps Overview* de la FinOps Foundation.

## L'essentiel en 5 lignes
- **Tokens** : facturés en **entrée** et en **sortie** (sortie plus chère en général) ; *« The tokens a user types are not always the tokens billed »* : system prompt, historique et contenu récupéré (RAG) sont facturés à chaque appel.
- **Choix du modèle** : définir le niveau de qualité, puis *« choose the least expensive one that meets them »* ; **router** les requêtes simples vers des petits modèles ; distillation, quantization, pruning.
- **Provisioned capacity** = *« Fixed block of throughput, billed whether used or not »* : modéliser l'**utilisation de bascule** avant d'acheter ; on provisionne le **plancher stable**, le reste en pay-as-you-go (spillover).
- **KPIs** (paper) : cost per inference, cost per million tokens, **cost per successful outcome** = coût de **tous** les runs ÷ runs au niveau de qualité, **cache hit rate** = lectures cache ÷ (lectures + écritures cache + entrées non cachées), **model fit** = requêtes sur modèles surqualifiés ÷ total ; reporter en **distributions**.
- **Allocation** : *« map each API key to one team, application, and cost center »*, proxy / gateway quand les tags manquent ; **TCA** (*Total Cost of AI*) : un taux « fully loaded » par chemin de livraison incluant travail plateforme et **gaspillage idle et engagé** ; *« Labor is the largest and least visible part of TCA »*.

## Les drivers de coût de l'IA
| Canal | Unité de facturation | Exemples |
|---|---|---|
| **API de modèles** (on-demand) | Tokens d'entrée / de sortie, appels, parfois images ou secondes d'audio | Azure OpenAI dans Foundry, Amazon Bedrock, Vertex AI, API directes des éditeurs |
| **Capacité provisionnée** | Unité de débit à l'heure (PTU, model unit) | Provisioned throughput Foundry, Bedrock Provisioned Throughput |
| **Auto-hébergé / entraînement** | **Heures GPU**, plus stockage et réseau | VMs GPU, Kubernetes GPU, clusters d'entraînement |
| **Infrastructure possédée** | Capital, énergie, exploitation | Data center, GPU achetés |
| **Sièges** | Utilisateur / mois | Assistants de code, copilotes |

- **Training vs inference** : l'entraînement et le fine-tuning consomment surtout des **heures GPU** (ponctuel, planifiable) ; l'inférence est **récurrente** et suit le trafic. Le paper propose des valeurs de tag de workload : `Model_Training`, `Model_Inference`, `Batch_Inference`.
- Séparer aussi **production** et **expérimentation** : l'expérimental doit avoir un budget, un propriétaire et une fin de vie.

## Tokens entrée et sortie
### Anatomie d'un appel facturé
Assistant de support, modèle « L » (grand) : **3 $ par million de tokens d'entrée, 15 $ par million de sortie** (prix fictifs, ratio sortie/entrée de 5 courant mais variable).

| Partie de la requête | Tokens |
|---|---|
| System prompt (instructions, règles, exemples) | 2 000 |
| Historique de conversation renvoyé | 3 000 |
| Contexte RAG (documents récupérés) | 2 500 |
| Question de l'utilisateur | 500 |
| **Total entrée** | **8 000** |
| **Sortie** (réponse) | **500** |

1. Entrée : 8 000 × 3 ÷ 1 000 000 = **0,024 $**.
2. Sortie : 500 × 15 ÷ 1 000 000 = **0,0075 $**.
3. Coût par requête : **0,0315 $** ; pour 1 million de requêtes / mois : **31 500 $**.
4. L'utilisateur a tapé 500 tokens ; on en facture **8 000** en entrée, soit 16 fois plus.

### Réduire les tokens sans dégrader la qualité
| Levier | Action | Exemple |
|---|---|---|
| **System prompt** | Le raccourcir, retirer les exemples inutiles, le rendre **stable** pour le cache | 2 000 → stable, mis en cache |
| **Historique** | Résumer les anciens tours, fenêtre glissante | 3 000 → 1 000 |
| **RAG** | Récupérer **seulement le contenu pertinent** (moins de passages, meilleur classement) | 2 500 → 1 000 |
| **Sortie** | Limiter la longueur (paramètre de tokens max, consigne de concision, format structuré) | 500 → 350 en moyenne |
| **Agents** | Plafonner le nombre d'étapes et d'appels d'outils par tâche : chaque étape renvoie tout le contexte | Budget de tokens par requête |

Après réduction : entrée 2 000 + 1 000 + 1 000 + 500 = 4 500 tokens → 0,0135 $ ; sortie 350 → 0,00525 $ ; total **0,01875 $** par requête, soit **−40,5 %**.

### Prompt caching
- Le fournisseur réutilise le calcul d'un **préfixe identique** de prompt ; les tokens lus depuis le cache sont facturés bien moins cher que l'entrée normale (ex. sur la page Bedrock : 3,00 $ l'entrée et 0,30 $ la lecture de cache pour un modèle, soit −90 %) ; l'**écriture** en cache peut coûter plus que l'entrée normale selon le fournisseur (à vérifier par modèle).
- La **structure du prompt** décide : contenu stable (instructions, outils, documents de référence) **au début**, contenu variable (question, horodatage) **à la fin**. Un horodatage en tête de prompt casse le cache.

Calcul (prix fictifs : lecture cache 0,30 $/M, écriture 3,75 $/M, préfixe de 2 000 tokens lu depuis le cache dans 90 % des requêtes, écrit dans 10 %) :
1. Coût moyen du préfixe : 0,9 × 2 000 × 0,30 ÷ 10⁶ + 0,1 × 2 000 × 3,75 ÷ 10⁶ = 0,00054 + 0,00075 = **0,00129 $** (contre 0,006 $ sans cache).
2. Nouveau coût par requête : 0,01875 − 0,006 + 0,00129 = **0,01404 $**.
3. **Cache hit rate** (formule du paper) : lectures cache ÷ (lectures + écritures + entrées non cachées) = 1 800 ÷ (1 800 + 200 + 2 500) = **40 %**. Le préfixe est servi par le cache 9 fois sur 10, mais seulement 40 % des tokens d'entrée : la partie variable reste le gros du volume.

### Batch
- Pour le travail **non sensible au délai** (résumés de documents, classification de masse, évaluations) : *batch* asynchrone. Bedrock : *« at a 50% lower price compared to on-demand inference pricing »* pour les modèles éligibles ; Foundry : *« discounted batch rate »*.
- Calcul : 200 000 documents/mois, 20 000 tokens en entrée et 1 000 en sortie sur le modèle L → 0,06 + 0,015 = 0,075 $ par document = **15 000 $/mois** ; en batch à −50 % : **7 500 $/mois**.
- Autres niveaux de service Bedrock : **Flex** à −50 % du Standard, **Priority** à +75 % (latence) ; Foundry : *priority processing* au tarif priorité.

## Plus petit modèle suffisant
### La règle
Définir les critères de qualité (jeu d'évaluation, taux de réussite attendu), puis choisir **le modèle le moins cher qui les atteint**. Le modèle le plus puissant partout est la mauvaise réponse d'examen.

| Levier | Principe |
|---|---|
| **Model routing** | Un routeur (règles ou petit classifieur) envoie les requêtes simples vers un petit modèle, les complexes vers le grand |
| **Cascade** | Essayer le petit modèle, escalader vers le grand si le résultat échoue au contrôle qualité |
| **Distillation, quantization, pruning** | Modèles plus petits ou plus légers (auto-hébergé), qualité à valider |
| **Fine-tuning d'un petit modèle** | Spécialiser un petit modèle sur une tâche étroite (coût d'entraînement à amortir) |

### Calcul pas à pas : routage
Hypothèses : 70 % de requêtes simples (FAQ). Modèle « S » : 0,25 $/M en entrée, 1,25 $/M en sortie (fictifs). Requêtes après réduction de tokens (4 500 en entrée, 350 en sortie).
1. Coût sur S : 4 500 × 0,25 ÷ 10⁶ + 350 × 1,25 ÷ 10⁶ = 0,001125 + 0,0004375 ≈ **0,00156 $**.
2. Coût sur L avec cache : **0,01404 $**.
3. Mélange : 0,7 × 0,00156 + 0,3 × 0,01404 ≈ 0,00109 + 0,00421 = **0,00530 $**.
4. Routeur : + 0,0002 $ par requête → 0,00550 $.
5. Escalade : 5 % des requêtes routées vers S échouent au contrôle et repartent sur L : 0,7 × 0,05 × 0,01404 ≈ + 0,00049 $ → **≈ 0,0060 $** par requête.
6. Pour 1 M de requêtes : **≈ 6 000 $/mois** au lieu de 31 500 $ au départ (−81 %), qualité contrôlée.
7. **Model fit** = requêtes sur modèles surqualifiés ÷ total : **70 %** avant routage, proche de 0 après.

### Coût par résultat réussi : le vrai juge
**Cost per successful outcome = coût total de tous les runs ÷ runs qui atteignent le niveau de qualité.**
- Exemple de la fiche parente : 10 000 jobs, 4 000 $, 8 000 réussis → 4 000 ÷ 8 000 = **0,50 $** (et non 0,40 $ par job lancé).
- Comparaison de modèles avec revue humaine des échecs (0,20 $ par échec, fictif), pour 100 runs :

| Modèle | Coût des runs | Taux de réussite | Revue des échecs | Coût complet ÷ réussites |
|---|---|---|---|---|
| S | 100 × 0,01 = 1 $ | 60 % | 40 × 0,20 = 8 $ | 9 ÷ 60 = **0,15 $** |
| L | 100 × 0,04 = 4 $ | 95 % | 5 × 0,20 = 1 $ | 5 ÷ 95 ≈ **0,053 $** |

Au seul coût des runs, S coûte 4 fois moins par run et 2,5 fois moins par réussite (0,0167 $ contre 0,042 $) ; avec le coût des échecs, L gagne. Le KPI du paper ne compte que les runs ; la **TCA** ajoute le travail humain.

- Les coûts IA varient d'un run à l'autre : *« report them as distributions »* (médiane, p95) et le coût par résultat réussi **en fourchette**, pas une moyenne seule.

## Débit provisionné si stable
### Les modèles de tarification
| Modèle | Principe | Risque |
|---|---|---|
| **On-demand / pay-as-you-go** | Au token, à l'appel ou à l'heure | Usage qui s'emballe sans limites ni monitoring |
| **Provisioned throughput** | *« Fixed block of throughput, billed whether used or not »* | Plus cher **par token** que l'on-demand si l'utilisation est faible |
| **Engagements / réservations** | Remise contre engagement d'usage ou de dépense ; réservations de capacité GPU | Engagement inutilisé quand les modèles changent |
| **Spot, preemptible, batch** | Remisé, interruptible ou asynchrone | Checkpointing (training), délai (batch) |
| Sièges, paliers, free tier / preview | Par utilisateur, par volume | Sièges inactifs, fin de gratuité |

### Comment fonctionne le provisionné (exemple Microsoft Foundry)
- **PTU** (*provisioned throughput unit*) : capacité de traitement fixe, **indépendante du modèle**, quota par abonnement, région et type de déploiement (Global, Data Zone, Regional).
- Facturé **à l'heure par PTU déployé**, *« regardless of the number of tokens consumed »*, de la création à la suppression du déploiement.
- **Réservations Azure** de 1 mois ou 1 an : remise sur le compteur PTU ; elles ne **garantissent pas la capacité** (créer le déploiement d'abord, puis réserver).
- Dimensionnement : requêtes par minute, tokens d'entrée et de sortie (la sortie consomme plus de capacité), **taux de cache** (pour les modèles antérieurs à GPT-6 Astra, les tokens d'entrée cachés ne consomment pas de PTU).
- **Spillover** : les requêtes refusées (`429`) par un déploiement provisionné saturé peuvent être redirigées vers un déploiement standard.
- Microsoft déconseille de monter et descendre le provisionné à l'heure pour suivre le trafic (capacité pas garantie au retour).
- Bedrock Provisioned Throughput : à l'heure par *model unit*, sans engagement, 1 mois ou 6 mois.

### Calcul pas à pas : bascule et plancher
Prix fictifs : on-demand **8 $ par million** de tokens (mélange entrée/sortie) ; un bloc provisionné à **15 000 $/mois** traite au plus **3 000 M tokens/mois** (5 $/M à 100 % d'utilisation).
1. **Utilisation de bascule** = 15 000 ÷ 8 = 1 875 M tokens → 1 875 ÷ 3 000 = **62,5 %**. En dessous, l'on-demand est moins cher.
2. Coût effectif par million à 30 % d'utilisation : 15 000 ÷ 900 = **16,67 $/M** (2 fois l'on-demand) ; à 93 % : 15 000 ÷ 2 800 ≈ **5,36 $/M**.
3. Trafic réel : **3 500 M tokens/mois**, dont un plancher stable de 2 800 M et des pics.

| Option | Calcul | Coût / mois |
|---|---|---|
| A. Tout on-demand | 3 500 × 8 | **28 000 $** |
| B. 1 bloc pour le plancher + spillover on-demand | 15 000 + 700 × 8 | **20 600 $** (−26 %) |
| C. 2 blocs pour absorber tous les pics | 2 × 15 000 | **30 000 $** (utilisation 3 500 ÷ 6 000 = 58 %) |

4. **Resource utilization efficiency** = capacité utilisée ÷ provisionnée : B = 2 800 ÷ 3 000 ≈ **93 %**, C = **58 %**. Même logique que « couvrir le plancher » des engagements ([fiche 03](../03-optimisation-tarif/04-portefeuille.md)).
5. Avant d'engager : l'usage doit être **compris et stable**, et le modèle ne doit pas changer dans la durée de l'engagement.

## GPU : entraînement et inférence auto-hébergés
### Mesurer la bonne utilisation (paper FinOps *Optimizing GPU Utilization on AWS*)
| Métrique | Ce qu'elle dit | Piège |
|---|---|---|
| **GPU utilization** | % du temps où au moins un kernel tourne | Peut être élevée avec des SM presque vides |
| **SM activity** | Part des multiprocesseurs actifs ; NVIDIA : *« 0.8 or greater is necessary, but not sufficient »*, sous 0,5 = usage probablement inefficace | — |
| **Memory utilization** | Occupation de la **bande passante** mémoire | Un serveur d'inférence pré-alloue la mémoire : mémoire pleine ≠ GPU occupé |
| **MFU** (*Model FLOPs utilization*) | FLOPs atteints ÷ pic théorique | À 20 % de MFU, un job dure et coûte ≈ 2 fois plus qu'à 40 % |
| **Par GPU** | 1 GPU occupé et 7 inactifs sur une instance de 8 = 12,5 % en moyenne | La moyenne cache les GPU inactifs |

### Calcul : coût par million de tokens d'un endpoint auto-hébergé
**Coût par 1 M tokens = coût GPU effectif par heure ÷ (tokens par seconde × 3 600) × 1 000 000.**
1. Endpoint à **10 $/h** qui produit **648 000 tokens de sortie par heure** (180 tokens/s) : 10 ÷ 648 000 × 10⁶ = **15,43 $/M**.
2. Si seuls 518 400 tokens respectent le SLO (TTFT, latence inter-tokens), le *goodput* coûte 10 ÷ 518 400 × 10⁶ = **19,29 $/M**.
3. Face à une API à 20 $/M (fictif) : 7 300 $/mois fixes (730 h) ÷ 20 = 365 M tokens/mois pour être rentable, soit 365 ÷ 473 ≈ **77 %** de la capacité (473 M = 648 000 × 730). Ajouter le travail de la plateforme (TCA) avant de conclure.

### Calcul : ratio d'heures GPU productives
**Productive GPU-hour ratio = heures GPU productives ÷ heures GPU provisionnées.**
1. 20 instances de 8 GPU pendant 30 jours : 20 × 8 × 720 = **115 200 heures GPU** ; à 5 $ : **576 000 $**.
2. Heures productives : 69 120 → ratio **60 %** ; coût non productif : 46 080 × 5 = **230 400 $**.
3. Seuls **86 400 $** (inactivité évitable) sont une cible d'optimisation ; le reste est une marge de disponibilité **voulue**.

### Leviers GPU
| Levier | Détail |
|---|---|
| **Arrêt de l'inactif** | Notebooks oubliés, GPU gardés entre deux entraînements ; arrêt auto mesuré sur des **métriques GPU** (une vérification CPU rate l'inactivité GPU) |
| **Rightsizing** | Taille avec moins de vCPU / mémoire hôte si le GPU est occupé et le CPU bas ; autre famille de GPU après benchmark |
| **Partage** | MIG (jusqu'à 7 partitions), time-slicing, endpoints partagés pour les modèles peu sollicités ([07 — Kubernetes](07-kubernetes.md)) |
| **Pool partagé + ordonnanceur** | Slurm, Kueue sur Kubernetes : les équipes soumettent des jobs au lieu de garder des instances (contre la thésaurisation) |
| **Spot + checkpoint** | Pour l'entraînement interruptible ; un checkpoint complet ≈ 12 à 16 octets par paramètre (≈ 1 To pour 70 milliards) |
| **Inférence efficace** | Continuous batching, quantization (qualité à valider), autoscaling sur la concurrence ou la file, scale-to-zero si le cold start tient le SLO |
| **Réservations** | On-Demand Capacity Reservations : facturées au tarif on-demand **utilisées ou non** ; Capacity Blocks for ML : fenêtre future, payées d'avance, **non annulables** ; Savings Plans pour la base stable (pas pour le spot) |
| **Placement** | Données et calcul dans la **même région** |

Calcul entraînement : 4 nœuds × 8 GPU × 100 h = 3 200 heures GPU à 4 $ = **12 800 $** on-demand ; en spot à −60 % avec 15 % de calcul refait : 3 200 × 1,15 × 1,60 = **5 888 $** (−54 %).

## KPIs du paper *AI FinOps Overview*
| KPI | Formule |
|---|---|
| **Cost per inference** | Coût total d'inférence ÷ nombre de requêtes d'inférence |
| **Cost per million tokens** | Coût total des tokens ÷ (tokens utilisés ÷ 1 000 000) |
| **Cost per successful outcome** | Coût total de tous les runs ÷ runs au niveau de qualité |
| **Cost per API call** | Coût total d'API ÷ nombre d'appels |
| **Training cost efficiency** | Coût d'entraînement ÷ métrique de performance |
| **Resource utilization efficiency** | Capacité utilisée ÷ capacité provisionnée |
| **Cache hit rate** | Lectures cache ÷ (lectures cache + écritures cache + entrées non cachées) |
| **Anomaly cost percentage** | Coût des pics anormaux ÷ dépense IA totale |
| **ROI** | (Bénéfices financiers − coûts) ÷ coûts × 100 |
| **Time to benefit** | Date d'atteinte du bénéfice − date de début |
| **Time to first prompt** | Date de déploiement − début du développement |
| **Model fit** | Requêtes sur modèles surqualifiés ÷ total des requêtes |

## Allocation et Total Cost of AI
### Allouer quand il n'y a pas de tags
- Les nouveaux SKU et les factures directes des éditeurs de modèles n'ont souvent **pas de tags** → instrumentation par l'ingénierie.
- **Une clé d'API par équipe, application et centre de coût** ; fonctions d'attribution du fournisseur ou **proxy / passerelle** (*AI gateway*) qui journalise l'appelant et les tokens.
- **Showback avant chargeback** pour les modèles et capacités partagés.
- FOCUS 1.5 (ratifié le 3 décembre 2026) supporte l'*AI Model Billing* : dans `SkuPriceDetails`, propriétés de modèle `ModelDeveloper`, `ModelFamily`, `ModelId` (propre au fournisseur, risqué comme clé de jointure), `ModelVersion`, et de tokens `TokenDirection` (entrée / sortie) et `TokenCacheAction` (lu dans le cache, écrit, non caché) ; colonnes **Principal ID** (`PrincipalId`, utilisateur ou compte de service, stable malgré la rotation des clés : colonne de regroupement) et **Credential ID** (`CredentialId`, ex. clé d'API : colonne d'audit). Détail : [01 — FOCUS](../01-comprendre-couts-allocation/04-focus.md).

### Total Cost of AI (TCA)
Modèle en deux étapes reliées par l'allocation :
1. **Étape 1 : taux « fully loaded » par chemin de livraison** = (consommation directe ou capacité + infrastructure partagée + **travail de la plateforme** + coûts de mise à disposition + **gaspillage idle et engagé**) ÷ unités livrées (millions de tokens, siège actif-mois). *« Idle and committed waste must be visible in the rate »*, mais mesuré **séparément** avant d'y entrer.
2. **Allocation** : chaque produit paie le taux de son chemin × son usage.
3. **Étape 2 : TCA du produit** = consommation IA (runtime, build et maintenance, agents et assistants de l'équipe) + coûts propres au produit (équipe de livraison, logiciels et infrastructure adjacents, tests hors prod, audit, **revue humaine**).

Calcul (chiffres fictifs, la page ne donne pas d'exemple chiffré) : passerelle LLM interne, 5 000 M tokens livrés par mois.
| Pool de coût | $ / mois |
|---|---|
| Consommation directe (tokens) | 40 000 |
| Infrastructure partagée (passerelle, observabilité) | 6 000 |
| Travail plateforme (2 ETP) | 30 000 |
| Coûts de mise à disposition | 4 000 |
| Gaspillage idle et engagé (débit réservé inutilisé) | 5 000 |
| **Total** | **85 000** |

Taux fully loaded = 85 000 ÷ 5 000 = **17 $/M**, contre 8 $/M en ne regardant que les tokens. Un produit qui consomme 1 200 M tokens se voit allouer 1 200 × 17 = **20 400 $**, avant ses coûts propres. Conseil du paper : *« Start with one rate card and one product this quarter »*.

## Tableaux de comparaison / de décision
| Situation | Levier |
|---|---|
| Facture tokens qui triple, requêtes surtout simples | Routage vers un petit modèle + contrôle qualité |
| Long system prompt identique à chaque appel | Prompt caching (préfixe stable en tête) |
| Historique complet renvoyé à chaque tour | Résumé, fenêtre glissante |
| Traitement de masse sans urgence | Batch (−50 % chez Bedrock) |
| Trafic stable et élevé, latence critique | Provisionné sur le plancher + spillover |
| Trafic faible ou très variable | Pay-as-you-go |
| GPU de dev inactifs la nuit | Arrêt auto sur métrique GPU |
| Inférence légère sur GPU dédiés | Partage (MIG, time-slicing) |
| Entraînement long relançable | Spot + checkpoints |
| Coût IA non attribuable | Clé d'API par équipe / appli, passerelle |

## Pièges d'examen
- « Le provisioned throughput est toujours moins cher par token » → faux : payé même vide, plus cher sous l'utilisation de bascule.
- Dimensionner le provisionné sur le **pic** → utilisation basse ; provisionner le **plancher**, déborder en on-demand.
- Estimer le coût à partir de la longueur des questions des utilisateurs : system prompt, historique et RAG sont facturés.
- Le modèle le plus puissant « pour la qualité » partout → mauvaise réponse ; le moins cher qui atteint le niveau, avec routage.
- Coût par run lancé au lieu de **coût par résultat réussi** → flatteur.
- Moyenne seule pour des coûts IA → reporter des **distributions** / fourchettes.
- Croire qu'un cache hit rate de 40 % est mauvais sans regarder la structure : la partie variable du prompt n'est pas cachable.
- Mesurer l'inactivité d'un GPU par le CPU, ou la charge GPU par la mémoire occupée.
- Supprimer les clés d'API par équipe « pour simplifier » → perte de l'allocation.
- Oublier le travail humain et le débit réservé inutilisé dans le coût d'un produit IA (TCA).

## Questions flash
1. Pourquoi les tokens facturés dépassent-ils les tokens tapés par l'utilisateur ?
<details><summary>Réponse</summary>

L'application ajoute **system prompt, historique de conversation et contenu récupéré (RAG)** à chaque appel.
</details>

2. 8 000 tokens d'entrée à 3 $/M et 500 de sortie à 15 $/M : coût de la requête ?
<details><summary>Réponse</summary>

0,024 + 0,0075 = **0,0315 $**.
</details>

3. Formule du cache hit rate du paper ?
<details><summary>Réponse</summary>

Lectures cache ÷ (lectures cache + écritures cache + entrées non cachées).
</details>

4. Bloc provisionné à 15 000 $/mois, on-demand à 8 $/M, capacité 3 000 M : utilisation de bascule ?
<details><summary>Réponse</summary>

15 000 ÷ 8 = 1 875 M → **62,5 %** de la capacité.
</details>

5. 10 000 jobs, 4 000 $, 8 000 au niveau de qualité : coût par résultat réussi ?
<details><summary>Réponse</summary>

4 000 ÷ 8 000 = **0,50 $**.
</details>

6. Que mesure le KPI *model fit* ?
<details><summary>Réponse</summary>

La part des requêtes envoyées à un modèle **plus puissant que nécessaire** (requêtes sur modèles surqualifiés ÷ total).
</details>

7. Endpoint GPU à 10 $/h produisant 648 000 tokens/h : coût par million de tokens ?
<details><summary>Réponse</summary>

10 ÷ 648 000 × 10⁶ ≈ **15,43 $/M**.
</details>

8. Remise batch sur Amazon Bedrock pour les modèles éligibles ?
<details><summary>Réponse</summary>

**50 %** de moins que l'inférence on-demand.
</details>

9. Comment allouer des coûts d'API de modèles sans tags ?
<details><summary>Réponse</summary>

Une **clé d'API par équipe, application et centre de coût**, et un proxy / passerelle qui journalise l'appelant ; showback avant chargeback.
</details>

10. Quelle est, selon le paper TCA, la part la plus grosse et la moins visible du coût de l'IA ?
<details><summary>Réponse</summary>

Le **travail humain** (*labor*) : équipes plateforme et équipes de livraison.
</details>

## Sources
- https://www.finops.org/wg/finops-for-ai-overview/ — drivers, modèles de prix, leviers, KPIs et formules, allocation, distributions
- https://www.finops.org/wg/total-cost-of-ai-tca/ — TCA, pools de coût, taux fully loaded, idle et committed waste, labor
- https://www.finops.org/wg/optimizing-gpu-utilization-aws/ — métriques GPU, coût par million de tokens, productive GPU-hour ratio, MFU, leviers
- https://www.finops.org/topic/finops-for-ai/ — liste des papers FinOps for AI
- https://learn.microsoft.com/en-us/azure/ai-foundry/openai/concepts/provisioned-throughput — PTU, facturation horaire, réservations, spillover, dimensionnement
- https://aws.amazon.com/bedrock/pricing/ — batch −50 %, Flex / Priority, Provisioned Throughput, prix de lecture cache
- https://www.finops.org/insights/introducing-focus-1-5/ — FOCUS 1.5 et coûts IA
- https://docs.cloud.google.com/kubernetes-engine/docs/concepts/timesharing-gpus — partage de GPU
- Fiche parente [02 — Optimiser l'usage](../02-optimisation-usage.md) §14, questions Q13 et Q14
