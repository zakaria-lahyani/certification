# To-do — AZ-104 (17 mai → 30 juil. 2027)

> 11 semaines × ~6 h. Le réseau et l'identité ont 2 semaines chacun, car c'est là qu'on perd des points.
> Chaque [fiche topic](README.md#fiches-par-topic) se travaille dans cet ordre : **Ce qu'il faut maîtriser → Lab guidé → Questions d'entraînement → Auto-test**.
> Après chaque lab : **supprimer le resource group** (étape « Nettoyage » de la fiche).
> **Fiches détaillées** : chaque semaine, celles du topic en cours (sections « (approfondissement) » facultatives). **Répétition espacée** des questions flash : les refaire à **J+1, J+3 et J+7** après la première lecture, sans regarder la fiche ; chaque raté va dans la fiche d'erreurs de [suivi.md](suivi.md).
> L'[examen blanc](examen-blanc.md) (50 Q) est gardé **intact** pour le lun. 26 juil. : ne pas le lire avant.

## S1 — 17 → 23 mai : diagnostic et préparation
- [ ] **Réserver l'examen le 30 juil.** (Pearson VUE via Microsoft Learn) → [checklist](checklist-examen.md)
- [ ] Abonnement Azure de lab + **budget avec alerte** (c'est aussi l'étape 6 du lab de la fiche 01)
- [ ] **Practice assessment Microsoft à froid** (le nouveau, sur AI Skills Navigator, lié depuis la page de l'examen ; l'ancien sur Learn n'est plus mis à jour) → [suivi.md](suivi.md)
- [ ] Diagnostic complémentaire : les **Questions d'entraînement** des 5 fiches, sans rien lire (60 Q, ~75 min) → score par fiche dans [suivi.md](suivi.md)
- [ ] Cloner les labs officiels (GitHub *MicrosoftLearning/AZ-104-MicrosoftAzureAdministrator*) : ils complètent les labs des fiches

## S2 — 24 → 30 mai : identité Entra ([fiche 01](topics/01-identites-gouvernance.md), partie 1)
- [ ] Lire : utilisateurs et groupes, licences, B2B, SSPR, rôles Entra vs rôles Azure
- [ ] Lab fiche 01, étape 1 : utilisateur, groupe (avec le repli managed identity si le tenant ne le permet pas)
- [ ] Lab officiel : utilisateurs, groupes dynamiques, invité B2B
- [ ] Fiche d'erreurs : chaque « rôle Entra ou rôle Azure ? » raté
- [ ] Fiche détaillée [Entra ID](topics/01-identites-gouvernance/01-entra-id.md) + ses questions flash

## S3 — 31 mai → 6 juin : RBAC et gouvernance ([fiche 01](topics/01-identites-gouvernance.md), partie 2)
- [ ] Lire : RBAC et héritage, rôles custom, Policy (effets, ordre D-AM-D-A, remediation), locks, déplacements, budgets
- [ ] Lab fiche 01, étapes 2 à 6 : rôle custom + *Check access*, policy Deny puis Modify + remediation, tests des locks (dont `listKeys` sous ReadOnly), budget
- [ ] Questions d'entraînement + auto-test de la fiche 01
- [ ] Fiches détaillées [RBAC](topics/01-identites-gouvernance/02-azure-rbac.md), [gouvernance](topics/01-identites-gouvernance/03-gouvernance.md), [coûts](topics/01-identites-gouvernance/04-couts.md) + leurs questions flash

## S4 — 7 → 13 juin : stockage ([fiche 02](topics/02-stockage.md))
- [ ] Lire : redondance et conversions, niveaux d'accès, SAS (anatomie de l'URL), soft delete vs versioning vs snapshots, object replication, Azure Files avec identité
- [ ] Lab fiche 02 (10 étapes, < 0,10 €) : redondance, versioning et restauration, 3 types de SAS et leur révocation, lifecycle, AzCopy, partage + snapshot, pare-feu, Shared Key désactivé
- [ ] Questions d'entraînement + auto-test de la fiche 02
- [ ] Fiches détaillées [accès](topics/02-stockage/01-acces.md), [compte](topics/02-stockage/02-compte.md), [données](topics/02-stockage/03-donnees.md) + leurs questions flash

## S5 — 14 → 20 juin : ARM, Bicep et VM ([fiche 03](topics/03-compute.md), partie 1)
- [ ] Lire : Bicep et ARM (exercices « quoi modifier »), modes de déploiement, export, VM, disques, encryption at host, availability sets vs zones
- [ ] Lab fiche 03, étapes Bicep et VM : déployer, modifier, exporter, `decompile` ; VM + resize + disque de données
- [ ] Faire les 8 exercices « quoi modifier » en ARM et en Bicep
- [ ] Fiches détaillées [ARM et Bicep](topics/03-compute/01-arm-bicep.md), [VM](topics/03-compute/02-vm.md) + leurs questions flash

## S6 — 21 → 27 juin : VMSS, conteneurs et App Service ([fiche 03](topics/03-compute.md), partie 2)
- [ ] Lire : VMSS Uniform vs Flexible, ACR, ACI, Container Apps, niveaux App Service, slots, domaines et TLS, backup
- [ ] Lab fiche 03, étapes suivantes : ACR build + ACI, Container App avec règle de scale, App Service + slot + swap + setting sticky
- [ ] Questions d'entraînement + auto-test de la fiche 03
- [ ] Fiches détaillées [conteneurs](topics/03-compute/03-conteneurs.md), [App Service](topics/03-compute/04-app-service.md) + leurs questions flash

## S7 — 28 juin → 4 juil. : réseau, partie 1 ([fiche 04](topics/04-reseau.md))
- [ ] Lire : plan d'adressage (table CIDR), peering et transit, UDR et routes effectives, NSG (exemple pas à pas) et ASG
- [ ] Lab fiche 04, première moitié : hub + 2 spokes, preuve de non-transitivité, UDR vers une NVA simulée, NSG + ASG + IP flow verify
- [ ] Refaire l'exemple pas à pas NSG sans regarder la solution
- [ ] Fiches détaillées [VNet et sous-réseaux](topics/04-reseau/01-vnet-sous-reseaux.md), [peering](topics/04-reseau/02-peering.md), [UDR](topics/04-reseau/03-routage-udr.md), [NSG/ASG](topics/04-reseau/04-nsg-asg.md) + leurs questions flash

## S8 — 5 → 11 juil. : réseau, partie 2 ([fiche 04](topics/04-reseau.md))
- [ ] Lire : service vs private endpoint, DNS privé, Azure DNS et alias, Bastion, Load Balancer et dépannage, accès sortant par défaut
- [ ] Lab fiche 04, seconde moitié : private endpoint + zone `privatelink` + `nslookup`, LB interne avec sonde (et la panne volontaire), Bastion Developer (optionnel)
- [ ] Questions d'entraînement + auto-test de la fiche 04
- [ ] Fiches détaillées [accès privé](topics/04-reseau/05-acces-prive.md), [DNS](topics/04-reseau/06-dns.md), [Load Balancer](topics/04-reseau/07-load-balancer.md), [Network Watcher](topics/04-reseau/08-network-watcher.md) + leurs questions flash

## S9 — 12 → 18 juil. : monitoring et sauvegarde ([fiche 05](topics/05-monitoring-sauvegarde.md))
- [ ] Lire : métriques et logs, diagnostic settings, KQL (antisèche SQL ↔ KQL), alertes et action groups, Network Watcher, RSV vs Backup vault, ASR
- [ ] Lab fiche 05 (9 étapes) : Log Analytics + 3 requêtes KQL, alerte + action group + alert processing rule, IP flow verify, sauvegarde et restauration d'une VM, **nettoyage du coffre** (soft delete)
- [ ] Questions d'entraînement + auto-test de la fiche 05
- [ ] Fiches détaillées [Azure Monitor](topics/05-monitoring-sauvegarde/01-azure-monitor.md), [alertes](topics/05-monitoring-sauvegarde/02-alertes.md), [insights](topics/05-monitoring-sauvegarde/03-insights-reseau.md), [coffres](topics/05-monitoring-sauvegarde/04-coffres.md), [restauration](topics/05-monitoring-sauvegarde/05-restauration.md), [Site Recovery](topics/05-monitoring-sauvegarde/06-site-recovery.md), [rapports backup](topics/05-monitoring-sauvegarde/07-rapports-alertes-backup.md) + leurs questions flash

## S10 — 19 → 25 juil. : consolidation
- [ ] **Examens blancs externes** (MeasureUp, mode certification) : score par domaine → [suivi.md](suivi.md)
- [ ] Reprendre les 2 domaines les plus faibles : relire les « Pièges d'examen » et refaire le lab de chaque erreur
- [ ] Répétition espacée : questions flash du topic 05 (J+1, J+3, J+7) et des fiches détaillées encore ratées
- [ ] Faire une fois l'exam sandbox Microsoft (interface, études de cas)
- [ ] Ven. 23 (J-7) : relire le guide d'étude : les compétences ont-elles changé ?

## S11 — 26 → 30 juil. : examen blanc et finition
- [ ] **Lun. 26 : [examen blanc](examen-blanc.md)** en conditions réelles (50 Q, 100 min, sans revenir sur les séries oui/non et l'étude de cas). Visé : ≥ 80 %
- [ ] Mar. 27 : relire les explications de toutes les questions ratées ou hésitantes ; practice assessment Microsoft final (≥ 85 % visé)
- [ ] **Mer. 28 : J-2** : [fiche de synthèse](fiche-synthese.md) + fiche d'erreurs + [glossaire](glossaire.md). Aucun nouveau sujet
- [ ] Jeu. 29 : repos, relecture des cheat codes seulement
- [ ] **Ven. 30 : examen** → [checklist-examen.md](checklist-examen.md)
