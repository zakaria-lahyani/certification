# To-do — AZ-305 (2 août → 8 oct. 2027)

> 10 semaines, avec août allégé (~3 h/sem.) pour absorber les congés. Ici, on apprend surtout à **choisir**.
> Chaque [fiche topic](README.md#fiches-par-topic) se travaille dans cet ordre : **Ce qu'il faut maîtriser (tableaux de décision) → Exercice d'architecture → Questions d'entraînement → Auto-test**.
> L'[examen blanc](examen-blanc.md) (50 Q, 2 études de cas) est gardé **intact** pour le lun. 4 oct. : ne pas le lire avant.

## S1 — 2 → 8 août (allégé) : diagnostic
- [ ] **Réserver l'examen le 8 oct.** ; vérifier que l'**AZ-104 est active** → [checklist](checklist-examen.md)
- [ ] **Practice assessment Microsoft à froid** (nouveau, sur AI Skills Navigator : aka.ms/AZ305-PA) → [suivi.md](suivi.md)
- [ ] Diagnostic complémentaire : les **Questions d'entraînement** des 5 fiches, sans rien lire (60 Q) → score par fiche dans [suivi.md](suivi.md)
- [ ] Lire la vue d'ensemble du Well-Architected Framework (5 piliers)

## S2 — 9 → 15 août (allégé) : identité ([fiche 01](topics/01-identite-gouvernance-monitoring.md), partie 1)
- [ ] Lire : PHS / PTA / AD FS, Connect Sync vs Cloud Sync, B2B vs External ID, accès conditionnel, managed identities, workload identity federation
- [ ] Lire : application proxy, Private Access, Entra Domain Services
- [ ] Recopier de mémoire le tableau « mot-clé → réponse » de la fiche 01

## S3 — 16 → 22 août (allégé) : gouvernance et monitoring ([fiche 01](topics/01-identite-gouvernance-monitoring.md), partie 2)
- [ ] Lire : PIM, access reviews, entitlement management, licences ; Key Vault (tiers, purge protection) ; landing zones, Policy, deployment stacks
- [ ] Lire : destinations des logs, plans de table Analytics / Basic / Auxiliary, topologie des workspaces
- [ ] Exercice d'architecture « Litware Pharma » (45–60 min) puis comparer avec la solution

## S4 — 23 → 29 août (allégé) : consolidation du domaine 1
- [ ] Questions d'entraînement + auto-test de la fiche 01
- [ ] Azure Architecture Center : relire les arbres de décision compute, stockage de données et load balancing (survol, ils servent pour la suite)

## S5 — 30 août → 5 sept. : données relationnelles ([fiche 02](topics/02-stockage-donnees.md), partie 1)
- [ ] Lire : SQL DB vs MI vs VM, DTU vs vCore, GP / BC / Hyperscale, serverless, elastic pools, TDE / Always Encrypted / masquage / RLS / Ledger
- [ ] Optionnel : SQL Database serverless + failover group dans un abonnement de lab (puis supprimer)

## S6 — 6 → 12 sept. : non relationnel et analytique ([fiche 02](topics/02-stockage-donnees.md), partie 2)
- [ ] Lire : Cosmos DB (API, 5 niveaux de cohérence, capacité), Blob / ADLS / Files / NetApp, immuabilité, ADF vs Fabric vs Synapse vs Databricks vs Stream Analytics vs ADX (ton terrain : vise 100 %)
- [ ] Exercice d'architecture « Northwind Outfitters » + questions d'entraînement + auto-test de la fiche 02

## S7 — 13 → 19 sept. : continuité d'activité ([fiche 03](topics/03-continuite.md))
- [ ] Lire : tableau maître RPO/RTO, Backup vs ASR vs failover groups vs geo-replication, stratégies DR, redondance du stockage, Cosmos multi-région
- [ ] Refaire les 3 calculs de SLA composite sans regarder les solutions
- [ ] Exercice d'architecture « Fabrikam Freight » + questions d'entraînement + auto-test de la fiche 03

## S8 — 20 → 26 sept. : compute et architecture applicative ([fiche 04](topics/04-infra-compute-applicatif.md))
- [ ] Lire : arbre de décision compute, AKS vs Container Apps vs ACI, plans Functions, Logic Apps, Service Bus vs Storage Queue vs Event Grid vs Event Hubs, APIM, Managed Redis, App Configuration, deployment stacks
- [ ] Exercice d'architecture « Northwind Logistics » + questions d'entraînement + auto-test de la fiche 04
- [ ] Ven. 24 (J-14) : relire le guide d'étude : les compétences ont-elles changé ?

## S9 — 27 sept. → 3 oct. : migration et réseau ([fiche 05](topics/05-infra-migration-reseau.md))
- [ ] Lire : CAF et stratégies de migration, Azure Catalyst (ex-Migrate), DMS / MI link, Data Box et calcul du temps de transfert, VPN vs ExpressRoute vs Virtual WAN, Firewall, DDoS, LB vs App Gateway vs Front Door vs Traffic Manager
- [ ] Exercice d'architecture « Northwind Freight » + questions d'entraînement + auto-test de la fiche 05
- [ ] **Examens blancs externes** (MeasureUp, avec études de cas) → [suivi.md](suivi.md)

## S10 — 4 → 8 oct. : examen blanc et finition
- [ ] **Lun. 4 : [examen blanc](examen-blanc.md)** en conditions réelles (50 Q, 100 min, sans revenir sur les séries oui/non et les études de cas). Visé : ≥ 80 %
- [ ] Mar. 5 : relire les explications de toutes les questions ratées ou hésitantes ; practice assessment final (≥ 85 % visé)
- [ ] **Mer. 6 : J-2** : [fiche de synthèse](fiche-synthese.md) + fiche d'erreurs + [glossaire](glossaire.md). Aucun nouveau sujet
- [ ] Jeu. 7 : repos, relecture de la section 1 de la fiche de synthèse (« la contrainte décide »)
- [ ] **Ven. 8 : examen** → [checklist-examen.md](checklist-examen.md)
