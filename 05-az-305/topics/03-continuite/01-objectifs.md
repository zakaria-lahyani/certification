# Objectifs de continuité : RPO, RTO, SLA composite — AZ-305

> Fiche détaillée du sujet « Objectifs » de la mind map de [03 — Continuité d'activité](../03-continuite.md). Domaine officiel : **Design business continuity solutions (15–20 %)**, compétence « Recommend a recovery solution for Azure and hybrid workloads that meets recovery objectives ».

## L'essentiel en 5 lignes

- **Principe** : on fixe d'abord, par flux métier, le **RPO** (données perdues tolérées) et le **RTO** (arrêt toléré) ; ces deux durées choisissent la solution.
- **HA ≠ DR ≠ sauvegarde** : la HA absorbe une panne de zone, le DR relance dans une autre région, la sauvegarde ramène avant une erreur.
- **SLA ≠ SLO** : le SLA est le contrat Microsoft, avec crédits ; le SLO est votre cible interne. Un SLA promet rarement un RPO ou un RTO.
- **SLA composite** : en série, on multiplie les SLA ; pour N copies indépendantes, `1 − (1 − SLA)^N`, puis on remultiplie par la série.
- **La région appairée ne protège pas seule** : il faut répliquer soi-même ; FMA, tiers de criticité et exercices de DR valident la conception.

## RPO : la perte de données acceptable

### Définition et lecture d'un énoncé

Le Well-Architected Framework (WAF, pilier Reliability, recommandation RE:04) définit le RPO comme « la durée maximale acceptable de perte de données pendant un incident ». Un RPO de 15 minutes signifie que, après restauration, on accepte de perdre au plus les 15 dernières minutes d'écritures.

Le RPO dépend de la **fréquence** à laquelle une copie récupérable est produite, et du **mode de réplication** :

| Mécanisme | RPO typique | Source de la perte |
|---|---|---|
| Réplication synchrone (zones, Business Critical, cohérence Strong) | 0 | Aucune, l'écriture n'est validée qu'une fois copiée |
| Réplication asynchrone (geo-replication SQL, GRS, Cosmos multi-région) | Secondes à minutes, > 0 | Les écritures pas encore expédiées |
| ASR Azure-to-Azure | Quelques secondes à minutes (points crash-consistent toutes les 5 min) | Données en vol + intervalle entre points |
| Sauvegarde de base (logs SQL) | 5 à 10 minutes environ | Intervalle entre deux sauvegardes de log |
| Sauvegarde VM Enhanced (horaire) | 4 h au mieux | Intervalle de la politique |
| Sauvegarde VM Standard | 24 h | Une sauvegarde par jour |
| Geo-restore SQL ou PostgreSQL | Jusqu'à 1 h (selon la réplication des sauvegardes) | Décalage de copie vers la région appairée |

### Réplication synchrone ou asynchrone

- **Synchrone** : écriture validée sur plusieurs copies avant l'accusé de réception. RPO 0, mais latence ajoutée. Elle se limite donc en pratique à des distances courtes, c'est-à-dire **entre zones d'une même région**.
- **Asynchrone** : écriture validée localement puis expédiée. Pas de pénalité de latence, mais un RPO non nul. C'est le cas **entre régions** (GRS, geo-replication, Cosmos DB multi-région hors Strong).

Conséquence d'examen : « RPO = 0 entre régions » n'est quasiment jamais proposé par une option standard. Les exceptions sont Cosmos DB en cohérence **Strong** multi-région et le **planned failover** (bascule planifiée, qui synchronise avant de basculer).

### RPO et cohérence Cosmos DB

Pour une panne régionale avec une seule région d'écriture, le RPO de Cosmos DB dépend du niveau de cohérence :

| Cohérence | RPO en cas de panne régionale |
|---|---|
| Strong | 0 |
| Bounded staleness | K opérations ou T secondes (en multi-région : au moins 100 000 opérations ou 300 s) |
| Session, Consistent prefix, Eventual | < 15 minutes |

Détails et conception dans [04 — Bases de données](04-bases-de-donnees.md) et [06 — HA](06-ha.md).

## RTO : la durée d'interruption acceptable

### Définition

Le RTO est « la durée maximale pendant laquelle une application peut être indisponible après un incident » (WAF RE:04). Il englobe la **détection**, la **décision** de basculer, la bascule technique, les tâches post-bascule (DNS, chaînes de connexion) et la vérification.

### Notions voisines

- **MTTR** (Mean Time To Recover) : durée moyenne réelle de rétablissement, mesurée. Elle doit rester sous le RTO.
- **MTBF** (Mean Time Between Failures) : durée moyenne entre deux pannes. Le WAF recommande de ne la mesurer que sur les composants que vous contrôlez.
- **SLI** (Service Level Indicator) : la mesure (taux de requêtes réussies, latence p99).
- **SLO** (Service Level Objective) : la cible interne sur un SLI, par exemple 99,9 % de requêtes réussies sur 30 jours.

### RTO publiés par Microsoft

Microsoft publie des valeurs RTO/RPO pour **certains** services seulement, ce qui en fait des cibles d'examen :

| Service et mécanisme | RTO | RPO |
|---|---|---|
| Azure SQL Database zone-redundant (panne de zone) | Généralement < 30 s | 0 |
| Azure SQL failover group / active geo-replication | Généralement < 60 s (bascule) | ≥ 0 (asynchrone) |
| Azure SQL geo-restore | Minutes à heures | Selon la copie géo des sauvegardes |
| ASR Azure-to-Azure (SLA) | 1 h (SLA de RTO ; en pratique, quelques minutes le plus souvent) | Non garanti par le SLA |
| Cosmos DB, per-partition automatic failover (PPAF) | Environ 3 min | Selon cohérence |
| Cosmos DB, service-managed failover | Peut dépasser 1 h | Selon cohérence |

Remarque : le SLA ASR mesure le délai entre le déclenchement de la bascule et la VM démarrée dans la cible. Il **exclut** les actions manuelles et les scripts du recovery plan. Voir [02 — Site Recovery](02-site-recovery.md).

### Ce qui allonge le RTO

- Bascule **gérée par Microsoft** (GRS de stockage, failover groups en mode `automatic`) : Microsoft attend au moins 1 h (grace period) ou déclare la panne régionale avant d'agir. **Ne jamais compter dessus** pour un RTO court.
- Infrastructure **cold** : redéployer le compute dans la région de secours (IaC) prend des dizaines de minutes à des heures.
- Restauration depuis sauvegarde : proportionnelle au volume.
- Mises à jour **DNS** : TTL et caches clients (Traffic Manager bascule plus lentement que Front Door pour cette raison).

## HA, DR et sauvegarde : trois réponses différentes

### Ce que chacun couvre

| Besoin | Menace couverte | Portée | Mécanismes Azure | RPO / RTO typiques |
|---|---|---|---|---|
| **Haute disponibilité (HA)** | Panne de serveur, rack, zone | Dans la région | Availability zones, VMSS Flex, SQL zone-redundant, ZRS | RPO 0, RTO secondes, automatique |
| **Reprise après sinistre (DR)** | Perte d'une région entière | Entre régions | ASR, failover groups, Cosmos multi-région, GZRS, Front Door | RPO secondes à minutes, RTO minutes à heures |
| **Sauvegarde (backup)** | Corruption, suppression, ransomware, erreur humaine | Dans le temps | Azure Backup, PITR, LTR, soft delete, versioning, immutabilité | RPO heures (ou minutes pour les logs), RTO heures |

### Pourquoi la réplication ne remplace pas la sauvegarde

Une réplication, synchrone ou asynchrone, recopie fidèlement une **suppression** ou une **corruption** vers toutes les copies. Seule une copie **dans le temps**, isolée et idéalement immuable, permet de revenir avant l'incident. C'est le piège classique « GRS suffit-il comme sauvegarde ? » : non. Voir [05 — Non structuré](05-non-structure.md).

### Modèles de déploiement multi-région (WAF RE:05 et RE:09)

| Modèle | Région secondaire | RTO | RPO | Coût | Quand le recommander |
|---|---|---|---|---|---|
| **Active-active** à pleine capacité | Sert du trafic, dimensionnée pour la charge totale | Le plus faible (quasi nul, reroutage) | ~0 à minutes (selon la réplication) | Le plus élevé (€€€€) | Mission-critical, latence globale |
| **Active-active** surdimensionné | Chaque région absorbe une part, surcapacité prévue | Très faible | ~0 à minutes | Élevé | Trafic réparti, tolérance d'une région |
| **Active-passive warm standby** | Infrastructure déployée à capacité réduite, puis montée en charge | Minutes, le plus court des modèles actif-passif | Secondes à minutes | Plus cher que cold (€€€) | Business-critical |
| **Pilot light** (terme hors WAF, ≈ warm minimal) | Données répliquées + cœur minimal ; compute éteint ou répliqué par ASR | Dizaines de minutes à 1 h | Minutes | €€ | Business-critical à budget serré |
| **Active-passive cold standby** | Infrastructure absente ou arrêtée, déployée ou démarrée à la bascule | Heures | Heures (dernier backup) | Faible (€) | Business operational |
| **Redéploiement + restauration** | Rien ; IaC + sauvegardes géo-répliquées | Le plus long | Dernière sauvegarde | Le plus faible | Charges peu critiques |

Le WAF distingue aussi le « cold spare » (ressources dimensionnées pour la charge complète mais **arrêtées**) du « warm spare » (ressources démarrées à taille minimale).

### Tiers de criticité

Le WAF RE:09 classe les flux en **mission-critical**, **business-critical** et **business operational**. Chaque tier reçoit son couple RPO/RTO et donc sa solution. Un même système peut avoir un flux de paiement mission-critical et un flux de reporting business operational, chacun avec son niveau de protection.

## SLA composite : calculer pas à pas

### Rappel des repères d'indisponibilité

| Cible | Par semaine | Par mois | Par an |
|---|---|---|---|
| 99 % | 1,68 h | 7,20 h | 3,65 j |
| 99,9 % | 10,1 min | 43,2 min | 8,76 h |
| 99,95 % | 5 min | 21,6 min | 4,38 h |
| 99,99 % | 1,01 min | 4,32 min | 52,56 min |
| 99,999 % | 6 s | 25,9 s | 5,26 min |

Formule : indisponibilité par mois ≈ `(1 − SLA) × 43 200 min` (mois de 30 jours).

### Les trois règles

1. **Série** (tous les composants sont requis pour servir la requête) : `SLA = SLA₁ × SLA₂ × … × SLAₙ`. Le WAF parle de « product distribution ». Le résultat est **inférieur** au plus faible maillon.
2. **Parallèle** (N copies indépendantes, une seule suffit) : `SLA = 1 − (1 − SLA_copie)^N`. On multiplie les **probabilités de panne**, pas les disponibilités.
3. **Assemblage** : calculer d'abord chaque tier redondant (règle 2), puis multiplier en série avec ce qui reste unique (règle 1), en particulier le point d'entrée global.

Hypothèse implicite à l'examen : **pannes indépendantes**. En réalité, deux instances dans la même zone partagent des causes de panne, ce qui rend le calcul optimiste.

### Calcul 1 — chaîne en série

Front Door 99,99 % → App Service 99,95 % → SQL Database 99,99 %.

1. Convertir en décimales : 0,9999 ; 0,9995 ; 0,9999.
2. Multiplier : `0,9999 × 0,9995 = 0,99940005`.
3. `0,99940005 × 0,9999 ≈ 0,99930011`.
4. Résultat : **99,93 %**, soit `0,0007 × 43 200 ≈ 30 min` par mois. C'est moins que le maillon le plus faible (99,95 %).

### Calcul 2 — redondance dans un tier

Load Balancer 99,99 % → VMs 99,9 % chacune → SQL 99,99 %.

- Avec **une** VM : `0,9999 × 0,999 × 0,9999 ≈ 0,99880` → **99,88 %**.
- Avec **deux** VMs indépendantes :
  1. Probabilité de panne d'une VM : `1 − 0,999 = 0,001`.
  2. Panne simultanée des deux : `0,001² = 0,000001`.
  3. Disponibilité du tier : `1 − 0,000001 = 0,999999`.
  4. Série : `0,9999 × 0,999999 × 0,9999 ≈ 0,99980` → **99,98 %**.
- Leçon : le tier VM n'est plus le maillon faible ; le plafond vient désormais du LB et de la base.

### Calcul 3 — multi-région active-active

Chaque région : App Service 99,95 % × SQL 99,99 %. Front Door global à 99,99 %.

1. Une région : `0,9995 × 0,9999 ≈ 0,99940` (panne : 0,00060).
2. Deux régions indépendantes : `1 − 0,00060² = 1 − 0,00000036 = 0,99999964`.
3. Série avec Front Door : `0,99999964 × 0,9999 ≈ 0,99990` → **≈ 99,99 %**.
4. Leçon : le point d'entrée global plafonne le résultat. Doubler les régions ne dépasse jamais le SLA de Front Door.

### Calcul 4 — question type de l'examen blanc (99,989 %)

App Service 99,95 % dans deux régions actives, Front Door 99,99 %, Cosmos DB en multi-region writes 99,999 %.

1. Tier web redondant : `1 − (1 − 0,9995)² = 1 − 0,00000025 = 0,99999975`.
2. Série : `0,9999 × 0,99999975 × 0,99999`.
3. `0,9999 × 0,99999975 ≈ 0,99989998` ; `× 0,99999 ≈ 0,99989`.
4. Résultat : **99,989 %**. Ce résultat suppose Cosmos DB en **multi-region writes** (99,999 % en lecture et en écriture). Avec une seule région d'écriture (99,99 % en écriture) ou une seule région (99,99 %), on tomberait à ≈ 99,98 %.

### Calcul 5 — étude de cas Fabrikam Freight

Étude de cas complète dans [l'exercice d'architecture](../03-continuite.md#exercice-darchitecture).

Front Door 99,99 % × Load Balancer Standard 99,99 % × VMs sur ≥ 2 zones 99,99 % × SQL Business Critical zone-redundant 99,995 % × Cosmos DB en **écriture** 99,995 % (multi-région à une seule région d'écriture, avec zones ; le 99,999 % ne vaut que pour la lecture).

1. `0,9999³ ≈ 0,99970003`.
2. `× 0,99995 ≈ 0,99965004`.
3. `× 0,99995 ≈ 0,99960006` → **99,96 %**, soit `0,0004 × 43 200 ≈ 17 min` par mois.
4. Objectif métier 99,95 % : **atteint**.

Rappel des SLA Cosmos DB : 1 région 99,99 % (lecture et écriture) ; 1 région + zones 99,995 % ; multi-région à une région d'écriture 99,999 % en lecture et 99,99 % en écriture (99,995 % avec zones) ; multi-region writes 99,999 % en lecture et en écriture.

### Le SLA composite selon le WAF

L'exemple Contoso du WAF va plus loin :
- il **ajuste à la baisse** les SLA publiés pour refléter ce qui est réellement couvert (Front Door 99,99 % ramené à 99,98 %, SQL Managed Instance 99,99 % ramené à 99,80 %) ;
- il ajoute la mise en réseau (Private Link) ;
- il fixe un SLO global de 99,45 % (environ 4 h par mois) et un SLA client de 99,90 %.

Leçon de conception : le SLO interne se dérive du composite, avec une marge, et un SLA publié ne couvre souvent qu'un sous-ensemble de l'offre. Par exemple, le 99,99 % de Front Door ne vaut que pour certaines requêtes GET répondant à des critères précis.

## Régions, appairage et analyse de défaillance

### Paires de régions

- **Avantages** réels : séquence de reprise priorisée en cas de panne étendue, mises à jour de plateforme **séquentielles** (jamais les deux régions en même temps), résidence des données dans la même géographie.
- **Limite** : « déployer dans une région appairée ne rend pas automatiquement les ressources plus résilientes ». Il faut configurer la réplication soi-même.
- **Services qui dépendent de la paire** : GRS/GZRS du stockage, geo-restore SQL et PostgreSQL (geo-redundant backup), Cross Region Restore d'Azure Backup, backups périodiques Cosmos DB.
- **Paires asymétriques** : Brazil South → South Central US, West US 3 → East US, West India → South India, India South Central → Central India.
- **Régions non appairées** (exemples) : Italy North, Poland Central, Spain Central, Mexico Central, Israel Central, Qatar Central, Austria East, Belgium Central, Denmark East, Chile Central, Indonesia Central, Malaysia West, New Zealand North. On y choisit librement une région de secours, et les mécanismes liés à l'appairage (GRS, geo-restore vers la région appairée) ne s'appliquent pas.
- **Régions à accès restreint** (Germany North, Norway West, Switzerland West, France South…) : elles servent de cibles de DR pour des clients locaux et nécessitent une demande d'accès.

### FMA : analyse des modes de défaillance (WAF RE:03)

1. **Décomposer** la charge en flux et composants.
2. **Identifier les dépendances** internes et externes, **fortes** (le flux échoue) ou **faibles** (mode dégradé possible).
3. Pour chaque point de défaillance : mode de défaillance, **blast radius** (rayon d'impact), probabilité, **mitigation** (résilience ou mode dégradé), **détection**.

Modes de défaillance à considérer : panne régionale, panne de zone, panne d'un service, DDoS, erreur de configuration, erreur d'opérateur, maintenance planifiée, surcharge d'un composant.

### Exercices de DR (WAF RE:09)

- **Tabletop** (exercice sur table), **dry run** en non-production, **exercice en production** : seul ce dernier vérifie réellement le RTO et le RPO.
- Revoir le plan de DR au moins tous les **six mois** ; tester un recovery plan ASR au moins chaque trimestre.
- Restaurer les **bases avant les applications** ; traiter le **failback** (retour) comme une procédure distincte, testée elle aussi.
- Stocker les artefacts de DR (IaC, runbooks, secrets) là où ils restent accessibles pendant la panne.
- Définir des **critères d'activation** du DR et un protocole de communication (war room).

## Tableaux de comparaison / de décision

### Exigence → solution

| Exigence de l'énoncé | Solution à recommander |
|---|---|
| RPO 0 et RTO secondes en cas de perte d'un datacenter | Availability zones (SQL zone-redundant, ZRS, VMSS Flex multi-zones) |
| VMs IaaS, RTO de l'ordre de l'heure, autre région | Azure Site Recovery Azure-to-Azure + recovery plan |
| VMs on-premises VMware vers Azure, DR | ASR avec appliance de réplication modernisée |
| Base Azure SQL, RTO < 1 min, endpoint inchangé après bascule | Failover group (listener) |
| Base Azure SQL, DR peu coûteux, RTO de quelques heures acceptable | Geo-restore (sauvegardes GRS) |
| Restaurer une base à un instant précis des 35 derniers jours | PITR |
| Conserver des sauvegardes 7 à 10 ans (conformité) | LTR Azure SQL / politique de rétention Azure Backup |
| Cosmos DB, restauration à la seconde après suppression accidentelle | Continuous backup (7, 30 ou 35 jours) |
| Blobs : revenir en arrière après suppression ou écrasement | Soft delete + versioning (+ PITR blob) |
| Sauvegardes protégées contre un administrateur malveillant | Immutable vault verrouillé + MUA (Resource Guard) |
| RPO de 4 h sur des VMs | Politique Enhanced d'Azure Backup (horaire) |
| Lecture continue même si la région primaire tombe | RA-GRS / RA-GZRS |

### HA, DR, sauvegarde : quelle question pose l'énoncé ?

| Mot-clé de l'énoncé | Catégorie | Piste |
|---|---|---|
| « perte d'un datacenter », « zone » | HA | Zones |
| « perte d'une région », « catastrophe régionale » | DR | Réplication interrégionale |
| « suppression accidentelle », « ransomware », « corruption » | Sauvegarde | Copie dans le temps, immuable |
| « conserver 7 ans », « audit » | Rétention | LTR, archivage, WORM |
| « coût minimal » + RTO en heures | DR économique | Geo-restore, cold standby |

## Pièges d'examen

- Multiplier les **disponibilités** de copies redondantes : faux. On multiplie leurs **probabilités de panne**, puis on fait `1 − produit`.
- Oublier les composants qui restent en **série** (Front Door, base unique) après avoir calculé un tier redondant.
- Croire qu'un composite peut dépasser le SLA du point d'entrée global : impossible.
- Confondre RPO et RTO : « combien de données perdues » = RPO ; « combien de temps à l'arrêt » = RTO.
- Penser que GRS ou une réplique géo est une sauvegarde : une suppression est répliquée.
- Compter sur la bascule gérée par Microsoft (GRS, mode `automatic` des failover groups) pour un RTO court : elle n'intervient qu'après une déclaration de panne ou un délai de grâce d'au moins 1 h.
- Croire qu'une région appairée réplique automatiquement vos ressources : non, sauf services géo-redondants configurés.
- Donner un RPO de 0 à une réplication asynchrone interrégionale : seule une synchronisation (zones, Strong, planned failover) donne 0.
- Prendre le SLA d'un service pour un RTO : un SLA mesure la disponibilité mensuelle et ouvre droit à des crédits, il ne promet pas une durée de reprise (sauf ASR et SQL, qui publient des chiffres).

## Questions flash

1. Une application tolère de perdre 10 minutes de transactions et doit redémarrer en moins d'une heure. Quel est le RPO et quel est le RTO ?
<details><summary>Réponse</summary>

RPO = 10 minutes (perte de données), RTO = 1 heure (durée d'interruption).
</details>

2. Front Door 99,99 %, App Service 99,95 %, SQL 99,99 % en série : SLA composite ?
<details><summary>Réponse</summary>

`0,9999 × 0,9995 × 0,9999 ≈ 0,9993` → 99,93 %, environ 30 minutes par mois.
</details>

3. Deux VMs indépendantes à 99,9 % derrière un load balancer : disponibilité du tier VM ?
<details><summary>Réponse</summary>

`1 − 0,001² = 0,999999` → 99,9999 %. Il faut ensuite multiplier par le LB et la base, qui restent en série.
</details>

4. Pourquoi le SLA composite d'une architecture active-active derrière Front Door ne peut-il pas dépasser 99,99 % ?
<details><summary>Réponse</summary>

Front Door est en série et unique : le composite est toujours inférieur ou égal à son SLA (99,99 %).
</details>

5. Quelle est l'indisponibilité mensuelle correspondant à 99,95 % ?
<details><summary>Réponse</summary>

Environ 21,6 minutes (`0,0005 × 43 200`).
</details>

6. Un compte GRS protège-t-il contre la suppression accidentelle d'un blob ?
<details><summary>Réponse</summary>

Non. La suppression est répliquée vers la région secondaire. Il faut soft delete, versioning ou une sauvegarde (Azure Backup vaulted).
</details>

7. Quelle différence entre warm standby et cold standby ?
<details><summary>Réponse</summary>

Warm : infrastructure déployée et démarrée à capacité réduite, RTO court et coût plus élevé. Cold : infrastructure absente ou arrêtée, déployée ou démarrée lors de la bascule, RTO long et coût faible.
</details>

8. Quel type d'exercice de DR est le seul à valider réellement le RTO et le RPO ?
<details><summary>Réponse</summary>

L'exercice en production. Le tabletop et le dry run en non-production valident la procédure, pas les objectifs réels.
</details>

9. Déployer dans Italy North (non appairée) : quelle conséquence pour la DR ?
<details><summary>Réponse</summary>

Pas de région appairée : les mécanismes liés à la paire (GRS, geo-restore vers la région appairée) ne s'appliquent pas, et on choisit soi-même une région de secours, en répliquant au niveau applicatif ou du service.
</details>

10. App Service à 99,95 % dans deux régions, Front Door 99,99 %, Cosmos DB multi-region writes 99,999 % : SLA composite ?
<details><summary>Réponse</summary>

`(1 − 0,0005²) × 0,9999 × 0,99999 ≈ 0,99989` → 99,989 %.
</details>

## Sources

- https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/az-305 — compétences du domaine « Design business continuity solutions » (15–20 %)
- https://learn.microsoft.com/en-us/azure/well-architected/reliability/metrics — définitions RPO, RTO, SLO, SLA, MTTR, MTBF ; table d'indisponibilité ; SLO composite et exemple Contoso
- https://learn.microsoft.com/en-us/azure/well-architected/reliability/disaster-recovery — warm et cold standby, tiers de criticité, exercices de DR, failback
- https://learn.microsoft.com/en-us/azure/well-architected/reliability/failure-mode-analysis — démarche FMA, dépendances fortes et faibles, blast radius
- https://learn.microsoft.com/en-us/azure/well-architected/reliability/redundancy — active-active, warm spare, cold spare, deployment stamps
- https://learn.microsoft.com/en-us/azure/reliability/regions-paired — avantages et limites des paires, paires asymétriques, régions non appairées et restreintes
- https://learn.microsoft.com/en-us/azure/azure-sql/database/business-continuity-high-availability-disaster-recover-hadr-overview — RTO/RPO publiés pour Azure SQL Database
- https://learn.microsoft.com/en-us/azure/reliability/reliability-cosmos-db-nosql — RPO selon la cohérence, PPAF, service-managed failover
- https://learn.microsoft.com/en-us/azure/reliability/reliability-site-recovery — SLA ASR (périmètre de la bascule, exclusions)
- https://learn.microsoft.com/en-us/azure/site-recovery/azure-to-azure-common-questions — « Site Recovery has an RTO SLA of one hour »
