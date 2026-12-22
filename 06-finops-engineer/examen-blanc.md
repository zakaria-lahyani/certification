# Examen blanc — FinOps Certified Engineer
> 50 questions · 60 minutes · conditions réelles. Barre de réussite : 75 % (38/50). Visé : ≥ 85 %.
> Répartition estimée sur les thèmes officiels du cours (les pondérations officielles ne sont pas publiées en accès libre) : Cloud Journey & rappel du Framework 4 · Data & FOCUS 9 · The Iron Triangle 4 · Optimizations, usage 8 · Optimizations, rate 7 · Sustainability 4 · Partnerships 3 · Automation 6 · Data-Driven Decision Making 5.
> Questions neutres vis-à-vis des fournisseurs, comme le vrai examen. Questions en anglais ; corrigé et explications en français. Réponses vérifiées sur le FinOps Framework (finops.org, CC BY 4.0) et la spécification FOCUS v1.5 (focus.finops.org), consultés en décembre 2026.
> Questions de calcul : Q3, 10, 11, 16, 20, 23, 24, 28, 49. Questions « Choose two » : Q34, 38, 45, 50 (tout ou rien : 1 point seulement si les deux lettres sont justes).
> Reporter le score par thème dans [suivi.md](suivi.md).

## Questions

### Q1
After migrating from its own data centers to a public cloud, a company's finance team complains that technology spend has become much harder to predict. Which change best explains this from an engineering perspective?
- A. Cloud providers bill only once per year, in arrears, which delays visibility on spend.
- B. Spending decisions moved from periodic, centrally approved hardware purchases to engineers provisioning resources on demand, making spend variable and distributed.
- C. Cloud resources cannot be tagged, so costs can no longer be attributed to teams.
- D. Cloud pricing is fixed by contract, so changes in usage no longer have any effect on the bill.

### Q2
A data engineer loads a FOCUS dataset and needs the total that should reconcile with the amounts invoiced by the provider for the billing period. Which column should be summed?
- A. EffectiveCost
- B. ListCost
- C. BilledCost
- D. ContractedCost

### Q3
A virtual machine with 16 vCPU and 64 GiB of memory shows, over the last 30 days, a p95 CPU utilization of 30% and a p95 memory usage of 20 GiB. The team's guardrails state that after rightsizing, p95 CPU must stay at or below 70% and p95 memory at or below 80% of the new size. Which is the smallest compliant size?
- A. 4 vCPU / 16 GiB
- B. 8 vCPU / 32 GiB
- C. 8 vCPU / 16 GiB
- D. 16 vCPU / 32 GiB

### Q4
A platform team plans to buy a 3-year commitment discount covering its entire current VM fleet. Monitoring shows that 40% of these VMs are oversized, and a rightsizing project starts next month. What is the best recommendation?
- A. Rightsize first, then commit on the resulting stable baseline; meanwhile, a partial commitment on usage that will clearly remain is acceptable.
- B. Buy the commitment now for 100% of current usage, since the discount will compensate for the oversizing over the term.
- C. Cancel the rightsizing project, since the commitment discount will make the oversized VMs cheap enough to keep.
- D. Avoid commitment discounts entirely, because cloud usage will always change and commitments are therefore never worth it.

### Q5
In FinOps for engineers, the "Iron Triangle" describes the trade-offs between which three dimensions?
- A. Inform, Optimize, and Operate
- B. Engineering, Finance, and Leadership
- C. Coverage, utilization, and effective savings rate
- D. Cost, speed, and quality

### Q6
An engineer builds an amortized showback report from a FOCUS dataset by summing EffectiveCost over all rows of the month. The rows include one with ChargeCategory = "Purchase" for a 1-year, all-upfront commitment discount bought that month to cover eligible compute usage. What is the result?
- A. No double counting: the Purchase row has an EffectiveCost of 0, and the recognized portion of the upfront fee appears in the EffectiveCost of the covered usage rows.
- B. The upfront fee is counted twice, once on the Purchase row and once spread over the usage rows, so the Purchase row must be filtered out manually.
- C. The full upfront fee is attributed to the month of purchase, because EffectiveCost always equals BilledCost.
- D. The upfront fee disappears from the dataset, because commitment purchases appear only on the invoice and never in FOCUS data.

### Q7
A FinOps engineer spends about six hours every week exporting cost data, finding resources that lack the mandatory owner tag, and emailing their probable owners. What should be automated first?
- A. Automatic purchase of every commitment discount recommended by the provider's native tool
- B. A scheduled job that detects untagged resources from cost and inventory data and notifies the owning team (or a default channel) with the list and the tagging rule
- C. Immediate automatic deletion of every untagged resource, including production resources
- D. A machine-learning model that forecasts next year's cloud budget

### Q8
According to the FinOps Framework, which resources are the biggest targets for workload management (running resources only when needed), ideally with a scheduled start/stop defined when they are launched?
- A. Production databases with strict availability SLOs
- B. Commitment discounts with low utilization
- C. Pre-production resources (development, test, staging)
- D. Data archived for regulatory retention

### Q9
A team is looking for an action that reduces both its cloud bill and its estimated carbon emissions. Which action is most directly aligned with both goals?
- A. Buying a 3-year commitment discount on the current, unoptimized fleet
- B. Moving all workloads to the cheapest region, regardless of its energy mix
- C. Negotiating a larger enterprise discount with the provider
- D. Removing idle resources and rightsizing over-provisioned ones

### Q10
Last month, an organization's compute usage represented $120,000 at on-demand-equivalent rates. $20,000 of it was for services not eligible for any commitment discount. Of the $100,000 of eligible usage, $70,000 was covered by commitment discounts. What is the commitment discount coverage?
- A. 58%
- B. 30%
- C. 70%
- D. 83%

### Q11
A data platform cost $45,000 in March to process 1,500 TB of data. In April it cost $54,000 to process 2,000 TB. What happened to the cost per TB processed, and how should it be interpreted?
- A. It rose by 20% (from $30 to $36 per TB): efficiency got worse.
- B. It fell by 10% (from $30 to $27 per TB): efficiency improved even though total spend rose by 20%.
- C. It stayed at $30 per TB: the increase is entirely explained by volume.
- D. It fell by 25%: the growth of total spend can be ignored.

### Q12
Using a FOCUS dataset, an engineer wants to list the cost of commitment discounts that were paid for but not consumed during the period. Which filter is the most appropriate?
- A. ChargeCategory = "Purchase"
- B. PricingCategory = "Committed"
- C. ChargeClass = "Correction"
- D. CommitmentDiscountStatus = "Unused"

### Q13
The FinOps team has identified a production service whose database cluster appears oversized. In a healthy partnership model, who should own the decision and the execution of the rightsizing?
- A. The finance team, because it owns the budget
- B. The central FinOps team, which should change the configuration directly in every account
- C. The engineering team that owns the service, using data and recommendations provided by FinOps
- D. Procurement, because it negotiates the provider contracts

### Q14
A cleanup scan finds 300 unattached block storage volumes and 2,000 snapshots older than one year. Many of them have no owner tag. What is the most appropriate approach?
- A. Delete everything immediately, because unattached volumes and old snapshots are by definition waste and can never be needed again.
- B. Ignore them, because storage is cheap compared with compute and not worth an engineer's time.
- C. Cover them with a storage commitment discount so that they cost less while they are kept.
- D. Identify owners (tags, account, creation logs), notify them with a grace period, keep a final snapshot where retention rules require it, then delete, and automate prevention.

### Q15
A team manages all its infrastructure as code. Where can a cost estimate give engineers the earliest actionable signal about the cost impact of a change?
- A. In the pull request, through a cost-estimation step in the CI pipeline that shows the cost difference before merge
- B. In the monthly showback report sent to the team after the invoice is issued
- C. In the quarterly business review with finance
- D. In the anomaly alert triggered after the resources have been running for a few days

### Q16
A team holds a commitment discount of $50 per hour. Over a 730-hour month, usage records show that $32,850 worth of the commitment was applied to eligible usage. What are the commitment utilization and the cost of the unused portion?
- A. 111% utilization; $0 unused
- B. 90% utilization; $3,650 unused
- C. 90% utilization; $32,850 unused
- D. 10% utilization; $3,650 unused

### Q17
Two weeks before a major product launch, a team deliberately deploys oversized on-demand instances and a premium managed database to remove performance risk, accepting a higher cost. From a FinOps perspective, how should this decision be viewed?
- A. As a legitimate trade-off in favor of speed and quality, provided it is made consciously, documented, and revisited (rightsizing, commitments) once real usage data is available after the launch
- B. As a violation of FinOps, because the lowest-cost option must always be chosen
- C. As acceptable permanently, since a launch justifies any level of cost afterwards
- D. As a decision that only the finance team is allowed to take

### Q18
A data engineer wants to enrich a FOCUS dataset with an internal cost-center code that does not exist in the specification. According to FOCUS, how should the new column be named?
- A. CostCenter, in Pascal case like the other FOCUS columns
- B. x_CostCenter
- C. focus_CostCenter
- D. Custom columns are not allowed; the value must be stored only in the Tags column

### Q19
Engineers in a company say: "Cloud cost is finance's problem; we just build features." Which FinOps principle most directly addresses this mindset?
- A. FinOps should be enabled centrally
- B. FinOps data should be accessible, timely, and accurate
- C. Everyone takes ownership for their technology usage
- D. Take advantage of the variable cost model of the cloud

### Q20
In May, a team's run rate was $40,000 per month. It rightsized a cluster, which reduced the run rate by $6,000 per month. During the design review of a new service, it also rejected an architecture estimated at $9,000 per month in favor of one estimated at $5,000 per month. How should these results be reported?
- A. $10,000 per month of savings
- B. $6,000 per month of cost avoidance and $4,000 per month of savings
- C. $15,000 per month of savings
- D. $6,000 per month of savings and $4,000 per month of cost avoidance

### Q21
A nightly data-processing batch has a flexible deadline: results are needed by 8 a.m. The team wants to reduce the batch's carbon footprint without changing its code. Which technique fits best?
- A. Temporal (and, where possible, geographic) shifting: run the batch when or where grid carbon intensity is lowest, using regional carbon intensity data
- B. Buying a commitment discount on the compute used by the batch
- C. Doubling the cluster size so the job finishes faster, whatever the hour
- D. Moving the batch to the cheapest region without checking its energy mix

### Q22
A data platform team must choose a unit metric to track the efficiency of its ingestion pipelines. Which choice is the most useful?
- A. The company's total monthly cloud bill
- B. The company's cloud cost per employee
- C. Cost per TB ingested (or per 1,000 pipeline runs), which tracks the workload's own activity and can be influenced by the engineers
- D. The number of virtual machines running at month end

### Q23
During a quarter, a set of compute workloads would have cost $200,000 at on-demand rates. The organization actually paid $150,000 for them, including $10,000 for commitment discounts that went unused. Using ESR = 1 − (actual spend with discounts ÷ on-demand-equivalent spend), what is the Effective Savings Rate?
- A. 30%
- B. 33%
- C. 25%
- D. 75%

### Q24
A shared Kubernetes cluster costs $12,000 per month and offers 100 vCPU of allocatable capacity. Average CPU requests per namespace are: team-a 40 vCPU, team-b 25 vCPU, team-c 15 vCPU; the remaining 20 vCPU are unrequested (idle). The allocation policy is: allocate on CPU requests, and redistribute idle capacity proportionally to each team's requests. How much is allocated to team-b?
- A. $3,000
- B. $3,750
- C. $4,000
- D. $2,500

### Q25
A platform team wants to enforce a mandatory cost-center tag with policy as code. Many existing deployment pipelines do not set this tag yet. What is the best rollout?
- A. Enable a deny rule immediately on every scope so that no untagged resource can ever be created
- B. Publish a wiki page asking engineers to tag their resources
- C. Tag resources manually every month, based on the cost report
- D. Start in audit mode to measure non-compliance and inform teams (with defaults in shared IaC modules), then switch to deny for new resources once compliance is high

### Q26
Application logs are queried frequently during their first 30 days, rarely afterwards, and must be retained for one year for compliance. Which approach best optimizes storage cost?
- A. A lifecycle policy that moves objects to an infrequent-access tier after 30 days, then to an archive tier, and deletes them after 365 days, after checking retrieval fees and minimum storage durations
- B. Keeping everything in the hot tier for one year to avoid any retrieval cost
- C. Deleting the logs after 30 days, since they are rarely queried afterwards
- D. Buying a commitment discount for hot-tier storage

### Q27
Optimization recommendations are sent to engineering teams as a monthly PDF report, and very few of them are implemented. Which change is most likely to increase the engineers' action rate?
- A. Sending the PDF weekly instead of monthly
- B. Delivering each recommendation into the team's existing workflow (for example, backlog tickets) with the resource, owner, estimated savings, and risk context
- C. Escalating every unimplemented recommendation directly to the CFO
- D. Letting the FinOps team implement all recommendations without involving the engineers

### Q28
A commitment discount for a specific resource costs 60% of the on-demand rate and is billed for every hour of the term, whether the resource runs or not. What is the minimum share of hours the resource must run for the commitment to be cheaper than on-demand (break-even point)?
- A. 40%
- B. 70%
- C. 100%
- D. 60%

### Q29
After the March billing period was closed and invoiced, the provider issues a refund for a March charge, delivered in April's data. Which FOCUS column identifies such a row as a correction to a previously closed billing period?
- A. ChargeFrequency
- B. ChargeCategory
- C. ChargeClass
- D. CommitmentDiscountStatus

### Q30
To meet a cost target, an engineer proposes moving a customer-facing production database from a multi-zone to a single-zone deployment, which would cut its cost by 40%. What is the best way to make this decision?
- A. Apply it immediately: a 40% reduction always justifies the change
- B. Reject it immediately: production must never be changed for cost reasons
- C. Assess the option against the service's availability SLO and business impact with the product owner, and choose the lowest-cost configuration that still meets the quality requirements
- D. Let finance decide, since the change is about cost

### Q31
Before approving a new streaming pipeline, an architect asks the data engineer for a cost estimate. Which input makes the estimate most credible?
- A. Last year's total cloud bill divided by the number of projects
- B. The cost of a vaguely similar project plus a flat 20% contingency
- C. The list price of the largest instance type offered by the provider
- D. Expected usage drivers (events per second, payload size, retention, query volume) mapped to the pricing dimensions of each service, with documented assumptions

### Q32
Under the GHG Protocol, in which scope does a cloud customer report the emissions associated with the cloud services it buys from a provider?
- A. Scope 1
- B. Scope 3
- C. Scope 2
- D. None: cloud emissions cannot be reported by the customer

### Q33
A Spark job running in region Y reads 50 TB per month from object storage located in region X. The data-transfer line on the bill is now larger than the compute line. Which action addresses the root cause?
- A. Buying a commitment discount on the compute in region Y
- B. Compressing the logs written by the job
- C. Co-locating compute and data in the same region (moving the job, or replicating the dataset once if it is read repeatedly) to avoid cross-region transfer charges
- D. Increasing the number of executors so the reads finish faster

### Q34
A team is building automation that stops idle compute instances every evening. Which TWO safeguards are the most appropriate? (Choose two.)
- A. Notify owners in advance and honor an opt-out / exception tag
- B. Apply the automation to every environment, including production, without exceptions
- C. Delete the instances instead of stopping them, to maximize savings
- D. Scope the first rollout to non-production environments and log every action for audit and rollback
- E. Disable notifications to avoid alert fatigue

### Q35
Using a FOCUS dataset, an engineer wants to isolate the savings that come from commitment discounts only, excluding the effect of negotiated contract rates. On usage charges, which comparison is the most appropriate?
- A. ContractedCost − EffectiveCost
- B. ListCost − ContractedCost
- C. BilledCost − ListCost
- D. ListCost − BilledCost

### Q36
During the Optimize phase, a team identified idle development environments. It now implements automated schedules, adopts a policy that every new environment must include a schedule, and assigns accountability for follow-up. Which FinOps lifecycle phase is the team in?
- A. Inform
- B. Crawl
- C. Walk
- D. Operate

### Q37
An engineering team expects to migrate its workloads to newer instance families, and possibly to another region, within the next year. Its overall compute spend should remain stable. Which type of commitment discount is the most appropriate?
- A. A resource-specific commitment locked to the current instance family and region, because it usually offers the highest discount
- B. A flexible, spend-based commitment that applies across instance families and regions, even if its discount rate is somewhat lower
- C. No commitment at all, keeping everything on on-demand rates
- D. Interruptible (spot) capacity for all production workloads

### Q38
A query engine bills by bytes scanned. Analysts query a 20 TB table stored as raw CSV files and usually filter on the last 7 days. Which TWO actions reduce cost the most? (Choose two.)
- A. Using SELECT * with LIMIT 100 so that less data is scanned
- B. Converting the data to a compressed columnar format (such as Parquet) and selecting only the needed columns
- C. Duplicating the table in every region
- D. Increasing the query engine's concurrency limit
- E. Partitioning the table by date and filtering on the partition column

### Q39
A cost spike in a shared account was detected only nine days after it started, because anomaly detection monitored total account spend, where the spike was diluted. What is the most effective improvement?
- A. Detect anomalies at a finer level (service, resource, owner tag) using allocation metadata, and route alerts directly to the owning team
- B. Raise the threshold on total account spend to reduce false positives
- C. Review the invoice more carefully at the end of each month
- D. Replace anomaly detection with a fixed annual budget

### Q40
According to the shift-left view of the Automation, Tools & Services capability, which option describes the most mature (Run) stage of cost automation?
- A. An engineer runs a cleanup script manually whenever someone asks
- B. A monthly report lists policy violations for teams to fix manually
- C. Controls that surface a cost signal or block a non-compliant action before the cost is incurred, enforced continuously
- D. A consultant audits the environment once a year

### Q41
Which FOCUS column and value let an engineer isolate charges for interruptible capacity priced at a variable rate determined by the provider?
- A. PricingCategory = "Dynamic"
- B. PricingCategory = "Committed"
- C. ChargeCategory = "Adjustment"
- D. ChargeFrequency = "Usage-Based"

### Q42
Which optimization is the LEAST likely to require a trade-off on speed or quality?
- A. Reducing a latency-sensitive API from three replicas to one
- B. Deleting volumes confirmed as orphaned (no owner, unattached for 90 days, final snapshot retained per policy)
- C. Moving a payment service's primary database to interruptible instances
- D. Moving frequently read data to an archive storage tier

### Q43
After an application refactor, a team could decommission 30% of its VMs. A manager objects: "We already have a commitment discount on those VMs, so turning them off saves nothing." What is the best response?
- A. Agree, and keep the VMs running until the commitment expires
- B. Agree, and buy additional commitments to cover the remaining VMs as well
- C. Turn the VMs off and cancel the commitment, since commitments are always refundable
- D. Decommission anyway: a commitment is not a resource; have the central team redirect it to other eligible usage (or exchange it where allowed) and size future commitments on the optimized baseline

### Q44
An engineering team plans to move a large workload to a different managed service in six months. Why should it share this plan early with the FinOps team and procurement?
- A. Because procurement must approve every architecture change
- B. So that the migration is paid for from the central finance budget
- C. Because FOCUS requires migrations to be declared in advance
- D. So that commitment purchases and contract negotiations reflect the upcoming change in usage, avoiding stranded commitments or missed discounts

### Q45
Which TWO workloads are the best candidates for interruptible (spot) capacity? (Choose two.)
- A. Stateless batch processing that checkpoints its progress
- B. A single-instance, stateful legacy database
- C. CI build runners that automatically retry a failed job
- D. A latency-critical payment API with no fallback capacity
- E. A license server that must run continuously

### Q46
A Kubernetes cluster runs 40 nodes. Pod CPU requests occupy 90% of the nodes' allocatable capacity, but actual CPU usage averages 20%. The cluster autoscaler never removes nodes. What is the best first action?
- A. Buy a commitment discount covering the 40 nodes
- B. Rightsize pod requests based on observed usage (percentiles over a representative period), so the scheduler can bin-pack pods and the autoscaler can remove nodes
- C. Switch to larger nodes so that more pods fit on each node
- D. Allocate costs on actual usage instead of requests, so that teams pay less

### Q47
Leadership asks whether the automated cleanup tool built last year was worth the investment. Which is the best evidence?
- A. Demonstrated ROI: verified savings and cost avoidance plus engineering hours saved, compared with the cost of building and running the automation and with the original business case
- B. The number of lines of code in the tool
- C. The number of alerts the tool has sent
- D. The fact that engineers have not complained about it

### Q48
After a lift-and-shift migration, a company's cloud costs are 35% above the business case. Which is the most likely engineering cause?
- A. VMs were sized like the on-premises servers (for peak capacity) and run 24/7, without using cloud elasticity
- B. Lift-and-shift always costs more than a data center, whatever the configuration
- C. Applying tags to resources increased their cost
- D. Cloud storage is always billed at a higher rate than compute

### Q49
A team compares two architectures for a new API. Option 1 (serverless) costs $0.20 per 1,000 requests. Option 2 (provisioned) costs a flat $1,500 per month and handles up to 15 million requests per month. Current traffic is 5 million requests per month and is expected to reach 12 million within six months. Above which monthly volume does option 2 become cheaper?
- A. 5 million requests
- B. 1.5 million requests
- C. 7.5 million requests
- D. 15 million requests

### Q50
Which TWO statements about FOCUS are correct? (Choose two.)
- A. BilledCost and EffectiveCost always have the same value
- B. FOCUS is a proprietary format defined by a single cloud provider
- C. ChargeCategory values include Usage, Purchase, Tax, Credit, and Adjustment
- D. Adopting FOCUS removes the need for an allocation strategy
- E. FOCUS aims to normalize cost and usage data across cloud, SaaS, and other technology providers

## Corrigé

| Q | Réponse | Thème officiel | Concept (court) |
|---|---|---|---|
| 1 | B | Cloud Journey | Dépense variable et décentralisée |
| 2 | C | Data / FOCUS | BilledCost = facturé |
| 3 | B | Optimizations (usage) | Rightsizing sur p95 + marge |
| 4 | A | Optimizations (rate) | Usage avant engagement |
| 5 | D | The Iron Triangle | Coût / vitesse / qualité |
| 6 | A | Data / FOCUS | EffectiveCost = 0 sur l'achat |
| 7 | B | Automation | Automatiser le manuel répétitif |
| 8 | C | Optimizations (usage) | Planifier le hors-production |
| 9 | D | Sustainability | Usage optimisé = coût et carbone |
| 10 | C | Optimizations (rate) | Couverture (dénominateur éligible) |
| 11 | B | Data-Driven Decision Making | Coût unitaire par To |
| 12 | D | Data / FOCUS | CommitmentDiscountStatus = Unused |
| 13 | C | Partnerships | L'ingénierie décide de l'usage |
| 14 | D | Optimizations (usage) | Ressources orphelines |
| 15 | A | Automation | Estimation de coût dans la PR |
| 16 | B | Optimizations (rate) | Utilisation de l'engagement |
| 17 | A | The Iron Triangle | Arbitrage conscient et révisé |
| 18 | B | Data / FOCUS | Colonnes custom `x_` |
| 19 | C | Cloud Journey | Principe d'ownership |
| 20 | D | Optimizations (usage) | Économie vs coût évité |
| 21 | A | Sustainability | Décalage temporel / géographique |
| 22 | C | Data-Driven Decision Making | Bonne métrique unitaire |
| 23 | C | Optimizations (rate) | Calcul de l'ESR |
| 24 | B | Data / FOCUS | Répartition K8s sur requests |
| 25 | D | Automation | Policy as code : audit puis deny |
| 26 | A | Optimizations (usage) | Cycle de vie du stockage |
| 27 | B | Partnerships | Reco dans le flux des ingénieurs |
| 28 | D | Optimizations (rate) | Point mort d'un engagement |
| 29 | C | Data / FOCUS | ChargeClass = Correction |
| 30 | C | The Iron Triangle | Arbitrer contre le SLO |
| 31 | D | Data-Driven Decision Making | Estimation par inducteurs d'usage |
| 32 | B | Sustainability | Cloud = scope 3 pour le client |
| 33 | C | Optimizations (usage) | Transfert inter-régions |
| 34 | A, D | Automation | Garde-fous de remédiation |
| 35 | A | Data / FOCUS | Contracted − Effective |
| 36 | D | Cloud Journey | Phase Operate |
| 37 | B | Optimizations (rate) | Engagement flexible |
| 38 | B, E | Optimizations (usage) | Columnar + partitionnement |
| 39 | A | Data-Driven Decision Making | Anomalies à maille fine |
| 40 | C | Automation | Maturité Run (shift-left) |
| 41 | A | Data / FOCUS | PricingCategory = Dynamic |
| 42 | B | The Iron Triangle | Gaspillage = sans arbitrage |
| 43 | D | Sustainability | Engagement ≠ ressource |
| 44 | D | Partnerships | Prévenir FinOps et achats |
| 45 | A, C | Optimizations (rate) | Charges adaptées au spot |
| 46 | B | Optimizations (usage) | Requests K8s surdimensionnées |
| 47 | A | Automation | ROI de l'automatisation |
| 48 | A | Cloud Journey | Lift-and-shift surdimensionné |
| 49 | C | Data-Driven Decision Making | Point de bascule d'architecture |
| 50 | C, E | Data / FOCUS | Bases de FOCUS |

## Explications

### Q1 — B
Dans le cloud, chaque ingénieur engage de la dépense en provisionnant à la demande : le modèle passe d'achats de matériel planifiés et centralisés (capex) à une dépense variable et distribuée (opex). C'est précisément ce qui rend le FinOps nécessaire. A est faux (facturation au moins mensuelle, données quotidiennes ou horaires), C est faux (le cloud se tague très bien), D est l'inverse de la réalité : la facture suit l'usage.
https://www.finops.org/framework/principles/

### Q2 — C
BilledCost est le montant facturé (*invoiced*), celui qui se rapproche de la facture. EffectiveCost (A) est le coût amorti avec remises, ListCost (B) le coût au prix public, ContractedCost (D) le coût aux tarifs négociés. Seul BilledCost se réconcilie avec la facture.
https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/billed-cost/

### Q3 — B
CPU p95 consommé = 16 × 30 % = 4,8 vCPU. Sur 8 vCPU : 60 % (≤ 70 %) ; mémoire 20 / 32 Gio = 62,5 % (≤ 80 %). A fait 120 % de CPU, C fait 125 % de mémoire, D est conforme mais n'est pas la plus petite taille. On dimensionne sur le p95 (pas la moyenne ni le pic isolé) avec une marge.
https://www.finops.org/framework/capabilities/usage-optimization/

### Q4 — A
Le Framework recommande d'optimiser l'usage avant de s'engager, pour ne pas payer pendant 3 ans une ressource surdimensionnée, sans attendre une optimisation parfaite pour autant (un engagement partiel sur la base stable est acceptable). B fige le gaspillage, C inverse la logique, D renonce à un levier majeur.
https://www.finops.org/framework/capabilities/rate-optimization/

### Q5 — D
L'Iron Triangle oppose coût, vitesse (délai de livraison) et qualité (performance, fiabilité) : améliorer l'un se paie généralement sur les autres. A désigne les phases du cycle de vie, B des personas, C des KPIs d'optimisation tarifaire.
https://www.finops.org/framework/persona/engineering/

### Q6 — A
Dans FOCUS, EffectiveCost DOIT valoir 0 sur une ligne Purchase destinée à couvrir des charges éligibles ; la part reconnue de l'achat est portée par l'EffectiveCost des lignes d'usage couvertes. Sommer EffectiveCost ne double donc rien (B est faux). C confond avec BilledCost ; D est faux : l'achat apparaît bien, avec son BilledCost.
https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/effective-cost/

### Q7 — B
On automatise d'abord les activités manuelles, répétitives et à règle claire : détecter les ressources non taguées et notifier le propriétaire est le cas d'école. A automatise une décision financière lourde sans analyse, C est dangereux (suppression en production), D n'élimine pas le travail manuel qui coûte 6 h par semaine.
https://www.finops.org/framework/capabilities/automation-tools-services/

### Q8 — C
Le Framework le dit explicitement : les ressources de pré-production sont les plus grosses cibles et devraient avoir un démarrage/arrêt planifié dès leur création. A ne peut pas s'éteindre, B relève de l'optimisation tarifaire, D se traite par des niveaux de stockage et non par planification.
https://www.finops.org/framework/capabilities/usage-optimization/

### Q9 — D
L'optimisation de l'usage (supprimer l'inactif, redimensionner) réduit en même temps la facture et l'énergie consommée : le Framework la décrit comme étroitement corrélée à la baisse des émissions. A et C ne baissent que le tarif (un engagement peut même freiner la réduction), B peut augmenter les émissions si le mix énergétique est plus carboné.
https://www.finops.org/framework/capabilities/sustainability/

### Q10 — C
Couverture = usage éligible couvert ÷ usage éligible total = 70 000 / 100 000 = 70 %. 58 % (A) utilise le mauvais dénominateur (dépense totale, y compris le non-éligible), 30 % (B) est la part non couverte, 83 % (D) est la part éligible de la dépense.
https://focus.finops.org/docs/use-cases/v1-4/calculate-commitment-discount-coverage-rate-with-eligibility-adjusted-denominator/

### Q11 — B
Mars : 45 000 / 1 500 = 30 $/To ; avril : 54 000 / 2 000 = 27 $/To, soit −10 %, alors que la dépense totale augmente de 20 %. C'est tout l'intérêt de l'unit economics : une hausse de facture peut cacher un gain d'efficacité. A, C et D sont des erreurs de calcul.
https://www.finops.org/framework/capabilities/unit-economics/

### Q12 — D
CommitmentDiscountStatus vaut « Used » ou « Unused » ; « Unused » représente la partie non consommée de l'engagement. A liste les achats (payés, mais pas forcément inutilisés), B les charges qui bénéficient d'une remise d'engagement (donc consommées), C les corrections de périodes clôturées.
https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/commitment-discount-status/

### Q13 — C
Dans un bon modèle de partenariat, la propriété est claire : l'équipe d'ingénierie qui opère le service décide et exécute (elle connaît les risques), FinOps fournit données et recommandations, la finance suit les budgets. B contredit la responsabilisation, A et D n'ont ni la connaissance technique ni le mandat.
https://www.finops.org/framework/personas/

### Q14 — D
On supprime le gaspillage, mais de façon maîtrisée : trouver le propriétaire, notifier avec un délai de grâce, respecter les règles de rétention, puis supprimer et automatiser la prévention (le Framework demande d'automatiser le nettoyage pour éviter la récidive). A ignore les cas légitimes (restauration, conformité), B laisse filer un coût cumulatif, C paie moins cher pour garder du gaspillage.
https://www.finops.org/framework/capabilities/usage-optimization/

### Q15 — A
Shift-left : le meilleur signal arrive avant que le coût soit engagé. Une estimation dans la PR (étape de CI qui affiche le différentiel de coût) permet d'agir avant le merge. B, C et D arrivent après le déploiement, quand le coût a déjà été dépensé.
https://www.finops.org/framework/capabilities/automation-tools-services/

### Q16 — B
Engagement acheté = 50 × 730 = 36 500 $. Utilisation = 32 850 / 36 500 = 90 % ; partie inutilisée = 36 500 − 32 850 = 3 650 $ (10 %). A suppose un dépassement (l'usage au-delà de l'engagement est facturé à la demande, il ne fait pas monter l'utilisation de l'engagement), C confond utilisé et inutilisé, D inverse le taux.
https://www.finops.org/kpi/commitment-utilization-score/

### Q17 — A
Le FinOps maximise la valeur, pas la baisse de coût brute : payer plus pour réduire le risque d'un lancement est un arbitrage légitime de l'Iron Triangle s'il est conscient, documenté et réexaminé avec les données réelles. B est le piège « moins cher à tout prix », C oublie la révision, D retire la décision à ceux qui portent l'arbitrage technique.
https://www.finops.org/framework/persona/engineering/

### Q18 — B
FOCUS impose le préfixe `x_` pour toute colonne personnalisée (ex. `x_CostCenter`), afin de la distinguer des colonnes normées et d'éviter les conflits avec les versions futures. A risque un conflit, C n'existe pas, D est faux : les colonnes custom sont autorisées.
https://focus.finops.org/docs/specification/v1-5/attributes/custom-column-handling/

### Q19 — C
« Everyone takes ownership for their technology usage » : chaque équipe est responsable de son usage et de son coût, et l'ingénierie traite le coût comme une métrique, au même titre que la performance. A parle de l'équipe centrale, B de la qualité des données, D de l'élasticité.
https://www.finops.org/framework/principles/

### Q20 — D
L'économie (*savings*) réduit une dépense existante, visible sur la facture : 6 000 $/mois. Le coût évité (*cost avoidance*) porte sur une dépense qui n'a jamais eu lieu : 9 000 − 5 000 = 4 000 $/mois. A et C additionnent des notions différentes (et C se trompe sur le montant évité), B inverse les deux.
https://www.finops.org/assets/terminology/

### Q21 — A
Une charge flexible dans le temps est le cas idéal du décalage temporel (et géographique si possible) vers les heures ou régions à plus faible intensité carbone, que le Framework cite comme levier coût et carbone. B ne change que le tarif, C augmente la puissance sans viser l'intensité carbone, D peut empirer les émissions.
https://www.finops.org/framework/capabilities/sustainability/

### Q22 — C
Une bonne métrique unitaire rapporte le coût à l'activité réelle du workload (To ingéré, exécution de pipeline) et reste pilotable par les ingénieurs : le Framework parle de signaux « contrôlables » dans leur périmètre. A et D ne sont pas des métriques unitaires, B n'a aucun lien avec l'activité des pipelines.
https://www.finops.org/framework/capabilities/unit-economics/

### Q23 — C
ESR = 1 − (150 000 / 200 000) = 25 %. La dépense réelle inclut le coût des engagements inutilisés : c'est pour cela qu'une faible utilisation fait baisser l'ESR. A (30 %) exclut à tort les 10 000 $ inutilisés, B (33 %) divise les économies par la dépense réelle au lieu de l'équivalent à la demande, D est le ratio payé / à la demande. Sans remise négociée, l'équivalent on-demand vaut `ContractedCost` : on retrouve l'ESR officiel FOCUS, (ContractedCost − EffectiveCost) ÷ ContractedCost, qui ne compte que les engagements. Ne pas le confondre avec le taux d'économie total, (ListCost − EffectiveCost) ÷ ListCost, qui ajoute les remises négociées ([Métriques de tarif](topics/03-optimisation-tarif/03-metriques.md)).
https://www.finops.org/kpi/effective-savings-rate-percentage/

### Q24 — B
Requests totales = 40 + 25 + 15 = 80 vCPU. Avec redistribution de l'inactif au prorata des requests : 25 / 80 × 12 000 = 3 750 $. A (25 / 100 × 12 000) laisse l'inactif non alloué, C est un partage égal entre trois équipes, D ne correspond à aucune méthode cohérente. Le papier FinOps sur les conteneurs présente l'allocation proportionnelle sur les requests et pose la question de qui paie l'inactif.
https://www.finops.org/wg/calculating-container-costs/

### Q25 — D
Une politique s'introduit progressivement : audit pour mesurer et communiquer, valeurs par défaut dans les modules IaC partagés, puis deny sur les nouvelles ressources. A casse les pipelines du jour au lendemain, B n'est pas appliquée, C est manuel et ne passe pas à l'échelle.
https://www.finops.org/framework/capabilities/governance-policy-risk/

### Q26 — A
Une politique de cycle de vie aligne le niveau de stockage sur la fréquence d'accès et supprime à la fin de la rétention, en vérifiant les frais de lecture et les durées minimales de stockage des niveaux froids. B paie le niveau chaud pour rien, C viole l'obligation de conservation d'un an, D ne règle pas le mauvais choix de niveau.
https://www.finops.org/framework/capabilities/usage-optimization/

### Q27 — B
Les ingénieurs agissent quand la recommandation arrive dans leur outil de travail (backlog, tickets), avec un propriétaire, un gain estimé et le risque. A ne change pas le format, C crée de la friction sans aider, D contredit le modèle de partenariat et la responsabilisation.
https://www.finops.org/wg/encouraging-engineers-to-take-action/

### Q28 — D
Engagement = 0,60 × tarif à la demande × toutes les heures ; à la demande = tarif × heures réellement utilisées. Point mort : heures utilisées / heures totales = 0,60, soit 60 %. Au-dessus, l'engagement est rentable. A (40 %) est le taux de remise, pas le point mort ; B et C n'ont pas de justification.
https://www.finops.org/wg/commitment-based-discounts-overview/

### Q29 — C
ChargeClass vaut « Correction » pour une charge qui corrige une période de facturation déjà clôturée (remboursements, modifications de crédits) ; elle est nulle sinon. B (ChargeCategory) indique la nature de la charge (Credit, Adjustment…) mais pas qu'elle corrige une période close ; A et D n'ont rien à voir.
https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/charge-class/

### Q30 — C
On ne choisit pas un sommet du triangle au détriment des autres sans données : on confronte l'option au SLO de disponibilité et à l'impact business avec le product owner, et on retient la configuration la moins chère qui respecte l'exigence de qualité. A et B sont dogmatiques, D retire la décision à ceux qui portent le risque technique et produit.
https://www.finops.org/framework/persona/engineering/

### Q31 — D
Une estimation crédible (Planning & Estimating) part des inducteurs d'usage (débit, volume, rétention, requêtes), les traduit dans les dimensions tarifaires de chaque service et documente les hypothèses pour pouvoir comparer ensuite avec le réel. A, B et C ne s'appuient pas sur le comportement attendu du workload.
https://www.finops.org/framework/capabilities/planning-estimating/

### Q32 — B
Pour le client, les émissions des services cloud achetés sont indirectes, dans la chaîne de valeur : c'est le scope 3. Les scopes 1 (émissions directes) et 2 (énergie achetée) concernent le fournisseur pour ses propres data centers. D est faux : ces émissions se mesurent et se déclarent, et le Framework cite explicitement les scopes 1, 2 et 3.
https://www.finops.org/framework/capabilities/sustainability/

### Q33 — C
La cause racine est le placement : calcul et données dans deux régions différentes génèrent des frais de transfert inter-régions. Rapprocher le calcul des données (ou répliquer une seule fois un jeu de données lu souvent) relève d'Architecting & Workload Placement. A et D portent sur le calcul, B sur un volume marginal.
https://www.finops.org/framework/capabilities/architecting-workload-placement/

### Q34 — A, D
Une remédiation automatique doit être sûre : prévenir et permettre l'exception (A), commencer par le hors-production et tracer chaque action pour l'audit et le retour arrière (D). B expose la production, C rend l'action irréversible, E supprime la transparence dont dépend l'adhésion des équipes.
https://www.finops.org/framework/capabilities/automation-tools-services/

### Q35 — A
ContractedCost reflète les tarifs négociés mais pas les remises d'engagement ; EffectiveCost inclut l'effet amorti des engagements. Contracted − Effective isole donc l'économie due aux engagements (c'est le numérateur de l'ESR officiel, (ContractedCost − EffectiveCost) ÷ ContractedCost, cas d'usage FOCUS « Determine Effective Savings Rate by Service »). B isole l'effet des tarifs négociés, C et D mélangent le facturé et le prix public ; ListCost − EffectiveCost mesurerait toutes les remises (taux d'économie total), pas les seuls engagements.
https://focus.finops.org/docs/use-cases/v1-4/determine-effective-savings-rate-by-service/

### Q36 — D
Operate = mettre en œuvre les changements identifiés en Optimize, avec automatisation, politiques et responsabilités pour l'amélioration continue. A est la phase de visibilité et d'allocation ; B et C sont des niveaux de maturité (Crawl / Walk / Run), pas des phases.
https://www.finops.org/framework/phases/

### Q37 — B
Si l'usage va changer de famille ou de région mais que la dépense reste stable, la flexibilité vaut plus que quelques points de remise : un engagement sur la dépense, applicable à plusieurs familles et régions, évite l'engagement orphelin. A risque de rester inutilisé après la migration, C renonce à une économie sûre, D est inadapté à la production sans tolérance aux interruptions.
https://www.finops.org/framework/capabilities/rate-optimization/

### Q38 — B, E
Avec une facturation au volume scanné, le format colonnaire compressé (on ne lit que les colonnes utiles) et le partitionnement par date (on ne lit que les partitions filtrées) réduisent directement les octets lus. A : LIMIT ne réduit généralement pas le scan ; C multiplie stockage et transfert ; D ne change pas le volume lu.
https://www.finops.org/wg/finops-data-cloud-platforms/

### Q39 — A
Le Framework insiste : la détection doit examiner non seulement l'agrégat mais les sous-catégories, ce qui suppose de bonnes métadonnées d'allocation, et les alertes doivent aller aux bons responsables. B dilue encore plus le signal, C est trop tardif (fin de mois), D n'est pas de la détection.
https://www.finops.org/framework/capabilities/anomaly-management/

### Q40 — C
La maturité va du script manuel (Crawl) aux contrôles dans les pipelines (Walk), puis à l'application en continu (Run) : un outillage idéal fait apparaître un signal de coût ou bloque une action avant que le coût soit engagé. A, B et D sont réactifs et manuels.
https://www.finops.org/framework/capabilities/automation-tools-services/

### Q41 — A
PricingCategory = « Dynamic » : charges à tarif variable fixé par le fournisseur, ce qui inclut les ressources interruptibles ou à basse priorité. « Committed » (B) correspond aux charges qui bénéficient d'une remise d'engagement ; C est une catégorie de charge, et « Usage-Based » (D) est une valeur de ChargeFrequency, pas un mode de tarification.
https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/pricing-category/

### Q42 — B
Supprimer du vrai gaspillage (orphelin vérifié, instantané final conservé) baisse le coût sans toucher la vitesse ni la qualité : le triangle ne joue que sur des ressources qui apportent de la valeur. A dégrade la résilience et la latence, C met en danger un service critique, D dégrade les performances et ajoute des frais de lecture.
https://www.finops.org/framework/capabilities/usage-optimization/

### Q43 — D
Le Framework le répète : « commitment discounts are not resources ». Un engagement s'applique à n'importe quel usage éligible ; l'équipe centrale peut le réaffecter (ou l'échanger selon les règles du fournisseur). Il note aussi qu'un engagement peut freiner la réduction de l'usage, au détriment du coût et du carbone. A et B entretiennent la ressource inutile, C est faux : les engagements sont rarement remboursables.
https://www.finops.org/framework/capabilities/rate-optimization/

### Q44 — D
Les engagements et les négociations reposent sur des prévisions d'usage fournies par l'ingénierie. Prévenir tôt évite d'acheter des engagements qui deviendraient orphelins ou de rater une remise sur le nouveau service. A, B et C sont inventés : ni approbation systématique des achats, ni obligation FOCUS.
https://www.finops.org/framework/capabilities/rate-optimization/

### Q45 — A, C
Les capacités interruptibles conviennent aux charges tolérantes aux interruptions : batch sans état avec points de reprise, runners de CI qui relancent les jobs. B, D et E (état unique, criticité de latence sans repli, disponibilité continue) ne supportent pas une reprise de capacité par le fournisseur.
https://www.finops.org/framework/capabilities/rate-optimization/

### Q46 — B
Le scheduler et l'autoscaler raisonnent sur les requests, pas sur l'usage : des requests gonflées « remplissent » les nœuds et bloquent la réduction du cluster. Il faut d'abord les ajuster à l'usage observé. A fige le gaspillage, C ne règle pas des requests surdimensionnées, D déplace le coût entre équipes sans réduire la facture.
https://www.finops.org/framework/capabilities/usage-optimization/

### Q47 — A
Le Framework mesure les outils et l'automatisation par le ROI démontré par rapport à l'investissement et au business case initial, avec des KPIs comme les économies ou coûts évités et la part d'activités manuelles automatisées. B et C sont des mesures d'activité, pas de valeur ; D est anecdotique.
https://www.finops.org/framework/capabilities/automation-tools-services/

### Q48 — A
Un lift-and-shift reproduit souvent le dimensionnement on-premises (prévu pour le pic) et le fonctionnement 24/7, sans profiter de l'élasticité : c'est la cause classique du dépassement. Il faut ensuite redimensionner, planifier et moderniser. B est une généralisation fausse, C et D sont absurdes.
https://www.finops.org/framework/capabilities/architecting-workload-placement/

### Q49 — C
Serverless : 0,20 $ par millier de requêtes, soit 200 $ par million. Bascule : 1 500 / 200 = 7,5 millions de requêtes par mois. À 5 M, le serverless coûte 1 000 $ (moins cher) ; à 12 M, il coûterait 2 400 $, donc le provisionné l'emporte : la décision doit intégrer la trajectoire de croissance. A est le trafic actuel, B confond les unités, D est la capacité maximale.
https://www.finops.org/framework/capabilities/architecting-workload-placement/

### Q50 — C, E
FOCUS est une spécification ouverte qui normalise les données de coût et d'usage des fournisseurs cloud, SaaS et autres (E), et ChargeCategory prend les valeurs Usage, Purchase, Tax, Credit et Adjustment (C). A est faux (amorti ≠ facturé), B est faux (spécification ouverte de la FinOps Foundation), D est faux : FOCUS facilite l'allocation mais ne la remplace pas.
https://focus.finops.org/docs/specification/v1-5/columns/cost-and-usage/charge-category/

## Barème par thème

| Thème | Questions | Nb | Score |
|---|---|---|---|
| Cloud Journey & rappel du Framework | 1, 19, 36, 48 | 4 | __ / 4 |
| Data & FOCUS | 2, 6, 12, 18, 24, 29, 35, 41, 50 | 9 | __ / 9 |
| The Iron Triangle | 5, 17, 30, 42 | 4 | __ / 4 |
| Optimizations : usage | 3, 8, 14, 20, 26, 33, 38, 46 | 8 | __ / 8 |
| Optimizations : rate | 4, 10, 16, 23, 28, 37, 45 | 7 | __ / 7 |
| Sustainability | 9, 21, 32, 43 | 4 | __ / 4 |
| Partnerships | 13, 27, 44 | 3 | __ / 3 |
| Automation | 7, 15, 25, 34, 40, 47 | 6 | __ / 6 |
| Data-Driven Decision Making | 11, 22, 31, 39, 49 | 5 | __ / 5 |
| **Total** | | **50** | **__ / 50** |

Lecture du score :
- **≥ 43/50 (85 %)** : prêt, réserve ou confirme la date.
- **38–42 (75–84 %)** : réussite probable mais juste ; retravaille les 2 thèmes les plus faibles (règle 70/30).
- **< 38** : relis les fiches des thèmes sous 70 %, puis refais l'examen 5 à 7 jours plus tard, sans revoir ce corrigé entre-temps.
