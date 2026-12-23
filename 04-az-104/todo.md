# To-do — AZ-104 (22 févr. → 23 avr. 2027)

> 9 semaines, ~68 h au [calendrier](../calendrier.md) (le todo seul en compte ~55 : ~7 h en S1 et S6, ~8 h en S7 et S8, ~5 à 6 h ailleurs, ~4 h la semaine de l'examen). Tu as toujours travaillé sur Azure : d'où 9 semaines au lieu de 11. Le diagnostic de la S1 te dit où aller vite. Le réseau et l'identité gardent 2 semaines chacun, car c'est là qu'on perd des points (l'identité partage la S1 avec le diagnostic).
> **Ce que tu sais déjà** : la pratique d'Azure (portail, resource groups, stockage, identités managées) ; FinOps avec FOCP (budgets, allocation par tags, Cost Management) : la fiche [coûts](topics/01-identites-gouvernance/04-couts.md) est une révision ; Databricks avec DE Associate (le RG managé d'Azure Databricks, verrouillé par le service, revient en S2). Ce que l'examen ajoute : les règles exactes (limites, héritage, ce qui se modifie après création) et l'administration hors data (VM, App Service, réseau, sauvegarde).
> Chaque [fiche topic](README.md#fiches-par-topic) se travaille dans cet ordre : **Ce qu'il faut maîtriser → Lab guidé → Questions d'entraînement → Auto-test**.
> Après chaque lab : **supprimer le resource group** (étape « Nettoyage » de la fiche).
> **Fiches détaillées** : chaque semaine, celles du topic en cours (sections « (approfondissement) » facultatives). **Répétition espacée** des questions flash : les refaire à **J+1, J+3 et J+7** après la première lecture, sans regarder la fiche ; chaque raté va dans la fiche d'erreurs de [suivi.md](suivi.md).
> L'[examen blanc](examen-blanc.md) (50 Q) est gardé **intact** pour le lun. 19 avr. : ne pas le lire avant.
> Ensuite : [DE Pro](../02-databricks-de-professional/todo.md), à partir du lun. 26 avr. La sécurité, le réseau et l'identité Azure vus ici y seront acquis.

## S1 — 22 → 28 févr. : diagnostic et identité Entra ([fiche 01](topics/01-identites-gouvernance.md), partie 1) (~7 h)
*Diagnostic en semaine, Entra le week-end. Une fiche à 9/12 ou plus au diagnostic : lecture rapide, mais on garde le lab.*
- [ ] **Réserver l'examen le 23 avr.** (Pearson VUE via Microsoft Learn) → [checklist](checklist-examen.md)
- [ ] Abonnement Azure de lab + **budget avec alerte** (c'est aussi l'étape 6 du lab de la fiche 01)
- [ ] **Practice assessment Microsoft à froid** (le nouveau, sur AI Skills Navigator, lié depuis la page de l'examen ; l'ancien sur Learn n'est plus mis à jour) → [suivi.md](suivi.md)
- [ ] Diagnostic complémentaire : les **Questions d'entraînement** des 5 fiches, sans rien lire (60 Q, ~75 min) → score par fiche dans [suivi.md](suivi.md)
- [ ] Cloner les labs officiels (GitHub *MicrosoftLearning/AZ-104-MicrosoftAzureAdministrator*) : ils complètent les labs des fiches
- [ ] Lire : utilisateurs et groupes, licences, B2B, SSPR, rôles Entra vs rôles Azure
- [ ] Lab fiche 01, étape 1 : utilisateur, groupe (avec le repli managed identity si le tenant ne le permet pas)
- [ ] Lab officiel : utilisateurs, groupes dynamiques, invité B2B
- [ ] Fiche d'erreurs : chaque « rôle Entra ou rôle Azure ? » raté
- [ ] Fiche détaillée [Entra ID](topics/01-identites-gouvernance/01-entra-id.md) + ses questions flash

## S2 — 1er → 7 mars : RBAC, gouvernance et coûts ([fiche 01](topics/01-identites-gouvernance.md), partie 2) (~6 h)
- [ ] Lire : RBAC et héritage, rôles custom, Policy (effets, ordre D-AM-D-A, remediation), locks, déplacements, budgets
- [ ] Lab fiche 01, étapes 2 à 6 : rôle custom + *Check access*, policy Deny puis Modify + remediation, tests des locks (dont `listKeys` sous ReadOnly), budget
- [ ] Questions d'entraînement + auto-test de la fiche 01
- [ ] Fiches détaillées [RBAC](topics/01-identites-gouvernance/02-azure-rbac.md), [gouvernance](topics/01-identites-gouvernance/03-gouvernance.md), [coûts](topics/01-identites-gouvernance/04-couts.md) (révision de FOCP : vise les scopes et les commandes Azure) + leurs questions flash

## S3 — 8 → 14 mars : stockage ([fiche 02](topics/02-stockage.md)) (~5 h)
*Terrain connu d'un data engineer : passe vite sur les bases, insiste sur les pièges (conversions de redondance, SAS, soft delete vs versioning).*
- [ ] Lire : redondance et conversions, niveaux d'accès, SAS (anatomie de l'URL), soft delete vs versioning vs snapshots, object replication, Azure Files avec identité
- [ ] Lab fiche 02 (10 étapes, < 0,10 €) : redondance, versioning et restauration, 3 types de SAS et leur révocation, lifecycle, AzCopy, partage + snapshot, pare-feu, Shared Key désactivé
- [ ] Questions d'entraînement + auto-test de la fiche 02
- [ ] Fiches détaillées [accès](topics/02-stockage/01-acces.md), [compte](topics/02-stockage/02-compte.md), [données](topics/02-stockage/03-donnees.md) + leurs questions flash

## S4 — 15 → 21 mars : ARM, Bicep et VM ([fiche 03](topics/03-compute.md), partie 1) (~6 h)
- [ ] Lire : Bicep et ARM (exercices « quoi modifier »), modes de déploiement, export, VM, disques, encryption at host, availability sets vs zones
- [ ] Lab fiche 03, étapes Bicep et VM : déployer, modifier, exporter, `decompile` ; VM + resize + disque de données
- [ ] Faire les 8 exercices « quoi modifier » en ARM et en Bicep
- [ ] Fiches détaillées [ARM et Bicep](topics/03-compute/01-arm-bicep.md), [VM](topics/03-compute/02-vm.md) + leurs questions flash

## S5 — 22 → 28 mars : VMSS, conteneurs et App Service ([fiche 03](topics/03-compute.md), partie 2) (~6 h)
- [ ] Lire : VMSS Uniform vs Flexible, ACR, ACI, Container Apps, niveaux App Service, slots, domaines et TLS, backup
- [ ] Lab fiche 03, étapes suivantes : ACR build + ACI, Container App avec règle de scale, App Service + slot + swap + setting sticky
- [ ] Questions d'entraînement + auto-test de la fiche 03
- [ ] Fiches détaillées [conteneurs](topics/03-compute/03-conteneurs.md), [App Service](topics/03-compute/04-app-service.md) + leurs questions flash

## S6 — 29 mars → 4 avr. : réseau, partie 1 ([fiche 04](topics/04-reseau.md)) (~7 h)
*Lun. 29 : lundi de Pâques, férié. Bon créneau pour le lab long.*
- [ ] Lire : plan d'adressage (table CIDR), peering et transit, UDR et routes effectives, NSG (exemple pas à pas) et ASG
- [ ] Lab fiche 04, première moitié : hub + 2 spokes, preuve de non-transitivité, UDR vers une NVA simulée, NSG + ASG + IP flow verify
- [ ] Refaire l'exemple pas à pas NSG sans regarder la solution
- [ ] Fiches détaillées [VNet et sous-réseaux](topics/04-reseau/01-vnet-sous-reseaux.md), [peering](topics/04-reseau/02-peering.md), [UDR](topics/04-reseau/03-routage-udr.md), [NSG/ASG](topics/04-reseau/04-nsg-asg.md) + leurs questions flash
- [ ] Faire une fois l'exam sandbox Microsoft (interface, études de cas) : avancé ici, il reste ensuite du temps pour s'y habituer

## S7 — 5 → 11 avr. : réseau, partie 2 ([fiche 04](topics/04-reseau.md)) et premier examen blanc externe (~8 h)
- [ ] Lire : service vs private endpoint, DNS privé, Azure DNS et alias, Bastion, Load Balancer et dépannage, accès sortant par défaut
- [ ] Lab fiche 04, seconde moitié : private endpoint + zone `privatelink` + `nslookup`, LB interne avec sonde (et la panne volontaire), Bastion Developer (optionnel)
- [ ] Questions d'entraînement + auto-test de la fiche 04
- [ ] Fiches détaillées [accès privé](topics/04-reseau/05-acces-prive.md), [DNS](topics/04-reseau/06-dns.md), [Load Balancer](topics/04-reseau/07-load-balancer.md), [Network Watcher](topics/04-reseau/08-network-watcher.md) + leurs questions flash
- [ ] Dim. 11 : **examen blanc externe n°1** (MeasureUp, mode certification) : score par domaine → [suivi.md](suivi.md). Le monitoring n'est pas encore vu : un score faible y est normal

## S8 — 12 → 18 avr. : monitoring, sauvegarde et consolidation ([fiche 05](topics/05-monitoring-sauvegarde.md)) (~8 h)
*Semaine la plus chargée : les sections « (approfondissement) » des fiches détaillées du topic 05 sont facultatives cette semaine.*
- [ ] Lire : métriques et logs, diagnostic settings, KQL (antisèche SQL ↔ KQL), alertes et action groups, Network Watcher, RSV vs Backup vault, ASR
- [ ] Lab fiche 05 (9 étapes) : Log Analytics + 3 requêtes KQL, alerte + action group + alert processing rule, IP flow verify (rapide : déjà fait en S6), sauvegarde et restauration d'une VM, **nettoyage du coffre** (soft delete)
- [ ] Questions d'entraînement + auto-test de la fiche 05
- [ ] Fiches détaillées [Azure Monitor](topics/05-monitoring-sauvegarde/01-azure-monitor.md), [alertes](topics/05-monitoring-sauvegarde/02-alertes.md), [insights](topics/05-monitoring-sauvegarde/03-insights-reseau.md), [coffres](topics/05-monitoring-sauvegarde/04-coffres.md), [restauration](topics/05-monitoring-sauvegarde/05-restauration.md), [Site Recovery](topics/05-monitoring-sauvegarde/06-site-recovery.md), [rapports backup](topics/05-monitoring-sauvegarde/07-rapports-alertes-backup.md) + leurs questions flash
- [ ] Ven. 16 (J-7) : relire le guide d'étude : les compétences ont-elles changé ?
- [ ] Sam. 17 : **examen blanc externe n°2** (MeasureUp, mode certification) : score par domaine → [suivi.md](suivi.md)
- [ ] Dim. 18 : reprendre les 2 domaines les plus faibles (MeasureUp n°1 et n°2) : relire les « Pièges d'examen » et refaire le lab de chaque erreur
- [ ] Répétition espacée : questions flash du topic 05 (J+1, J+3 ; J+7 en S9) et des fiches détaillées encore ratées

## S9 — 19 → 23 avr. : examen blanc et finition (~4 h)
- [ ] **Lun. 19 : [examen blanc](examen-blanc.md)** en conditions réelles (50 Q, 100 min, sans revenir sur les séries oui/non et l'étude de cas). Visé : ≥ 80 %
- [ ] Mar. 20 : relire les explications de toutes les questions ratées ou hésitantes ; practice assessment Microsoft final (≥ 85 % visé) ; questions flash du topic 05 à J+7
- [ ] **Mer. 21 : J-2** : [fiche de synthèse](fiche-synthese.md) + fiche d'erreurs + [glossaire](glossaire.md). Aucun nouveau sujet
- [ ] Jeu. 22 : repos, relecture des cheat codes seulement
- [ ] **Ven. 23 : examen** → [checklist-examen.md](checklist-examen.md)
