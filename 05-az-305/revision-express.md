# Révision express J-1 — AZ-305 Designing Microsoft Azure Infrastructure Solutions

> Une page à relire la veille. Le détail est dans la [fiche de synthèse](fiche-synthese.md) et les topics.

## L'examen en 3 lignes
- **Vendredi 15 octobre 2027** · 700 / 1000 pour réussir · 100 min d'examen (120 min de siège) · Microsoft Learn accessible, avec parcimonie.
- Format : QCM, **études de cas longues**, glisser-déposer ; pas de retour après validation dans les études de cas et les séries oui/non.
- Domaines : identité, gouvernance et monitoring **25–30 %** · stockage **20–25 %** · continuité **15–20 %** · infrastructure **30–35 %**.

## Les principes (un par topic)

| Topic | Le principe en une phrase | La question à se poser |
|---|---|---|
| [01 — Identité, gouvernance, monitoring](topics/01-identite-gouvernance-monitoring.md) | Prouver qui se connecte, limiter ce qu'il peut faire, tout tracer, avec le service le plus simple qui respecte la contrainte. | Quel mot (coût minimal, sans secret, juste-à-temps, résidence, effort minimal) élimine les autres réponses, et quelle licence impose-t-il ? |
| [02 — Stockage des données](topics/02-stockage-donnees.md) | Choisir le stockage selon la forme des données et la façon d'y accéder, puis ajouter seulement la protection et la redondance exigées. | Quelle contrainte élimine les autres options ? Une fonction d'instance, « intermittent », « même les admins », « Archive » ou « Kafka » tranche presque toujours. |
| [03 — Continuité d'activité](topics/03-continuite.md) | Choisir la protection d'après la menace (zone, région ou erreur) et d'après la perte et l'arrêt tolérés (RPO, RTO), au moindre coût. | Contre quoi protège-t-on (zone, région, erreur), et combien de minutes de données et d'arrêt l'énoncé accepte-t-il ? |
| [04 — Compute et architecture applicative](topics/04-infra-compute-applicatif.md) | Choisir le service le plus managé qui couvre la contrainte écrite, puis le tier le moins cher qui la satisfait. | Quel mot (VNet, FIFO, API Kubernetes, multi-région, rétention > 7 jours) élimine les options simples ? Sans lui, le plus managé et le moins cher gagne. |
| [05 — Migrations et réseau](topics/05-infra-migration-reseau.md) | Migrer avec le moins de changement qui tient l'échéance, puis choisir le bon chemin réseau : public ou privé, régional ou mondial, HTTP ou non. | Quelle contrainte domine : échéance, code intouchable, arrêt toléré, bande passante, accès privé, portée régionale ou mondiale, protocole ? |

## Les 20 chiffres clés

| Chiffre | Ce que c'est |
|---|---|
| 99,9 / 99,95 / 99,99 % | SLA VM seule Premium / availability set / ≥ 2 VMs sur ≥ 2 zones (« 9-95-99 ») |
| 99,99 / 99,995 / 99,999 % | Cosmos DB : 1 région / + zones / multi-région ; l'écriture n'atteint 99,999 % qu'en multi-region writes |
| 90 jours | Rétention gratuite de l'activity log |
| 2 ans / 12 ans | Log Analytics : rétention interactive maximale / rétention totale d'une table |
| 150 000 | Objets par domaine AD au-delà desquels Cloud Sync ne suffit plus (→ Connect Sync) |
| 7 à 90 j | Soft delete de Key Vault (90 par défaut, fixé à la création) |
| 4 To / 128 To | Taille max SQL Database GP-BC / Hyperscale |
| 16 To / 32 To | Taille max SQL Managed Instance GP-BC / Next-gen GP |
| 2× RU | Lectures Cosmos DB en Strong et Bounded staleness (« ils lisent à deux ») |
| 30 / 90 / 180 j | Durée minimale facturée Cool / Cold / Archive |
| 1–35 j (7 par défaut) / 10 ans | PITR Azure SQL Database / LTR |
| < 30 s, RPO 0 | SQL zone-redundant en panne de zone |
| < 60 s | RTO d'un failover group ou de l'active geo-replication (4 secondaires lisibles au plus) |
| 5 min / 1 h / 15 j | ASR : points crash-consistent / SLA de RTO / rétention max des points (ASR n'est pas une archive) |
| 4 h | RPO minimal d'Azure Backup avec la politique Enhanced (Standard = 1 sauvegarde par jour) |
| 64 Ko / 256 Ko / 100 Mo | Message Storage Queue / Service Bus Standard / Service Bus Premium |
| 40 TU | Plafond Event Hubs Standard ≈ 40 000 événements/s ; au-delà ou rétention > 7 j → Premium ou Dedicated |
| 230 s | Réponse maximale d'une fonction HTTP, tous plans (→ Durable Functions) |
| 1 To ≈ 22 h | Transfert à 100 Mbit/s ; au-delà de 40 To sur lien limité → Data Box (120 ou 525 To) |
| 100 tunnels | Au-delà : Virtual WAN plutôt que VPN Gateway |

## Les 10 pièges majeurs
1. **Piège** : SQL Database pour une appli qui utilise SQL Agent ou des requêtes cross-database → **Réponse** : SQL Managed Instance (VM seulement si accès à l'OS, FILESTREAM, SSRS local).
2. **Piège** : TDE ou Dynamic data masking pour que « même les admins » ne voient pas la colonne → **Réponse** : Always Encrypted ; LIKE → enclaves VBS sur SQL Database (pas sur MI).
3. **Piège** : Cosmos DB Strong avec multi-region writes → **Réponse** : incompatible ; actif-actif → Session (défaut) ; 99,999 % en écriture exige les multi-region writes.
4. **Piège** : GRS ou géo-redondance contre une suppression accidentelle → **Réponse** : la suppression est répliquée ; soft delete, versioning ou Azure Backup.
5. **Piège** : active geo-replication pour une Managed Instance, ou avec « chaîne de connexion inchangée » → **Réponse** : failover group (listeners stables, MI comprise).
6. **Piège** : Azure Backup pour un RTO de quelques minutes, ou ASR pour garder 7 ans → **Réponse** : RTO court → répliquer (ASR, failover group) ; rétention longue → Backup, LTR, vaulted.
7. **Piège** : availability set ou proximity placement group pour survivre à la perte d'un datacenter → **Réponse** : ≥ 2 instances sur ≥ 2 zones ; le PPG rapproche les VMs (latence), dans une seule zone.
8. **Piège** : Traffic Manager pour du WAF, Load Balancer pour router par URL, Front Door pour du TCP/UDP → **Réponse** : WAF global → Front Door ; URL régionale → App Gateway ; TCP/UDP global → Global load balancer.
9. **Piège** : Event Grid pour de la télémétrie à haut débit, Event Hubs pour réagir à « un blob a été créé » → **Réponse** : flux massif, Kafka, rejeu → Event Hubs ; événement discret → Event Grid.
10. **Piège** : un service en retrait dans un « nouveau design » (Azure Cache for Redis, Blueprints, B2C, Front Door ou CDN classic, DMS classic) → **Réponse** : toujours faux ; prendre le remplaçant (table ci-dessous).

## Les noms qui ont changé
- **Azure Migrate** → **Azure Catalyst** (novembre 2026 ; l'examen peut encore dire « Azure Migrate »).
- **Cross-region Load Balancer** → **Global load balancer** (Global tier du Load Balancer Standard).
- **Azure AD B2C** (plus vendu depuis le 01/05/2025) → **Entra External ID** (tenant externe).
- **Azure Cache for Redis** → **Azure Managed Redis**.
- **Azure Blueprints** (retiré le 31/01/2027) → **Deployment stacks** + **template specs**.
- **Agent Log Analytics (MMA)** → **Azure Monitor Agent** + DCR.
- **DMS (classic)** et **Azure Data Studio** → **DMS (Azure portal)**, MI link, LRS.
- **Front Door (classic)** et **CDN classic** → **Front Door Standard/Premium**.

## Réflexes du jour J
- Pour chaque question, **nommer la contrainte** (coût, effort, HA, RPO/RTO, conformité) avant de lire les réponses.
- Éliminer d'abord ce qui viole la contrainte, puis prendre la solution **la plus simple** qui la respecte.
- Entre deux réponses valides : **le moins d'effort** ou **le moins de coût**, selon ce que demande la question.
- Études de cas : lire les **exigences** business et techniques, puis les questions ; pas de retour après validation.
- Microsoft Learn seulement pour vérifier un chiffre ou une capacité de tier, pas pour apprendre.
