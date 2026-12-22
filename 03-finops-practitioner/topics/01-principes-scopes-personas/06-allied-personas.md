# Allied Personas — FinOps Certified Practitioner
> Fiche détaillée du sujet « Allied Personas » de la mind map de [01 — Définition, principes, scopes et personas](../01-principes-scopes-personas.md). Domaine officiel : **Personas** (programme du [README](../../README.md) ; l'examen blanc l'estime à environ 6 questions sur 50 sous « Personas et collaboration », car la FinOps Foundation ne publie pas de pondération officielle).

## L'essentiel en 5 lignes
- Principe : les allied personas viennent de disciplines **voisines**, *"not directly involved"* dans le FinOps ; elles n'existent que si l'organisation les a.
- Les 5 : **ITAM, ITFM, ITSM, Security, Sustainability** (« 3 IT + 2 S ») ; *"Allied Personas support a FinOps practice."*
- La capability **Intersecting Disciplines** organise la coordination avec elles, **sans prescrire** comment pratiquer ces disciplines.
- Rôles : ITAM, licences ; ITFM, catégoriser la dépense IT ; ITSM, SLA contre coût ; Security, anomalies et IAM ; Sustainability, environnement.
- Framework 2026 : disciplines *"allied, adjacent, and increasingly converged"* avec le FinOps ; but commun : une vision unifiée du **TCO et du ROI**.

## Généralités

### Texte officiel
*"Organizations may also have roles that are not directly involved in the practice of FinOps. These Allied Personas work within traditional or emerging disciplines – including Sustainability, ITAM, ITFM/TBM, Security, and ITSM/ITIL – and may need to coordinate with FinOps Practitioners. Their roles align with the 'Intersecting Disciplines' Framework Capability which outlines where their activities intersect with FinOps."*

### Core vs Allied

| | Core Personas | Allied Personas |
|---|---|---|
| Formule officielle | *"always be involved in the practice of FinOps"* · *"always engaged"* | *"not directly involved in the practice of FinOps"* · *"support a FinOps practice"* |
| Nombre | 6 | 5 |
| Existence | Toujours présentes | Seulement si la discipline existe (*"when they exist"*) |
| Capability d'ancrage | Toutes | **Intersecting Disciplines** |

- Plusieurs pages précisent ***"when they exist"*** (ITAM, Sustainability) ou ***"when it operates separately from Finance"*** (ITFM) : ces équipes n'existent pas partout.
- Framework 2024 : création du regroupement Core / Allied ; la liste 2024 cite **Sustainability, ITAM, Security, ITFM / TBM, ITSM / ITIL**.
- Framework 2026 : ces disciplines sont *"allied, adjacent, and increasingly converged"* avec le FinOps ; le but commun est une vision unifiée du **TCO et du ROI**.

## ITAM, ITFM et ITSM

### ITAM (IT Asset Management)
- Texte officiel : *"IT Asset Management teams, when they exist, collaborate with FinOps, Finance, and Procurement to achieve efficiency, transparency, and value in managing IT assets, ensure compliance in IT asset contracts, and balance purchase decisions in ways that support strategic business objectives."*
- Partenaires cités : **FinOps, Finance, Procurement**.
- Responsabilités qui croisent le FinOps :
  - **Asset Discovery and Inventory** ;
  - **Asset Auditing and Compliance** ;
  - **License Management** ;
  - Cost Analysis and Optimization ;
  - Documentation and Reporting ;
  - Stakeholder Collaboration.
- Proche : **SAM** (*Software Asset Management*). La capability Intersecting Disciplines décrit ITAM/SAM comme *"managing contractual value and risk over the lifecycle of software and hardware assets"*.
- Exemple officiel (maturité Walk) : FinOps consulte les équipes **SAM** avant de proposer un modèle **BYOL** (*Bring Your Own License*), à cause de l'impact sur les engagements contractuels avec les éditeurs.
- *What is FinOps?* range le FinOps dans la **Technology Value Management** aux côtés de l'**ITAM**.

### ITFM (IT Financial Management)
- Texte officiel : *"IT Financial Management, when it operates separately from Finance, is responsible for collaborating with FinOps to collect, categorize, and report upon, and provide transparency into IT spending, ensuring that technology spending is clearly recorded, aligned with business priorities, cost-effective, and mapped to measurable value."*
- Aussi appelée **ITFM / TBM** (*Technology Business Management*).
- Responsabilités qui croisent le FinOps : Budgeting and Forecasting Support · Cost Accounting & Optimization · Financial Analysis · **Investment Prioritization** · Financial Reporting · Continuous Process Improvements · Documentation and Reporting · Stakeholder Collaboration.
- Intersecting Disciplines : ITFM fait la ***"reflective IT cost categorization"*** ; Framework 2026 : elle se concentre sur les structures financières qui expliquent comment l'investissement technologique est rapporté et refacturé **au grand livre** (*general ledger*).
- **Quand Finance fait l'ITFM** : s'il n'y a pas de fonction ITFM séparée rapportant au CIO, *"the ITFM role will be filled by the Finance Persona"*. Les professionnels ITFM s'occupent déjà de collecter et catégoriser les coûts IT pour la comptabilité et les analyses **TCO / ROI**.

### Exemple chiffré : TCO d'une application (vision ITFM + FinOps)
Une application est en partie en cloud, en partie sous licence, avec du support humain. Coûts annuels :

| Poste | Source de la donnée | Montant |
|---|---|---|
| Cloud (compute, stockage) | FinOps (facturation cloud) | 240 000 $ |
| Licences de base de données | ITAM / SAM | 90 000 $ |
| Outil SaaS de monitoring | FinOps / Procurement | 30 000 $ |
| 1 ETP d'exploitation | ITFM / Finance | 120 000 $ |
| **TCO** | | **480 000 $** |

1. Le cloud ne représente que 240 000 / 480 000 = **50 %** du TCO.
2. Si l'application traite 4 000 000 de commandes par an : TCO par commande = 480 000 / 4 000 000 = **0,12 $** ; coût cloud seul = 0,06 $.
3. Lecture : sans les données ITAM et ITFM, le coût unitaire serait **sous-estimé de moitié**. D'où l'objectif *Run* d'un **référentiel commun** pour calculer TCO et ROI.

(Exemple illustratif.)

### ITSM / ITIL (IT Service Management)
- Texte officiel : *"IT Service Management collaborates with FinOps to standardize and streamline IT service operations, improve service quality and reliability, and ensure that technology services meet agreed-upon service levels and performance targets are balanced against cost management priorities."*
- Idée clé : **niveaux de service (SLA) et performance** équilibrés avec le **coût**.
- Responsabilités qui croisent le FinOps : Service Design and Architecture · Service Operation & Improvement · **Service Level Monitoring & Management** · **Change Management** · Cost Analysis and Optimization · Documentation and Reporting · Stakeholder Collaboration.
- Intersecting Disciplines : ITSM gère la livraison des services IT et a la responsabilité opérationnelle de certains systèmes.

## Security : anomalies et IAM

### Texte officiel
*"IT Security collaborates with FinOps to leverage insights to partner on transparency of usage in both operational and security domains, to optimize security spending, to improve IT Security financial governance, and to strengthen the organization's overall cloud security posture."*

### Responsabilités qui croisent le FinOps
- **Monitoring and Anomaly Response** ;
- **Anomaly Investigation and Analysis** ;
- Policy and Compliance ;
- **Identity and Access Management** ;
- Documentation and Reporting ;
- Stakeholder Collaboration.

### Pourquoi FinOps et Security se parlent
- Une **anomalie de coût** peut révéler un incident de sécurité : compte compromis, minage de cryptomonnaie, ressource lancée hors politique.
- Inversement, la sécurité a un coût (outils, journaux, posture) que le FinOps aide à optimiser.
- KPI cité par Intersecting Disciplines : **Security and Risk Management** (politiques et alertes ; exemple : *Cyber Asset Attack Surface Management*, CAASM).
- Dans le processus d'anomalie, Engineering (propriétaire de l'environnement) investigue ; FinOps détecte ; **Security** intervient en cas de suspicion de compromission. Voir [Anomaly Management](../03-understand-usage-cost/06-anomaly-management.md).

## Sustainability : impact environnemental

### Texte officiel
*"Sustainability teams, when they exist, collaborate with FinOps to ensure the use of technology is well understood in order to support organization efforts to optimize for environmental impact, drive accountability, and accelerate progress towards broader sustainability goals."*

### Responsabilités qui croisent le FinOps
- **Optimization for Sustainable Initiatives** ;
- **Waste Reduction Focus** ;
- Policy and Compliance ;
- Efficiency and Optimization Analysis ;
- Documentation and Reporting ;
- Stakeholder Collaboration.

### À distinguer
- **Sustainability (allied persona)** = une équipe qui existe ou non dans l'organisation.
- **Sustainability (capability)** = une capability du domaine *Optimize Usage & Cost*, renommée en 2026 (ex-*Cloud Sustainability*), qui couvre toutes les catégories (on-premises, SaaS, colocation, poste de travail) et distingue carbone **intrinsèque** (*embodied*) et **opérationnel**. Voir [Sustainability](../05-optimize-usage-cost/05-sustainability.md).
- Gaspillage et carbone vont souvent ensemble : supprimer une ressource inutilisée réduit le coût **et** les émissions. Le PUE du data center relie aussi énergie et coût ([04 — Technology Categories](04-technology-categories.md)).

## La capability Intersecting Disciplines

### Définition et intention
- *"Coordinating FinOps activities with other interconnected disciplines or Allied Personas (such as, ITAM, ITFM, Sustainability, Security)…"*
- L'intention ***n'est pas*** de définir comment le FinOps doit pratiquer ces disciplines, ni d'encourager à les adopter : c'est de **préparer le FinOps à travailler avec celles qui existent**.
- Exemple : dans certaines organisations, l'équipe FinOps fait elle-même le **SAM**, ou il n'existe pas d'ITFM hors de la Finance.

### Disciplines citées (au-delà des 5 allied personas)

| Discipline | Rôle cité |
|---|---|
| ITFM | Catégorisation réfléchie des coûts IT |
| ITAM / SAM | Valeur contractuelle et risque sur le cycle de vie des actifs |
| ITSM | Livraison des services IT |
| IT Security | Posture de sécurité interne et externe |
| **Enterprise Architecture** | Standards et stratégie technologique |
| **Platform Engineering** | Parties clés de l'infrastructure |
| **DevOps / SRE** | Implémentation, livraison, exploitation transverses |
| **Portfolio Management** | Regroupement des applications en portefeuilles |

### Deux blocs d'activités
- **Collaborate with appropriate Allied Personas** : compréhension commune des objectifs, objectifs alignés, responsabilités définies, confirmation avec Leadership.
- **Information and Data Coordination** : données, ressources et **terminologie partagées (ex. FOCUS)** ; métadonnées, accès, format d'échange, cadence de rafraîchissement ; workflows de décision communs.

### Maturité de la relation

| Niveau | Signes officiels |
|---|---|
| **Crawl** | Structures de reporting séparées ; chacun connaît l'autre mais garde sa propre compréhension ; coordination seulement quand nécessaire ; propriété des renouvellements et sorties indéfinie jusqu'à l'échéance |
| **Walk** | Même structure de reporting ; vue partagée de l'usage et du coût ; allied personas consultées régulièrement (ex. SAM avant un BYOL) ; renouvellement, sortie et responsabilité de consommation assignés **à la signature** |
| **Run** | Équipes intégrées ou dans une même organisation ; **référentiel commun** coût / usage / contexte pour TCO et ROI ; outils communs ; renouvellements surveillés en continu |

- Nouveauté : le **Shift Left** appliqué aux contrats (qui possède le renouvellement, la sortie et la responsabilité de consommation, défini dès la signature).

### Mesures de succès et KPIs
- Universels : **Consistent Reporting** (mêmes sources, résultats cohérents) ; **Coordinated Policy and Governance** (on se consulte avant de changer une politique).
- Exemples : **License Compliance**, **License Optimization**, Security and Risk Management ; % de licences disponibles par catégorie ; **Tag Compliance** ; % de coûts associés à des ressources non allouées ou non taguées.

### Exemple chiffré : un KPI partagé
Sur 1 000 000 $ de dépense cloud du mois, 120 000 $ proviennent de ressources sans tag conforme.
1. % of Costs Associated with Untagged Resources = 120 000 / 1 000 000 × 100 = **12 %**.
2. Tag compliance (en coût) = 100 − 12 = **88 %**.
3. Ce chiffre sert à FinOps (allocation), à ITAM (inventaire) et à Security (ressources hors politique) : d'où l'intérêt d'une **source unique**.

## Tableaux de comparaison / de décision

### Quelle allied persona solliciter ?

| Situation | Allied persona |
|---|---|
| Inventaire des licences avant un renouvellement, audit de conformité | **ITAM** (avec SAM) |
| Passage en BYOL dans le cloud | **ITAM / SAM** |
| Catégoriser la dépense IT pour le grand livre, TCO, ROI | **ITFM** |
| Arbitrer un SLA 99,99 % contre son coût | **ITSM** |
| Pic de coût suspect dans un compte peu utilisé | **Security** |
| Politique IAM et garde-fous | **Security** |
| Rapport d'émissions carbone, réduction du gaspillage | **Sustainability** |

### Allied ou core ?

| Rôle | Statut |
|---|---|
| Procurement, Product, Finance, Engineering, Leadership, FinOps Practitioner | **Core** |
| ITAM, ITFM, ITSM, Security, Sustainability | **Allied** |
| Enterprise Architecture, Platform Engineering, DevOps/SRE, Portfolio Management | Disciplines citées par Intersecting Disciplines, **pas** des allied personas de la page d'accueil |

## Pièges d'examen
- « Security, ITAM ou ITFM sont des core personas » : faux, ce sont des **allied**.
- « Les allied personas doivent exister partout » : faux, *"when they exist"* ; le FinOps n'encourage pas à les créer.
- « La capability Intersecting Disciplines dit comment faire l'ITAM » : faux ; elle organise la **coordination**.
- « ITFM et Finance sont toujours séparées » : faux ; sans ITFM séparée, **Finance** assure ce rôle.
- Confondre ITSM (niveaux de service) et ITAM (actifs et licences).
- Confondre l'allied persona **Sustainability** et la capability **Sustainability**.
- « Enterprise Architecture est une allied persona » : non, c'est une discipline citée par la capability, absente de la liste des 5.
- Choisir Procurement pour un **audit de licences** : le partenaire naturel est **ITAM** ; Procurement gère le contrat.

## Questions flash
1. Citez les 5 allied personas.
<details><summary>Réponse</summary>

**ITAM, ITFM, ITSM, Security, Sustainability**.
</details>

2. Quelle capability encadre la relation avec les allied personas ?
<details><summary>Réponse</summary>

**Intersecting Disciplines** (domaine *Manage the FinOps Practice*).
</details>

3. Avec quelles personas ITAM collabore-t-elle d'après sa définition ?
<details><summary>Réponse</summary>

**FinOps, Finance et Procurement**.
</details>

4. Quand ITFM est-elle une persona distincte ?
<details><summary>Réponse</summary>

*"When it operates separately from Finance"* ; sinon, Finance tient le rôle ITFM.
</details>

5. Quelles responsabilités de Security croisent le FinOps ?
<details><summary>Réponse</summary>

Monitoring and Anomaly Response, Anomaly Investigation and Analysis, Policy and Compliance, Identity and Access Management, Documentation and Reporting, Stakeholder Collaboration.
</details>

6. Que met en balance ITSM ?
<details><summary>Réponse</summary>

Les **niveaux de service et objectifs de performance** contre les priorités de **gestion des coûts**.
</details>

7. Exemple officiel de consultation d'une allied persona au niveau Walk ?
<details><summary>Réponse</summary>

Consulter **SAM** avant de proposer un modèle **BYOL**.
</details>

8. Que caractérise le niveau Run d'Intersecting Disciplines ?
<details><summary>Réponse</summary>

Équipes intégrées, **référentiel commun** coût / usage / contexte pour TCO et ROI, outils communs.
</details>

9. 120 000 $ non tagués sur 1 000 000 $ : % de coûts non tagués ?
<details><summary>Réponse</summary>

**12 %** (tag compliance en coût : 88 %).
</details>

10. Que signifient ITFM / TBM ?
<details><summary>Réponse</summary>

**IT Financial Management / Technology Business Management**.
</details>

## Points non confirmés
- Statut des allied personas avant 2024 : une source secondaire (Microsoft Tech Community) dit que **ITSM, ITFM et Security** ont été ajoutées en 2024, ce qui laisse entendre qu'ITAM et Sustainability existaient déjà. La page officielle *2024 FinOps Framework* ne le dit pas en texte (le détail est dans une image). Hors examen : retenir seulement la liste actuelle des 5.

## Sources
- https://www.finops.org/framework/personas/ — définition des allied personas et texte de chacune (ITAM, ITFM, Sustainability, ITSM/ITIL, Security) avec leurs responsabilités
- https://www.finops.org/framework/ — *"Allied Personas support a FinOps practice"*, liste des 5
- https://www.finops.org/framework/capabilities/intersecting-disciplines/ — définition, disciplines citées, activités, maturité Crawl/Walk/Run, KPIs, exemple BYOL/SAM
- https://www.finops.org/framework/persona/finance/ — Finance assure l'ITFM en l'absence de fonction séparée
- https://www.finops.org/insights/2024-finops-framework/ — regroupement Core / Allied, liste ITFM/TBM et ITSM/ITIL
- https://www.finops.org/insights/2026-finops-framework/ — convergence des disciplines, ITFM et grand livre, TCO/ROI, capability Sustainability renommée
- https://www.finops.org/introduction/what-is-finops/ — Technology Value Management avec ITAM
- https://techcommunity.microsoft.com/discussions/finops/key-2024-changes-to-the-finops-framework/4093916 — ajout d'ITSM, ITFM et Security en 2024 (source secondaire)
- Contenu FinOps Foundation sous licence CC BY 4.0, cité et paraphrasé.
