# Mesurer l'automatisation et la gouvernance — FinOps Certified Engineer
> Fiche détaillée du sujet « Mesure » de la mind map de [05 — Automatisation et gouvernance](../05-automatisation-gouvernance.md). Domaine officiel : **Automation** (thème officiel du cours ; liens avec *Data-Driven Decision Making* ; KPIs des capabilities *Automation, Tools & Services* et *Governance, Policy & Risk*).

## L'essentiel en 5 lignes
- **Couverture** : *Governance Automation Coverage* = part des politiques actives appliquées par des **contrôles automatisés** vs manuels ; côté outils, part des **activités manuelles répétables** automatisées.
- **Justesse** : *False Positive Rate* = part des violations signalées qui, **après revue**, n'en étaient pas ; c'est le KPI qui autorise (ou non) à passer d'approbation à automatique.
- **Coût pour l'ingénierie** : *Service Impact* = fréquence à laquelle les actions d'application (**blocages, throttling, rollbacks**) ont **perturbé un déploiement ou un service légitime**.
- **Efficacité** : *Policy Adherence Rate* (part de la dépense conforme), *Breach Rate*, *Violations Prevented*, *Guardrail Effectiveness* (exceptions, contournements), *Zero-Utilization Remediation Rate*, *Time to Policy Response*.
- **Valeur** : économies ou coûts évités par l'automatisation **vs investissement total**, coût inactif évité, adoption par persona, *time to value* ; une règle qui bloque à tort est un **bug de la règle**, pas une faute du développeur.

## Automation coverage
### Deux KPIs de couverture
| KPI | Capability | Définition officielle (paraphrase) | Formule pratique |
|---|---|---|---|
| **Governance Automation Coverage** | Governance, Policy & Risk | *« Proportion of active policies enforced through automated controls versus manual processes »* | Politiques appliquées automatiquement / politiques actives |
| **Automatisation des activités** | Automation, Tools & Services | *« The proportion of repeatable and manual FinOps activities that have been successfully automated »* | Activités répétables automatisées / activités répétables recensées |

### Exemples de calcul
- 20 politiques actives ; 7 appliquées par du code (Azure Policy `deny`/`modify`, SCP, contrainte GCP), 13 vérifiées à la main → **7 / 20 = 35 %**.
- Inventaire de 40 tâches répétables (exports, rapports, nettoyages, alertes) ; 14 automatisées → **35 %**. Objectif : tendance **à la hausse** avec la maturité.
- Attention au dénominateur : une politique en `audit` seul est **automatisée en détection** mais pas en application. Définir la convention (compter seulement `deny` / `modify` / remédiation, ou toute évaluation automatique) et la garder stable.

### Autres KPIs de couverture et d'efficacité
| KPI | Définition officielle (citation ou paraphrase) | Formule pratique |
|---|---|---|
| **Policy Adherence Rate** | *« Proportion of total technology spend covered by compliant resources as defined by active policies »* | Dépense des ressources conformes / dépense totale |
| **Breach Rate** | *« Percentage of resource deployments (or changes) that violate defined policy at the time of check »* | Déploiements non conformes au contrôle / déploiements contrôlés |
| **Violations Prevented** | Violations **empêchées** avant mise en œuvre, et taux d'exception à ces politiques | Nombre de refus (deny, fail CI) ; exceptions / violations |
| **Guardrail Effectiveness** | *« Volume and trend of policy exceptions, overrides, and non-compliant provisioning events »* | Exceptions + overrides + provisionnements non conformes, par mois |
| **Zero-Utilization Remediation Rate** | % des ressources à utilisation nulle signalées **traitées dans la fenêtre** de gouvernance | Traitées dans la fenêtre / signalées |
| **Time to Policy Response** | Délai moyen entre l'identification d'un **manque** de politique et la mise en place du contrôle | Moyenne (date d'activation − date d'identification) |
| Commitment Coverage, Risk Register Currency | KPIs de la même capability, hors automatisation | Voir [05-regles](../03-optimisation-tarif/05-regles.md) |

Exemples :
- Dépense mensuelle 2,4 M€, dont 2,04 M€ sur des ressources conformes → *Policy Adherence Rate* = **85 %**.
- 1 200 déploiements contrôlés en CI, 90 non conformes au premier passage → *Breach Rate* = **7,5 %**. En baisse = les équipes intègrent la règle (modules conformes, *paved road*).
- 80 ressources à utilisation nulle signalées le 1er du mois, 68 décommissionnées ou justifiées dans la fenêtre de 7 jours → **85 %**.
- 140 violations stoppées avant déploiement dans le mois (refus `deny`, échecs CI en fail), 14 exceptions accordées sur ces politiques → *Violations Prevented* = **140**, taux d'exception = 14 / 140 = **10 %**. Un taux d'exception qui monte indique une règle mal calibrée ou un besoin légitime non couvert.
- Manque identifié le 3 mars (pas de contrôle des SKU GPU), règle active le 24 mars → *Time to Policy Response* = **21 jours** pour cette politique.

## False positive rate
### Définition et calcul
- *« Share of flagged policy violations that, on review, were not actual violations »*.
- **FPR = violations signalées jugées légitimes après revue / violations signalées**.
- Exemple : 50 ressources signalées comme orphelines, 10 étaient utiles (disques de reprise, volumes montés à la demande) → FPR = **20 %**.

### Pourquoi c'est central pour l'automatisation
| FPR | Lecture | Niveau d'automatisation conseillé |
|---|---|---|
| Inconnu | Règle jamais mesurée | **Rapport / dry-run** |
| Élevé (ex. > 10 %, seuil illustratif) | Règle trop large | Affiner les filtres, approbation humaine |
| Faible et stable | Règle fiable | Automatique (avec garde-fous) |

- Effet d'échelle : une règle à 5 % de FPR appliquée à 2 000 ressources = **100** actions à tort. Plus la portée est large, plus le FPR doit être bas.
- Sources de faux positifs typiques : tags absents (propriétaire inconnu), fenêtres de mesure trop courtes, ressources saisonnières, environnements de reprise.
- Mesurer suppose une **revue** : décision tracée (bouton ChatOps « légitime », exemption **Mitigated**, exclusion motivée).

### Comment l'obtenir
| Source | Donnée |
|---|---|
| Custodian en dry-run (`resources.json`) | Ressources signalées |
| Retours ChatOps / tickets | Signalements contestés et motif |
| Exemptions Azure Policy (catégorie, sous-état de conformité) | Dérogations légitimes |
| Restaurations de snapshots après suppression | Faux positifs **après** action (les plus coûteux) |

## Service impact
### Définition et calcul
- *« Rate at which enforcement actions (blocks, throttles, rollbacks) disrupted a legitimate deployment or service »*.
- **Service Impact = actions d'application ayant gêné un travail légitime / actions d'application** (ou par nombre de déploiements, selon la convention choisie).
- Exemple : une nouvelle règle bloquante refuse 60 déploiements dans la semaine ; 48 étaient légitimes (le pipeline taguait **après** création) → 48 / 60 = **80 %** des blocages à tort, et 48 / 400 déploiements = **12 %** des déploiements perturbés. Action : repasser en audit/warn, corriger le pipeline (tag **à la création**), garder un chemin d'exception, puis rebloquer.

### Réduire le Service Impact
- Introduire chaque règle en **audit / warn** et mesurer avant de bloquer.
- **Corriger plutôt que bloquer** quand c'est possible (`modify` qui hérite le tag avant le `deny`).
- Messages d'erreur **actionnables** et modules conformes prêts à l'emploi (*paved road*).
- Chemin d'**exception** rapide et tracé, y compris pour l'urgence.
- Throttling et arrêts planifiés avec **exclusions** pour les charges critiques, et rollback testé.

### Lecture conjointe des KPIs
| Symptôme | KPIs qui bougent | Interprétation | Réponse |
|---|---|---|---|
| Beaucoup de blocages légitimes | *Service Impact* ↑, *False Positive Rate* ↑ | Règle trop stricte ou mal ciblée | Warn, affiner, exceptions tracées |
| Exceptions qui s'accumulent | *Guardrail Effectiveness* se dégrade | Règle inadaptée ou contournement | Revoir le standard, chemin pavé |
| Peu de violations, peu de blocages, adhérence haute | *Breach Rate* ↓, *Policy Adherence Rate* ↑ | Règle intégrée par les équipes | Étendre le périmètre |
| Adhérence haute mais coût qui dérive | *Policy Adherence Rate* ↑, unit cost ↑ | Les règles ne visent pas les bons leviers | Revoir les cibles d'automatisation |
| Couverture élevée mais FPR élevé | *Automation Coverage* ↑, FPR ↑ | Automatisation de mauvaise qualité | Ralentir, mesurer avant d'étendre |

- *Service Impact* matérialise l'**Iron Triangle** : un contrôle qui protège le coût en cassant la vitesse ou la qualité n'est pas un succès ([04-guardrail-ou-gate](04-guardrail-ou-gate.md)).

## Mesurer la valeur de l'automatisation
### KPIs de *Automation, Tools & Services*
| KPI (Framework) | Exemple de mesure |
|---|---|
| *« Total cost savings or cost avoidance generated by automation solutions and FinOps tools over a defined period »* vs investissement total | 330 k€ de bénéfices pour 160 k€ investis |
| *« Idle cost avoided and assets reclaimed »* | Coût des VM dev arrêtées la nuit, disques supprimés |
| *« Spend prevented or redirected »* | Coût évité par les PR bloquées ou modifiées (Infracost suit l'écart entre coût maximal d'une PR et coût mergé) |
| Adoption par persona | Part des équipes qui utilisent les dashboards et répondent aux alertes |
| Satisfaction / NPS des personas | Enquête trimestrielle |
| Évaluation post-implémentation | Résultats vs critères de succès fixés **au départ** |
| *« The time to value realized from new automation solutions implemented »* | Délai entre décision et premier bénéfice mesuré, en **baisse** avec la maturité |

### Exemple chiffré : arrêt nocturne
- 120 VM dev à 0,30 €/h en moyenne ; arrêt 108 h par semaine chacune (168 h − 60 h ouvrées).
- Coût inactif évité = 120 × 0,30 × 108 = **3 888 €/semaine**, ≈ 202 k€/an (52 semaines).
- C'est de la **savings** (réduction d'un coût existant) si les VM tournaient en continu avant ; si la règle s'applique dès la création de nouvelles VM, c'est de la **cost avoidance**. Les deux se rapportent **séparément** : [06-savings-vs-avoidance](../../../03-finops-practitioner/topics/04-quantify-business-value/06-savings-vs-avoidance.md).
- Coût de l'automatisation : 2 jours d'ingénierie + exploitation ; FPR suivi via les opt-out `schedule=off` demandés.

## Culture d'ingénierie
- Principe *Everyone takes ownership for their technology usage* : l'automatisation **route** vers le propriétaire, elle ne remplace pas sa responsabilité.
- Tag `owner` / `team` obligatoire : condition pour **notifier, escalader et refacturer**, et pour mesurer par équipe.
- Les exceptions sont **tracées, datées et revues** ; elles alimentent l'évolution des standards (critère Run de *Governance, Policy & Risk*).
- **Pas de blâme** : un blocage injustifié est un **bug de la règle** (*False Positive Rate*, *Service Impact*), pas une faute du développeur.
- Publier les KPIs par équipe dans les dashboards ([05-budgets-dashboards](../04-valeur-prevision/05-budgets-dashboards.md)) et choisir les KPIs d'ingénierie qui pilotent vraiment ([02-kpis-ingenierie](../04-valeur-prevision/02-kpis-ingenierie.md)).

### D'où viennent les données
| KPI | Source Azure | Source AWS / multi-cloud |
|---|---|---|
| Policy Adherence Rate | États de conformité (Resource Graph `policyresources`) joints au coût FOCUS par `ResourceId` | AWS Config + Data Exports |
| Breach Rate, Violations Prevented | Événements `deny` (activity log), échecs CI | CloudTrail (refus SCP), échecs CI |
| Guardrail Effectiveness | Exemptions (`complianceState == "Exempt"`), sous-état | Exceptions tracées (tickets, labels de PR) |
| Governance Automation Coverage | Inventaire des politiques et de leur effet | Inventaire SCP, règles Config, règles CI |
| Spend prevented | Infracost (coût évité), gates approuvés ou refusés | Idem |

### Requêtes de base (Azure)
```kusto
// Répartition des états de conformité Azure Policy (Resource Graph)
policyresources
| where type == "microsoft.policyinsights/policystates"
| extend complianceState = tostring(properties.complianceState),
         assignment = tostring(properties.policyAssignmentName)
| summarize resources = count() by assignment, complianceState
| order by assignment asc
```
```sql
-- Policy Adherence Rate : coût des ressources conformes / coût total
-- (table de conformité exportée depuis Resource Graph, jointe au coût FOCUS)
SELECT SUM(CASE WHEN c.compliance_state = 'Compliant' THEN f.EffectiveCost ELSE 0 END)
       / SUM(f.EffectiveCost) AS policy_adherence_rate
FROM finops.focus_costs f
LEFT JOIN finops.policy_states c
  ON lower(f.ResourceId) = lower(c.resource_id)
WHERE f.ChargePeriodStart >= DATE '2027-03-01'
  AND f.ChargePeriodStart <  DATE '2027-04-01';
```
- Convention à fixer : une ressource sans état de conformité (non évaluée) compte comme **non conforme** ici ; un coût sans `ResourceId` (support, achats) se traite à part.
- `EffectiveCost` (coût amorti) plutôt que `BilledCost` pour ne pas pénaliser le mois d'achat d'une réservation : choix à documenter. Colonnes FOCUS : [04-focus](../01-comprendre-couts-allocation/04-focus.md).

### Tableau de bord trimestriel (illustratif)
| KPI | T1 | T2 | Cible | Tendance |
|---|---|---|---|---|
| Governance Automation Coverage | 35 % | 50 % | 70 % | Bonne |
| Policy Adherence Rate | 85 % | 91 % | 95 % | Bonne |
| Breach Rate (CI, premier passage) | 7,5 % | 4 % | < 5 % | Bonne |
| False Positive Rate (nettoyage) | 15 % | 5 % | < 5 % | À surveiller |
| Service Impact | 2 % | 0,5 % | < 1 % | Bonne |
| Exceptions actives (Guardrail Effectiveness) | 12 | 31 | Stable | **Alerte** : besoin non couvert ou règle inadaptée |
| Time to Policy Response | 30 j | 18 j | < 21 j | Bonne |

- Lire les KPIs **ensemble** : une couverture qui monte avec des exceptions qui triplent signale une automatisation qui avance plus vite que les standards.
- Cadence : revue mensuelle des règles et exceptions par l'équipe plateforme, synthèse trimestrielle à Leadership (critère de reporting de conformité de *Governance, Policy & Risk*).

## Tableaux de comparaison / de décision
| Question | KPI |
|---|---|
| Les contrôles gênent-ils le travail légitime ? | **Service Impact** |
| La règle signale-t-elle de vraies violations ? | **False Positive Rate** |
| Quelle part des règles est appliquée par du code ? | **Governance Automation Coverage** |
| Quelle part de la dépense est conforme ? | **Policy Adherence Rate** |
| Les équipes contournent-elles les règles ? | **Guardrail Effectiveness** |
| Combien de déploiements violent la règle au contrôle ? | **Breach Rate** |
| Combien de violations ont été stoppées avant déploiement ? | **Violations Prevented** |
| Les ressources inutilisées sont-elles traitées à temps ? | **Zero-Utilization Remediation Rate** |
| En combien de temps comble-t-on un manque de politique ? | **Time to Policy Response** |
| L'outil vaut-il son prix ? | Économies + coûts évités **vs investissement total** |

## Pièges d'examen
- Confondre *Policy Adherence Rate* (part de **dépense** conforme) et *Service Impact* (gêne causée aux déploiements légitimes).
- Viser une couverture d'automatisation maximale sans suivre le **False Positive Rate** : on automatise des erreurs à grande échelle.
- Lire un *Breach Rate* en baisse comme un échec du contrôle : c'est souvent le signe que les équipes ont **intégré** la règle.
- Additionner **savings** et **cost avoidance** dans un seul chiffre « économies ».
- Mesurer sans **revue** : un FPR exige une décision humaine sur chaque signalement contesté.
- Blâmer le développeur bloqué : un blocage injustifié est un bug de la règle.
- Juger un outil sur l'adoption seule ou sur le ROI seul : le Framework cite les deux, plus le *time to value*.
- Oublier que *Time to Policy Response* mesure la **réactivité de la gouvernance**, pas le temps de remédiation d'une ressource.

## Questions flash
1. Définition du *Service Impact* ?
<details><summary>Réponse</summary>

Fréquence à laquelle les actions d'application (blocages, throttling, rollbacks) ont **perturbé un déploiement ou un service légitime**.
</details>

2. Formule du *False Positive Rate* ?
<details><summary>Réponse</summary>

Violations signalées jugées **non réelles** après revue / violations signalées.
</details>

3. 20 politiques actives, 7 appliquées par du code : *Governance Automation Coverage* ?
<details><summary>Réponse</summary>

**35 %**.
</details>

4. Quel KPI mesure la part de la dépense portée par des ressources conformes ?
<details><summary>Réponse</summary>

***Policy Adherence Rate***.
</details>

5. Quel KPI suit exceptions, overrides et provisionnements non conformes ?
<details><summary>Réponse</summary>

***Guardrail Effectiveness***.
</details>

6. Un contrôle bloque 15 % de déploiements légitimes : quels KPIs, quelle réponse ?
<details><summary>Réponse</summary>

*Service Impact* et *False Positive Rate* (souvent *Guardrail Effectiveness*) ; repasser en audit/warn, corriger la cause, chemin d'exception tracé.
</details>

7. 1 200 déploiements contrôlés, 90 non conformes : *Breach Rate* ?
<details><summary>Réponse</summary>

**7,5 %**.
</details>

8. Que mesure *Time to Policy Response* ?
<details><summary>Réponse</summary>

Le délai moyen entre l'identification d'un **manque de politique** et la mise en place du contrôle correspondant.
</details>

9. KPI principal de valeur d'un outil d'automatisation selon le Framework ?
<details><summary>Réponse</summary>

Économies ou coûts évités sur une période **comparés à l'investissement total** (avec coût inactif évité, adoption, *time to value*).
</details>

10. Un blocage injustifié est-il une faute du développeur ?
<details><summary>Réponse</summary>

Non : c'est un **bug de la règle**, à corriger (FPR, Service Impact).
</details>

## Sources
- https://www.finops.org/framework/capabilities/policy-governance/ — définitions des KPIs Governance (Policy Adherence Rate, Governance Automation Coverage, Violations Prevented, Breach Rate, False Positive Rate, Service Impact, Guardrail Effectiveness, Zero-Utilization Remediation Rate, Time to Policy Response)
- https://www.finops.org/framework/capabilities/automation-tools-services/ — KPIs de valeur des outils et de l'automatisation
- https://www.finops.org/framework/principles/ — principe d'ownership
- https://learn.microsoft.com/en-us/azure/governance/policy/concepts/exemption-structure — requête Resource Graph des ressources exemptées
- https://learn.microsoft.com/en-us/azure/governance/policy/how-to/get-compliance-data — sources de conformité (Resource Graph, activity log)
- https://www.infracost.io/docs/infracost_cloud/guardrails/ — suivi du coût évité par PR
