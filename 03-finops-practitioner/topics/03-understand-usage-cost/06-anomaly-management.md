# Anomaly Management — FinOps Certified Practitioner
> Fiche détaillée du sujet « Anomaly Management » de la mind map de [03 — Understand Usage & Cost](../03-understand-usage-cost.md). Domaine officiel : **Understand Usage & Cost** (capability *Anomaly Management*).

## L'essentiel en 5 lignes
- **Définition** : détecter, identifier, clarifier, alerter et gérer **à temps** les irrégularités de coût et d'usage **inattendues ou non prévues** (*unexpected or unforecasted*). Une anomalie = un niveau de dépense **différent (généralement supérieur)** de la dépense historique ou attendue.
- **3 blocs** : **Detect** (outils, création et journalisation des alertes, **routage** aux responsables) · **Enable** (données nécessaires renvoyées à **Data Ingestion**, **politiques**) · **Manage** (analyser, catégoriser, **faux positifs**, enquêter, documenter).
- **Résolution** : **corriger l'environnement**, **ou ajuster le coût attendu** du périmètre, ou **reconnaître et documenter** l'anomalie. Une anomalie n'est pas forcément « mauvaise ».
- **Engineering** reçoit les alertes, enquête, corrige, documente, et **prévient à l'avance** des dépenses prévues ; les **métadonnées d'allocation** routent l'alerte vers le bon propriétaire.
- KPIs : **MTTD**, délai de notification du propriétaire, durée de résolution, **coût évité avant la facture**, alertes **suspendues**, anomalies non actionnables justifiées ; KPI *Anomaly Detection Rate* (IA) : vert **< 2 %**, jaune **2–7 %**, rouge **> 7 %**.

## Définition et vocabulaire
- Page capability : anomalies = *« levels of spending that are different (usually higher) than normal historical or expected spend »*.
- Terminologie : *« unpredicted variations resulting in increases in cloud spending »*, au-delà de ce que les tendances historiques suggèrent.
- Ancien nom : **Managing Anomalies** → Anomaly Management.
- Cheat code : **« Anomalie = inattendu, pas forcément mauvais »**.

### Termes officiels (terminologie *Anomaly Management*)
| Terme | Définition | À retenir |
|---|---|---|
| **Severity** | Classement de l'impact : **low, medium, high, critical** | Une anomalie peut **monter en sévérité** à mesure que son coût s'accumule ; idéalement les seuils sont contrôlés par les utilisateurs métier (à vérifier) |
| **Timescale** | Fenêtre de détection : **au jour** ou sur quelques jours consécutifs | Les budgets se suivent au **mois, trimestre, année** → une alerte budget ne remplace pas la détection |
| **Historical patterns** | La dépense passée sert de **baseline** | Sans connaissance du futur (forecast, événements), plus de **faux positifs** |
| **False positive** | *« When a system incorrectly detects an anomaly although none has occurred »* | À documenter, ajuster les seuils |
| **False negative** | *« When a system fails to detect an anomaly that has occurred »* | Le plus coûteux : la dépense continue |

### Exemple de grille de sévérité (illustrative, à définir par l'organisation)
| Severity | Critère d'impact (exemple) | Réponse attendue (exemple) |
|---|---|---|
| Low | < 100 €/jour d'écart | Revue hebdomadaire par l'équipe |
| Medium | 100 à 1 000 €/jour | Notification du propriétaire, traitement sous quelques jours |
| High | 1 000 à 10 000 €/jour | Ticket, traitement le jour même |
| Critical | > 10 000 €/jour ou hausse continue | Escalade immédiate (Leadership, Security si suspicion de compromission) |

Le Framework fixe les **4 niveaux**, pas les montants : Leadership et Finance fixent les **seuils en %** qui déclenchent action ou revue.

### Réduire les faux positifs
- Donner au système une **connaissance du futur** : forecast, calendrier des lancements, événements prévus (sinon il ne voit que l'historique).
- **Engineering prévient** avant un lancement ; l'équipe documente l'événement.
- Ajuster les **seuils** par service et par persona (Run) plutôt que désactiver la détection.
- Suivre les anomalies **non actionnables** par catégorie pour affiner les règles.

## Detect Enable Manage
### Bloc 1 : Detect anomalies
- Définir les **outils** de détection de la dépense anormale.
- Identifier et documenter comment les alertes sont **créées et journalisées**.
- Identifier et documenter comment les **responsables** sont identifiés.
- Mettre en place des mécanismes pour **alerter à temps** les bonnes parties par les bons canaux.

### Bloc 2 : Enable anomaly detection
- Définir les informations nécessaires à l'efficacité de la détection et les **renvoyer à Data Ingestion** (boucle de feedback). Voir [01 — Data Ingestion](01-data-ingestion.md).
- Créer les **politiques** de gestion des anomalies.

### Bloc 3 : Manage anomalies
- **Analyser** les anomalies signalées.
- **Catégoriser**, gérer les **faux positifs**, **enquêter**.
- **Documenter** les anomalies et leurs résolutions.

Cheat code : **« D-E-M : Détecter, Équiper (Enable), Manager »**.

### Comment détecter (description officielle)
- La détection **compare l'usage actuel au passé** : une hausse **prévue** peut donc déclencher une alerte. Exemple de la page : un nouvel environnement d'entraînement qui fait un pic dans un compte sans coût significatif auparavant.
- Examiner **les sous-catégories**, pas seulement le total : *« should examine not only aggregate usage but usage within subcategories »*.
- Granularité utile : coût par **service**, par **compte ou projet**, par **tag d'allocation**.
- Les **métadonnées d'allocation** sont *« critical to effective anomaly detection »* : elles disent **qui** doit résoudre. Voir [03 — Allocation](03-allocation.md).
- Détection par **machine learning** typique, fournie par les fournisseurs ou des plateformes tierces.
- Les lancements prévus doivent être **attendus, gérés et documentés** pour ne pas mobiliser inutilement d'autres personas.

### Exemple : pourquoi analyser par sous-catégorie
Équipe ml, mois courant : GPU **3 600 €** (historique ≈ **1 200 €**), crédit promotionnel **−600 €**.
- Total net = 3 600 − 600 = **3 000 €**. Si l'historique net était ≈ 2 500 €, la hausse apparente n'est que de **+20 %**.
- Ligne GPU seule : 3 600 vs 1 200 = **+200 %** → anomalie évidente.
- Leçon : le crédit **masque** la hausse sur le total ; on détecte **par sous-catégorie** (service, SKU, ressource).

### Entrées / sorties officielles
| Élément | Rôle |
|---|---|
| Données de coût et d'usage de **Data Ingestion** | Matière de la détection |
| Outil de détection : **fournisseur, éditeur ou maison** | Moteur |
| Métadonnées d'allocation alignées sur le reporting ; **stratégie d'allocation** | Routage vers l'équipe responsable |
| Notifications aux parties prenantes ; visibilité **temps réel** | Réaction |
| Politique et gouvernance des attentes | Cadre |
| Documentation des processus de détection, analyse, résolution | Répétabilité |
| Reporting et analyse pour enquêter | Investigation ([05 — Reporting & Analytics](05-reporting-analytics.md)) |
| **Workload / usage optimization** pour traiter les causes ou éteindre l'inutile | Correction |

## Fix or adjust expectation
### Les 3 issues possibles
| Issue | Quand | Exemple |
|---|---|---|
| **Corriger l'environnement** | Gaspillage, erreur, faille | Cluster GPU resté allumé → arrêt, auto-terminaison |
| **Ajuster le coût attendu** du périmètre | Hausse **légitime** et durable | Lancement produit réussi → mettre à jour forecast, budget, seuils |
| **Reconnaître et documenter** | Événement ponctuel expliqué | Test de charge, pic client, faux positif |

- Cheat code : **« Corriger ou ajuster »**. On ne « coupe » pas une dépense qui crée de la valeur business.

### Processus type de réponse (synthèse du framework)
1. **Detect** : alerte sur la sous-catégorie, routée automatiquement au propriétaire via les tags (Walk).
2. **Triage** : faux positif ? dépense **prévue** non annoncée ? sévérité ?
3. **Investigate** : Engineering cherche la cause (ressource oubliée, boucle, mauvais type d'instance, fuite de credentials).
4. **Resolve** : corriger **ou** ajuster le coût attendu avec la Finance **ou** documenter.
5. **Document** : cause, action, coût évité ; mettre à jour les seuils ; **post-mortem** si l'impact est fort (Run).
6. **Mesurer** : MTTD, délai de notification, durée de résolution, coût évité.

## Engineering investigates
### Personas
| Persona | Responsabilités |
|---|---|
| **FinOps Practitioner** | Exigences des outils de détection et d'automatisation, intégration au **ticketing** ; documente et communique mécanismes et **seuils** ; lie la détection aux **métadonnées d'allocation** et fait remonter les besoins à l'Allocation ; garantit l'accès à une donnée brute **quasi temps réel** ; rapports de toutes les anomalies ou des anomalies alertées |
| **Engineering** | S'assure que les équipes reçoivent les alertes et connaissent le processus ; applique les métadonnées à ses ressources ; donne son avis sur seuils et couverture ; **enquête, corrige, documente** ; **prévient** des pics prévus (lancement d'environnement) |
| **Product** | Surveille et investigue les anomalies de son périmètre ; aide à résoudre et documenter avec Engineering |
| **Finance** | Aide à fixer les **seuils en %** qui déclenchent une revue **budget vs réel** ; prévoit une **réserve** (*contingency*) dans les forecasts pour les tendances anormales sous les seuils |
| **Leadership** | Fixe les **seuils en %** qui déclenchent action ou attention ; fixe des politiques liées aux **OKRs et KPIs** ; **impose** la gestion des anomalies aux équipes Engineering et Product |

- Point d'examen : la persona qui **prévient à l'avance** d'une dépense prévue est **Engineering** (pas Finance ni Leadership).
- Allied persona **Security** : une anomalie de coût peut révéler un incident de sécurité (ex. minage sur des credentials compromis) (synthèse ; à rapprocher du rôle des allied personas).

### Maturité
| Crawl | Walk | Run |
|---|---|---|
| On reconnaît que des dépenses anormales peuvent survenir | Détection en partie **automatisée** (fournisseur, tiers ou maison) | Outillage mature **intégré partout** |
| Vérifications **manuelles** via les rapports | Outils connus et utilisés dans la plupart ou tous les départements | Détection, **suggestion de résolution** ou résolution **automatisées**, sévérité adaptée à chaque environnement |
| Réaction **plus d'une semaine après**, quand la facturation arrive | Seuils **contextuels** : % de variation, plafond, dépassement de forecast | Alertes importantes intégrées au **ticketing** / event management |
| **Alertes budget** au lieu d'un service de détection | Segmentation par **métadonnées d'allocation** | Seuils fins liés aux **composants de service**, mis à jour au fil des changements |
| Granularité limitée : **compte ou projet**, sans tags | **Routage automatique** vers les équipes responsables | Alertes et seuils différents **par persona** et niveau de responsabilité |
| Alertes vers une équipe **centrale** ou revue manuelle ; routage **à la main** vers les propriétaires supposés | KPIs d'anomalies suivis dans les équipes clés ; résolutions en partie documentées | Résultat de **chaque** alerte capturé ; **root cause analysis** et **post-mortems** ; les résolutions passées **améliorent** les alertes |

## MTTD and cost avoided
### Mesures de succès officielles
1. **Nombre d'anomalies** par période (global ou par sous-ensemble).
2. **Constance** de l'identification : anomalies **manquées** et **faux positifs**.
3. **Coût associé** aux alertes par période (périmètre total de détection).
4. **MTTD** (*Mean Time To Detect*) par période : efficacité de l'outil.
5. **Délai moyen de notification** du propriétaire : de la détection à l'**accusé de réception**.
6. **Durée** des anomalies non résolues.
7. Temps pour **enquêter et traiter** (une vraie anomalie gaspille tant qu'elle est ouverte).
8. % d'équipes **formées** (dépense variable, ce qui est anormal, responsabilité, réponse).
9. Nombre d'anomalies traitées et **dépense évitée avant la facture**.
10. Anomalies **non actionnables** par catégorie, justifiées : nouveau service, test de performance, pic client, fausse alerte.
11. Nombre d'alertes **suspendues ou ignorées** → repère les équipes qui ne suivent pas le protocole.
12. % d'anomalies gérées par **automatisation**.

### KPIs à formule
| KPI | Formule | Repères |
|---|---|---|
| **Anomaly Detection Rate** (dépense IA) | Coût total des pics anormaux / dépense IA totale = **Anomaly Cost %** | Vert **< 2 %** ; jaune **2–7 %** ; rouge **> 7 %** (seuils ajustables) |
| **Total Unpredicted Variance of Spend** | Coût effectif total des anomalies détectées − dépense prévue des services concernés | Source : outils de monitoring |
| **Anomaly-Detected Cost Avoidance** | Coût de la dépense imprévue corrigeable (par jour) × **nombre de jours** pendant lesquels l'anomalie aurait continué sans correction | Source : outils de monitoring |
| **MTTD** | Moyenne (moment de détection − moment de début) | Formule générique : la page ne donne pas de formule |

### Exemple chiffré pas à pas
Trois anomalies dans le mois :
| # | Début | Détection | Notification acquittée | Résolution | Surcoût / jour |
|---|---|---|---|---|---|
| A | J1 00:00 | J1 18:00 | J1 20:00 | J2 12:00 | 400 € |
| B | J5 00:00 | J6 06:00 | J6 14:00 | J7 00:00 | 150 € |
| C | J10 00:00 | J10 12:00 | J10 13:00 | J10 18:00 | 1 200 € |

1. Délais de détection : A = 18 h, B = 30 h, C = 12 h → **MTTD = (18 + 30 + 12) / 3 = 20 h**.
2. Délais de notification : A = 2 h, B = 8 h, C = 1 h → moyenne = **3,7 h**.
3. **Cost avoidance** de C (sans correction, elle aurait couru jusqu'à la fin du mois, soit 20 jours de plus — hypothèse) : 1 200 × 20 = **24 000 €** évités.
4. Surcoût réellement subi par C : 18 h ≈ 0,75 jour × 1 200 = **900 €**.
5. Leçon : en Crawl (détection à la facture, plus d'une semaine après), C aurait coûté au moins 7 × 1 200 = **8 400 €** avant toute réaction.

### Exemple : Anomaly Detection Rate (IA)
Dépense IA du mois : **50 000 €** ; pics anormaux cumulés : **2 500 €** → 2 500 / 50 000 = **5 %** → **jaune** (avertissement). À 4 000 € → 8 % → **rouge**.

## Tableaux de comparaison / de décision
| Situation | Réponse framework |
|---|---|
| Alerte suite à un lancement **prévu** | Reconnaître, documenter, **ajuster le coût attendu** ; Engineering aurait dû prévenir |
| Ressource oubliée allumée | **Corriger l'environnement** |
| Seule une alerte budget mensuelle existe | **Crawl** ; viser une détection **quotidienne** |
| Alerte envoyée à l'équipe centrale qui transfère à la main | **Crawl** ; viser le **routage automatique** par métadonnées (Walk) |
| Alertes importantes dans l'outil de ticketing | **Run** |
| Une équipe suspend toutes ses alertes | KPI « alertes suspendues » → non-respect du protocole |
| Beaucoup de faux positifs | Ajuster seuils, intégrer forecast et événements prévus |
| Pas de propriétaire identifiable | Problème d'**Allocation** (tags) à remonter |

| Ne pas confondre | Avec |
|---|---|
| **Alerte budget** (mensuelle, seuil cumulé) | **Détection d'anomalie** (quotidienne, écart à la baseline) |
| **Faux positif** (alerte sans anomalie) | **Faux négatif** (anomalie non détectée) |
| **MTTD** (début → détection) | Délai de notification (détection → acquittement du propriétaire) |
| Anomalie (inattendue) | Dépassement de budget (peut être attendu) |

## Pièges d'examen
- « Toute anomalie doit être corrigée dans l'environnement » → **faux** : on peut **ajuster le coût attendu** ou documenter.
- « Les alertes budgétaires suffisent » → caractéristique **Crawl** ; *timescale* : budget au mois, anomalie au jour.
- « Un lancement prévu ne peut pas déclencher d'alerte » → **faux** : la détection compare au passé.
- « Finance doit prévenir des dépenses prévues » → **non** : c'est **Engineering** ; Finance fixe des seuils de revue et une **réserve** dans les forecasts.
- « Surveiller le total suffit » → **non** : analyser les **sous-catégories** ; un crédit peut masquer un pic.
- « Une anomalie est forcément une hausse » → **généralement** une hausse (*usually higher*), mais la définition parle de dépense **différente** de l'attendu.
- « Post-mortems et ticketing = Walk » → **Run**.
- « Désactiver la détection sur le compte après un faux positif » → **non** : documenter et **ajuster les seuils**.
- « Le MTTD mesure le temps de résolution » → **non** : le temps jusqu'à la **détection**.

## Questions flash
1. Les 3 blocs d'activités d'Anomaly Management ?
<details><summary>Réponse</summary>

**Detect, Enable, Manage.**
</details>

2. Les 3 issues possibles d'une anomalie ?
<details><summary>Réponse</summary>

**Corriger l'environnement**, **ajuster le coût attendu**, ou **reconnaître et documenter**.
</details>

3. Pourquoi une alerte budget mensuelle ne remplace-t-elle pas la détection ?
<details><summary>Réponse</summary>

**Timescale** : les anomalies se détectent au **jour** ; une alerte budget arrive trop tard.
</details>

4. Les 4 niveaux de severity ?
<details><summary>Réponse</summary>

**Low, medium, high, critical.**
</details>

5. Différence entre faux positif et faux négatif ?
<details><summary>Réponse</summary>

Faux positif = alerte **sans** anomalie ; faux négatif = anomalie **non détectée**.
</details>

6. Quelle persona prévient des dépenses prévues ?
<details><summary>Réponse</summary>

**Engineering**.
</details>

7. Rôle de la Finance dans Anomaly Management ?
<details><summary>Réponse</summary>

Seuils en % de revue **budget vs réel** ; **réserve** dans les forecasts.
</details>

8. Détections à 18 h, 30 h et 12 h après le début : MTTD ?
<details><summary>Réponse</summary>

(18 + 30 + 12) / 3 = **20 h**.
</details>

9. Anomaly Detection Rate à 5 % : quelle couleur ?
<details><summary>Réponse</summary>

**Jaune** (2–7 %).
</details>

10. Que révèle le nombre d'alertes suspendues ou ignorées ?
<details><summary>Réponse</summary>

Les équipes qui **ne suivent pas le protocole**.
</details>

## Sources
- https://www.finops.org/framework/capabilities/anomaly-management/ — définition, description (baseline, sous-catégories, métadonnées, lancements prévus, résolutions), Detect / Enable / Manage, entrées / sorties, personas, maturité, 12 mesures de succès, 3 KPIs à formule (Anomaly Detection Rate et seuils, Total Unpredicted Variance, Cost Avoidance)
- https://www.finops.org/assets/terminology/ — anomaly, severity, timescale, historical patterns, false positive / negative
- https://www.finops.org/framework/domains/understand-usage-cost/ — place de la capability dans le domaine
