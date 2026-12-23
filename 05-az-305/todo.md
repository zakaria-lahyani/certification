# To-do — AZ-305 (16 août → 15 oct. 2027)

> 9 semaines, ~61 h au [calendrier](../calendrier.md) : fin août allégée (~3 h/sem., S1 et S2, vacances), puis ~7 h/sem. (1 h en semaine + un bloc de 3 h le week-end). Ici, on apprend surtout à **choisir**.
> Ce que tu sais déjà : l'**administration Azure** (AZ-104, avril : RBAC, Policy, réseau, stockage, sauvegarde ; relis seulement ta fiche d'erreurs AZ-104) et **Databricks sur Azure** (DE Pro en juillet, DP-750 le 13 août). Le volet analytique de la fiche 02 est ton terrain.
> Chaque [fiche topic](README.md#fiches-par-topic) se travaille dans cet ordre : **Le principe et son arbre de décision → Ce qu'il faut maîtriser (tableaux de décision) → Exercice d'architecture → Questions d'entraînement → Auto-test**.
> Ensuite, les **fiches détaillées** du topic (sous-dossier du même nom) et leurs **questions flash** : commencer par « L'essentiel en 5 lignes », sauter les sections « (approfondissement) ».
> **Répétition espacée** : chaque série de questions flash se refait à **J+1, J+3 et J+7** (à J+3 et J+7, seulement les questions ratées ou hésitantes) ; les reprises sont planifiées ci-dessous, à cocher au fil de la semaine.
> L'[examen blanc](examen-blanc.md) (54 Q, 2 études de cas) est gardé **intact** pour le lun. 11 oct. : ne pas le lire avant.

## S1 — 16 → 22 août (allégé) : diagnostic
- [ ] **Réserver l'examen le 15 oct.** ; vérifier que l'**AZ-104 est active** → [checklist](checklist-examen.md)
- [ ] **Practice assessment Microsoft à froid** (nouveau, sur AI Skills Navigator : aka.ms/AZ305-PA) → [suivi.md](suivi.md)
- [ ] Diagnostic complémentaire : les **Questions d'entraînement** des 5 fiches, sans rien lire (60 Q) → score par fiche dans [suivi.md](suivi.md)
- [ ] Lire la vue d'ensemble du Well-Architected Framework (5 piliers)

## S2 — 23 → 29 août (allégé) : identité ([fiche 01](topics/01-identite-gouvernance-monitoring.md), partie 1)
- [ ] Lire : PHS / PTA / AD FS, Connect Sync vs Cloud Sync, B2B vs External ID, accès conditionnel, managed identities, workload identity federation
- [ ] Lire : application proxy, Private Access, Entra Domain Services
- [ ] Recopier de mémoire le tableau « mot-clé → réponse » de la fiche 01
- [ ] Fiches détaillées + questions flash : [authentification](topics/01-identite-gouvernance-monitoring/03-authentification.md), [identités](topics/01-identite-gouvernance-monitoring/04-identites.md), [autorisation](topics/01-identite-gouvernance-monitoring/05-autorisation.md)
- [ ] Répétition : questions flash de la semaine à J+1 et J+3

## S3 — 30 août → 5 sept. : gouvernance, monitoring et consolidation du domaine 1 ([fiche 01](topics/01-identite-gouvernance-monitoring.md), partie 2)
- [ ] Lire : PIM, access reviews, entitlement management, licences ; Key Vault (tiers, purge protection) ; landing zones, Policy, deployment stacks
- [ ] Lire : destinations des logs, plans de table Analytics / Basic / Auxiliary, topologie des workspaces
- [ ] Exercice d'architecture « Litware Pharma » (45–60 min) puis comparer avec la solution
- [ ] Questions d'entraînement + auto-test de la fiche 01
- [ ] Fiches détaillées + questions flash : [logs](topics/01-identite-gouvernance-monitoring/01-logs.md), [monitoring](topics/01-identite-gouvernance-monitoring/02-monitoring.md), [secrets](topics/01-identite-gouvernance-monitoring/06-secrets.md), [gouvernance](topics/01-identite-gouvernance-monitoring/07-gouvernance.md)
- [ ] Répétition : questions flash de S2 à J+7 ; celles de la semaine à J+1 et J+3
- [ ] Azure Architecture Center : relire les arbres de décision compute, stockage de données et load balancing (survol, ils servent pour la suite)

## S4 — 6 → 12 sept. : données relationnelles ([fiche 02](topics/02-stockage-donnees.md), partie 1)
- [ ] Lire : SQL DB vs MI vs VM, DTU vs vCore, GP / BC / Hyperscale, serverless, elastic pools, TDE / Always Encrypted / masquage / RLS / Ledger
- [ ] Optionnel : SQL Database serverless + failover group dans un abonnement de lab (puis supprimer)
- [ ] Fiches détaillées + questions flash : [relationnel](topics/02-stockage-donnees/01-relationnel.md), [tiers SQL](topics/02-stockage-donnees/02-tiers-sql.md), [protection SQL](topics/02-stockage-donnees/03-protection-sql.md)
- [ ] Répétition : questions flash de S3 à J+7 (ratées seulement) ; celles de la semaine à J+1 et J+3

## S5 — 13 → 19 sept. : non relationnel et analytique ([fiche 02](topics/02-stockage-donnees.md), partie 2)
- [ ] Lire : Cosmos DB (API, 5 niveaux de cohérence, capacité), Blob / ADLS / Files / NetApp, immuabilité, ADF vs Fabric vs Synapse vs Databricks vs Stream Analytics vs ADX (ton terrain, frais de DE Pro et DP-750 : vise 100 %)
- [ ] Exercice d'architecture « Northwind Outfitters » + questions d'entraînement + auto-test de la fiche 02
- [ ] Fiches détaillées + questions flash : [Cosmos DB](topics/02-stockage-donnees/04-cosmos-db.md), [non structuré](topics/02-stockage-donnees/05-non-structure.md), [protection des blobs](topics/02-stockage-donnees/06-protection-blobs.md), [redondance](topics/02-stockage-donnees/07-redondance.md), [intégration et analyse](topics/02-stockage-donnees/08-integration-analyse.md)
- [ ] Répétition : questions flash de S4 à J+7 ; celles de la semaine à J+1 et J+3

## S6 — 20 → 26 sept. : continuité d'activité ([fiche 03](topics/03-continuite.md))
- [ ] Lire : tableau maître RPO/RTO, Backup vs ASR vs failover groups vs geo-replication, stratégies DR, redondance du stockage, Cosmos multi-région
- [ ] Refaire les 3 calculs de SLA composite sans regarder les solutions
- [ ] Exercice d'architecture « Fabrikam Freight » + questions d'entraînement + auto-test de la fiche 03
- [ ] Fiches détaillées + questions flash : [objectifs](topics/03-continuite/01-objectifs.md), [Site Recovery](topics/03-continuite/02-site-recovery.md), [Azure Backup](topics/03-continuite/03-azure-backup.md), [bases de données](topics/03-continuite/04-bases-de-donnees.md), [non structuré](topics/03-continuite/05-non-structure.md), [HA](topics/03-continuite/06-ha.md)
- [ ] Répétition : questions flash de S5 à J+7 ; celles de la semaine à J+1 et J+3

## S7 — 27 sept. → 3 oct. : compute et architecture applicative ([fiche 04](topics/04-infra-compute-applicatif.md))
- [ ] Lire : arbre de décision compute, AKS vs Container Apps vs ACI, plans Functions, Logic Apps, Service Bus vs Storage Queue vs Event Grid vs Event Hubs, APIM, Managed Redis, App Configuration, deployment stacks
- [ ] Exercice d'architecture « Northwind Logistics » + questions d'entraînement + auto-test de la fiche 04
- [ ] Fiches détaillées + questions flash : [compute](topics/04-infra-compute-applicatif/01-compute.md), [VM](topics/04-infra-compute-applicatif/02-vm.md), [serverless](topics/04-infra-compute-applicatif/03-serverless.md), [Batch](topics/04-infra-compute-applicatif/04-batch.md), [messagerie](topics/04-infra-compute-applicatif/05-messagerie.md), [API et cache](topics/04-infra-compute-applicatif/06-api-cache.md), [configuration](topics/04-infra-compute-applicatif/07-configuration.md), [déploiement](topics/04-infra-compute-applicatif/08-deploiement.md)
- [ ] Répétition : questions flash de S6 à J+7 ; celles de la semaine à J+1 et J+3
- [ ] Ven. 1er oct. (J-14) : relire le guide d'étude : les compétences ont-elles changé ?

## S8 — 4 → 10 oct. : migration et réseau ([fiche 05](topics/05-infra-migration-reseau.md))
- [ ] Lire : CAF et stratégies de migration, Azure Catalyst (ex-Migrate), DMS / MI link, Data Box et calcul du temps de transfert, VPN vs ExpressRoute vs Virtual WAN, Firewall, DDoS, LB vs App Gateway vs Front Door vs Traffic Manager
- [ ] Exercice d'architecture « Northwind Freight » + questions d'entraînement + auto-test de la fiche 05
- [ ] Fiches détaillées + questions flash : [CAF](topics/05-infra-migration-reseau/01-caf.md), [Azure Catalyst / Migrate](topics/05-infra-migration-reseau/02-azure-migrate.md), [bases](topics/05-infra-migration-reseau/03-bases.md), [fichiers](topics/05-infra-migration-reseau/04-fichiers.md), [connectivité](topics/05-infra-migration-reseau/05-connectivite.md), [sécurité réseau](topics/05-infra-migration-reseau/06-securite.md), [load balancing](topics/05-infra-migration-reseau/07-load-balancing.md)
- [ ] Répétition : questions flash de S7 à J+7 ; celles de la semaine à J+1 et J+3
- [ ] **Examens blancs externes** (MeasureUp, avec études de cas) → [suivi.md](suivi.md)

## S9 — 11 → 15 oct. : examen blanc et finition
- [ ] **Lun. 11 : [examen blanc](examen-blanc.md)** en conditions réelles (54 Q, 100 min, sans revenir sur les séries oui/non et les études de cas). Visé : ≥ 80 %
- [ ] Mar. 12 : relire les explications de toutes les questions ratées ou hésitantes ; practice assessment final (≥ 85 % visé)
- [ ] Répétition : questions flash de S8 à J+7 (ratées seulement), puis la fiche détaillée de chaque sujet raté à l'examen blanc
- [ ] **Mer. 13 : J-2** : [fiche de synthèse](fiche-synthese.md) + fiche d'erreurs + [glossaire](glossaire.md). Aucun nouveau sujet
- [ ] Jeu. 14 : repos, relecture de la section 1 de la fiche de synthèse (« la contrainte décide »)
- [ ] **Ven. 15 : examen** → [checklist-examen.md](checklist-examen.md)
