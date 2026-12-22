# Examen blanc — DP-750 Azure Databricks Data Engineer Associate

> 50 questions · 120 minutes · conditions réelles : pas de doc, chrono lancé. Visé : ≥ 80 % (40 / 50). Le vrai seuil est **700 / 1000**.
> Reporter le score par domaine dans [suivi.md](suivi.md).
> Gardé intact pour le **lundi 9 août 2027** (S4) : ne pas l'ouvrir avant. L'examen réel a lieu le vendredi 13 août.
>
> Calé sur le guide d'étude (compétences au 14 janv. 2027, 4 domaines, mêmes poids). Questions en anglais, dans le style Microsoft ; corrigé et explications en français. Les faits viennent des fiches de topics, avec une source learn.microsoft.com par question. Vocabulaire : voir le tableau [Vocabulaire Microsoft ↔ Databricks](README.md#vocabulaire-microsoft--databricks) du README.
>
> Formats :
> - une seule bonne réponse, sauf mention « **Choose two** » : il faut alors les deux bonnes réponses pour avoir le point ;
> - « **Put the steps in order** » : le point exige la séquence exacte ;
> - séries « **Yes/No** » (Q20 à Q22 et Q33 à Q35) : même scénario, une solution différente par question. Comme au vrai examen, réponds dans l'ordre, sans revenir en arrière.

---

## Questions

### Q1
Contoso's finance analysts use Power BI and write ad hoc SQL queries against Unity Catalog tables. They also need to create materialized views for their dashboards. There is no private networking requirement. You need to provide compute that starts quickly and requires the least administration.

What should you use?

- A. An all-purpose cluster in Dedicated access mode
- B. A classic SQL warehouse
- C. A serverless SQL warehouse
- D. Job compute with Photon enabled

### Q2
Fabrikam uses Azure Data Factory with a self-hosted integration runtime to copy a table from an on-premises SQL Server database every night. The Copy activity uses the **Azure Databricks Delta Lake** connector as its sink to write directly into a Unity Catalog Delta table. The source is neither Azure Blob Storage nor ADLS Gen2, so the direct copy is not supported.

You need the copy to succeed with the least development effort. What should you do?

- A. Enable staged copy in the Copy activity, with an ADLS Gen2 staging linked service.
- B. Replace the self-hosted integration runtime with the Azure integration runtime.
- C. Point the Delta Lake linked service to a serverless SQL warehouse instead of a cluster.
- D. Replace the Copy activity with a Mapping Data Flow that writes the Delta table.

### Q3
A Lakeflow job at Tailspin Toys runs three parallel tasks: `load_stores`, `load_web` and `load_partners`. You add a task `notify_and_compensate` that depends on the three load tasks. It must run only when at least one of the loads fails. When all loads succeed, it must not run.

Which **Run if** condition should you configure on `notify_and_compensate`?

- A. All done
- B. All failed
- C. None failed
- D. At least one failed

### Q4
At Litware, the account group `grp-hr-stewards` must be able to grant and revoke privileges on every current and future table of the schema `prod.hr`. The group must not be able to read the data. You need to follow the principle of least privilege.

What should you do?

- A. `GRANT ALL PRIVILEGES ON SCHEMA prod.hr TO grp-hr-stewards`
- B. Make `grp-hr-stewards` the owner of the catalog `prod`.
- C. `GRANT BROWSE ON CATALOG prod TO grp-hr-stewards`
- D. `GRANT USE CATALOG ON CATALOG prod` and `GRANT MANAGE ON SCHEMA prod.hr` to `grp-hr-stewards`

### Q5
A Structured Streaming query on Databricks Runtime 15.4 LTS ingests clickstream events. The producer sometimes resends the same event, with the same `event_id`, up to 5 minutes later; the resent copy can have a different arrival time. You need to remove these duplicates without letting the streaming state grow forever.

What should you use?

- A. `dropDuplicates("event_id")` without a watermark
- B. `withWatermark("event_time", "10 minutes").dropDuplicatesWithinWatermark(["event_id"])`
- C. `distinct()` on the stream, without a watermark
- D. A `PRIMARY KEY (event_id)` constraint on the target Delta table

### Q6
Contoso sends the `jobs` category of an Azure Databricks workspace to Log Analytics with a diagnostic setting. The following KQL query returns no rows, although job 4711 failed several times yesterday:

```kusto
DatabricksJobs
| where ActionName == "runFailed"
| where RequestParams.jobId == "4711"
```

What should you do?

- A. Parse the column first: `extend p = parse_json(RequestParams)`, then filter on `tostring(p.jobId) == "4711"`.
- B. Query `system.access.audit` instead, because job events are never sent to Log Analytics.
- C. Wait 24 hours, because diagnostic logs are delivered once a day.
- D. Replace `runFailed` with `jobFailed`, the action name of a failed run.

### Q7
Four data engineers at Fabrikam want to share one all-purpose cluster. One of their notebooks is written in R and installs CRAN packages. The platform administrator suggests the default **Shared Compute** policy ("shared compute").

Which configuration should you use?

- A. Standard access mode, created from the Shared Compute policy
- B. Dedicated access mode, assigned to a group that contains the four engineers
- C. Standard access mode with an init script that installs R and the CRAN packages
- D. No isolation shared access mode

### Q8
Northwind Traders streams IoT telemetry through an Azure Event Hubs **Standard** namespace. A Structured Streaming job reads it through the Kafka endpoint. Compliance requires the ability to reprocess the raw events of any past month, for example after a parsing bug.

What should you implement?

- A. Increase the event hub retention to 90 days.
- B. Set `startingOffsets` to `earliest` each time a reprocessing is needed.
- C. Enable Event Hubs Capture to ADLS Gen2, and ingest the Avro files with Auto Loader when a reprocessing is needed.
- D. Create a dedicated consumer group for reprocessing.

### Q9
Contoso has an ADLS Gen2 account (hierarchical namespace enabled) with a container `raw`. Unity Catalog must access it **without any secret to rotate**, and the account group `grp-engineers` must be able to read the files.

**Put the steps in order.** Select the five actions you need and arrange them in the correct order.

- A. Create a storage credential of type Azure Managed Identity that references the Access Connector's resource ID.
- B. Create an Access Connector for Azure Databricks with a system-assigned managed identity.
- C. Grant `READ FILES` on the external location to `grp-engineers`.
- D. Assign the **Storage Blob Data Contributor** role on the storage account to the Access Connector's managed identity.
- E. Create an external location with the `abfss://raw@<account>.dfs.core.windows.net/` URL and the storage credential.
- F. Store the storage account key in an Azure Key Vault-backed secret scope.
- G. Mount the container with `dbutils.fs.mount`.

### Q10
Every night, an Azure Data Factory pipeline copies an ERP export to `/Volumes/prod/landing/erp/orders.csv`, overwriting the same file name. The external location behind the volume is not enabled for file events. A Lakeflow job with a **file arrival** trigger on `/Volumes/prod/landing/erp/` ran once, on the first day, and never again.

What should you do?

- A. Move the files to an external location, because file arrival triggers do not support volumes.
- B. Change the ADF sink so that each export is written under a new file name, for example with the date.
- C. Switch the job to continuous mode, because file arrival triggers check for new files only once a day.
- D. Increase the maximum concurrent runs of the job to 2.

### Q11
At Wide World Importers, `sales_store` and `sales_web` have the same schema. Some sales lines are legitimately identical (same product, same price, same timestamp). An engineer stacks the two daily extracts with:

```sql
SELECT * FROM sales_store
UNION
SELECT * FROM sales_web
```

The result has fewer rows than the sum of the two tables. Every line must be kept. What should you use?

- A. `INTERSECT ALL`
- B. `UNION ALL`
- C. `UNION DISTINCT`
- D. `EXCEPT ALL`

### Q12
Woodgrove Bank's operations team creates an Azure Monitor log search alert on `DatabricksJobs | where ActionName == "runFailed"`. The rule never fires, and the `DatabricksJobs` table does not exist in the Log Analytics workspace. The Azure Databricks workspace is on the Premium plan.

What should you do?

- A. Enable verbose audit logs in the workspace advanced settings.
- B. Create a diagnostic setting on the Azure Databricks workspace resource that sends the `jobs` category to the Log Analytics workspace.
- C. Assign the Monitoring Metrics Publisher role to the Azure Databricks workspace.
- D. Change the alert rule to stateless.

### Q13
The platform team creates job clusters with a JSON specification sent to the Clusters API. The specification sets an LTS `spark_version` and a node type, and nothing else about the engine. The queries run slower than on clusters created in the UI, and the query plans show no Photon operator.

What should you do?

- A. Add `"runtime_engine": "PHOTON"` to the cluster specification.
- B. Select a Databricks Runtime for Machine Learning.
- C. Set the access mode to Standard.
- D. Enable autoscaling local storage.

### Q14
Proseware receives change events (`op` = `c`, `u` or `d`, plus `change_ts`) from an operational database into a bronze streaming table. Events for the same key can arrive out of order. In a Lakeflow Spark Declarative Pipeline, the silver table must hold the current state of each row (SCD type 1) and apply deletes.

What should you use?

- A. A materialized view with `SELECT DISTINCT * FROM bronze`
- B. An append-only streaming table that reads bronze with `skipChangeCommits`
- C. An AUTO CDC flow with `KEYS (id)`, `SEQUENCE BY change_ts`, `APPLY AS DELETE WHEN op = 'd'`, stored as SCD type 1
- D. A `MERGE` in `foreachBatch` that applies the events in arrival order

### Q15
Contoso shares gold tables with external partners through Delta Sharing (open sharing). A diagnostic setting sends all categories of the workspace, including `unityCatalog`, to Log Analytics. Compliance asks which recipient accessed which table last week, but the KQL queries find no sharing event.

What should you do?

- A. Query `system.access.audit` and filter on the Delta Sharing actions.
- B. Enable verbose audit logs, then query `DatabricksUnityCatalog` again.
- C. Add an Event Hubs destination to the diagnostic setting.
- D. Read the IP access list of each recipient.

### Q16
Litware stores 150 **external** Delta tables in an ADLS Gen2 container. To reduce cost, the storage team proposes a lifecycle management rule that deletes every blob older than 30 days in that container.

What should you recommend?

- A. Accept the rule, because Delta ignores files older than its retention period.
- B. Accept the rule, and enable blob soft delete to be able to recover files.
- C. Reject the rule: never manage Delta table files with a lifecycle rule; schedule `VACUUM` on the external tables and set their retention property.
- D. Reject the rule: enable Predictive Optimization, which runs `VACUUM` on the external tables.

### Q17
A triggered Lakeflow Spark Declarative Pipeline loads the silver layer every night. The on-call team wants a Microsoft Teams message when it fails. In the pipeline settings, the engineer only finds e-mail notifications.

What should you do?

- A. Run the pipeline from a job with a Pipeline task, and add a failure notification on the job to a Microsoft Teams system destination created by a workspace admin.
- B. Enter the Teams incoming webhook URL as an e-mail address in the pipeline notifications.
- C. Switch the pipeline to continuous mode so that failures are retried without notification.
- D. Add a Teams destination in the pipeline JSON settings under `notifications`.

### Q18
A daily `MERGE INTO silver.customers USING bronze.customer_updates ON customer_id` fails with `DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE`. The bronze table receives several updates per customer and per day.

What should you do?

- A. Add a `WHEN NOT MATCHED BY SOURCE THEN DELETE` clause.
- B. Replace the `MERGE` with `INSERT INTO silver.customers SELECT * FROM bronze.customer_updates`.
- C. Run the statement as `MERGE WITH SCHEMA EVOLUTION`.
- D. Deduplicate the source in the `USING` subquery with `QUALIFY row_number() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) = 1`.

### Q19
A job runs three Python script tasks on **serverless** compute. All three need the same internal wheel, stored in the Unity Catalog volume `/Volumes/prod/libs/wheels/`.

How should you provide the library?

- A. Install the wheel as a compute library from the Libraries tab.
- B. Add an init script that runs `pip install` for the wheel.
- C. Copy the wheel to DBFS and reference it in the `libraries` field of each task.
- D. Add the wheel from the volume to a job environment, and reference this environment with `environment_key` in the three tasks.

### Q20
> **Note**: Q20, Q21 and Q22 are a series. They present the same scenario, and each one proposes a different solution. Determine whether the solution meets the goal. You cannot go back to a question of the series once you have answered it.

Woodgrove Bank stores the password of an Azure SQL database in the Azure Key Vault `kv-risk`. The vault uses the **Azure RBAC** permission model, and the security team refuses to change it. A Python notebook on Databricks Runtime 16.4 LTS must read the password. The password must stay stored only in Key Vault, and no secret value may appear in the code.

Solution: You create an Azure Key Vault-backed secret scope that points to `kv-risk`, and the notebook reads the password with `dbutils.secrets.get()`.

Does this meet the goal?

- Yes
- No

### Q21
*Same scenario as Q20.*

Solution: An account admin creates a Unity Catalog **service credential** based on an Access Connector whose managed identity has the **Key Vault Secrets User** role on `kv-risk`. You grant `ACCESS` on the service credential to the notebook user. The notebook calls `dbutils.credentials.getServiceCredentialsProvider()` and reads the secret with the Azure Key Vault SDK.

Does this meet the goal?

- Yes
- No

### Q22
*Same scenario as Q20.*

Solution: You copy the password into a Databricks-backed secret scope with `databricks secrets put-secret`, and the notebook reads it with `dbutils.secrets.get()`.

Does this meet the goal?

- Yes
- No

### Q23
A Structured Streaming notebook on Databricks Runtime 16.4 LTS must read the event hub `telemetry` in the Event Hubs namespace `evh-iot` (Standard tier). The platform team created the Unity Catalog service credential `eh_reader`; its Access Connector has the **Azure Event Hubs Data Receiver** role. No secret may be used.

Which reader configuration should you use?

- A. `format("kafka")`, `kafka.bootstrap.servers = evh-iot.servicebus.windows.net:9093`, `subscribe = telemetry`, `databricks.serviceCredential = eh_reader`, and no SASL option
- B. The options of A, plus `kafka.sasl.mechanism = PLAIN` and a `kafka.sasl.jaas.config` that uses `$ConnectionString`
- C. `format("eventhubs")` with the option `serviceCredential = eh_reader`
- D. `format("kafka")`, `kafka.bootstrap.servers = evh-iot.servicebus.windows.net:9092`, `subscribe = evh-iot`, `databricks.serviceCredential = eh_reader`

### Q24
In the Spark UI of a classic job cluster, the longest stage of a large aggregation shows tens of gigabytes in **Spill (Disk)** on most tasks. Task durations are evenly distributed: the maximum is close to the median.

Which two actions should you take? *Each correct answer presents part of the solution. Choose two.*

- A. Increase the number of shuffle partitions, for example with `spark.sql.shuffle.partitions = auto`.
- B. Restart the cluster.
- C. Use a VM family with more memory per core, such as the E series.
- D. Enable the AQE skew join optimization.
- E. Call `df.cache()` before the aggregation.

### Q25
A data engineer at Tailspin Toys finished a feature in a Git folder linked to an **Azure DevOps Repos** repository, on the branch `feature/discount-rules`. The `main` branch is protected, and every change must be reviewed.

What should the engineer do?

- A. Merge `feature/discount-rules` into `main` from the Git folder dialog, then push.
- B. Deploy the bundle with `mode: production`, which creates the pull request.
- C. Commit and push the branch from the Git folder, then create the pull request in Azure DevOps Repos and complete it there after review.
- D. Create the pull request from the Git folder dialog, which sends it to Azure DevOps for review.

### Q26
At Litware, BI analysts must run queries on the SQL warehouse `wh-bi`. They must not change its size, stop it or edit its permissions. You need to follow the principle of least privilege.

Which permission should you grant on `wh-bi`?

- A. CAN MONITOR
- B. CAN USE
- C. CAN MANAGE
- D. CAN ATTACH TO

### Q27
Fabrikam checks the uniqueness of `order_id` with an **Assert** transformation ("Expect unique") in an Azure Data Factory Mapping Data Flow, before the files land in ADLS. A Lakeflow Spark Declarative Pipeline then builds `silver.orders` in Unity Catalog. The architecture board wants all quality rules in one place, where the data is governed, and the pipeline update must fail if `silver.orders` contains duplicate order IDs.

What should you do?

- A. Declare `PRIMARY KEY (order_id)` on `silver.orders`, and remove the Assert from ADF.
- B. Add `CHECK (count(*) OVER (PARTITION BY order_id) = 1)` to `silver.orders`.
- C. Keep the Assert in ADF, and add the same rule as a warn expectation in the pipeline.
- D. Add to the pipeline a validation materialized view that counts duplicate `order_id` values, with an expectation `ON VIOLATION FAIL UPDATE`, and remove the Assert from ADF.

### Q28
Azure Data Factory runs Databricks Notebook activities through an `AzureDatabricks` linked service that creates a new job cluster for each run. Security forbids personal access tokens. Each activity also waits several minutes for its cluster to start.

Which two changes should you make to the linked service? *Each correct answer presents part of the solution. Choose two.*

- A. Use the data factory's managed identity for authentication.
- B. Store the personal access token in Azure Key Vault and reference it in the linked service.
- C. Set `instancePoolId` to an existing instance pool.
- D. Set `existingClusterId` to a shared interactive cluster.
- E. Run the activities on a self-hosted integration runtime.

### Q29
The security team at Contoso wants an immediate notification if anyone deletes the Azure Databricks workspace resource.

What should you configure?

- A. A log search alert on the `DatabricksAccounts` table
- B. A metric alert on the workspace resource
- C. A Databricks SQL alert on `system.access.audit`
- D. An activity log alert on the operation `Microsoft.Databricks/workspaces/delete`, linked to an action group

### Q30
A subsidiary of Northwind Traders uses its own Azure Databricks workspace, attached to a different Unity Catalog metastore in another Azure region. You must share three gold tables with it. No token or credential file may be exchanged.

What should you do?

- A. Create an open sharing recipient with a bearer token, and send the credential file securely.
- B. Create an open sharing recipient with OIDC federation.
- C. Create a Databricks-to-Databricks recipient with the subsidiary's sharing identifier, then grant it access to the share.
- D. Grant `SELECT` on the tables to the subsidiary's users in your metastore.

### Q31
A notebook task runs on **serverless** compute and appends the daily batch to `silver.events` with `INSERT INTO`. After a transient infrastructure error, the run ends as Succeeded, but the rows of that day appear twice. No retry is configured on the task.

What is the most likely cause, and what should you do?

- A. Job queueing started a second run; disable the queue.
- B. Serverless auto-optimization retried the task; make the write idempotent (`MERGE` or `REPLACE WHERE`) or disable the auto-optimization for this task.
- C. `max_concurrent_runs` was set to 1; increase it.
- D. Photon reran the failed stage; disable Photon.

### Q32
A user has `CREATE CATALOG` on the metastore. The statement `CREATE CATALOG sales_prod MANAGED LOCATION 'abfss://sales@stlake.dfs.core.windows.net/prod'` fails with a permission error. The path belongs to an existing external location.

What should you grant to the user?

- A. `CREATE MANAGED STORAGE` on the external location
- B. The Storage Blob Data Contributor role on the storage account
- C. `CREATE EXTERNAL VOLUME` on the external location
- D. The metastore admin role

### Q33
> **Note**: Q33, Q34 and Q35 are a series. They present the same scenario, and each one proposes a different solution. Determine whether the solution meets the goal. You cannot go back to a question of the series once you have answered it.

In a Lakeflow Spark Declarative Pipeline, the streaming table `silver.payments` is built from bronze. Rows with a negative `amount` must not reach silver, the pipeline must keep running, and the number of rejected rows must appear in the pipeline's data quality metrics.

Solution: You add `CONSTRAINT valid_amount EXPECT (amount >= 0) ON VIOLATION DROP ROW` to the definition of `silver.payments`.

Does this meet the goal?

- Yes
- No

### Q34
*Same scenario as Q33.*

Solution: You add `CONSTRAINT valid_amount EXPECT (amount >= 0) ON VIOLATION FAIL UPDATE` to the definition of `silver.payments`.

Does this meet the goal?

- Yes
- No

### Q35
*Same scenario as Q33.*

Solution: You add `CONSTRAINT valid_amount EXPECT (amount >= 0)` to the definition of `silver.payments`, without an `ON VIOLATION` clause.

Does this meet the goal?

- Yes
- No

### Q36
A SQL team must rebuild `prod.bronze.products` every night as a full snapshot of the Parquet files exported by the ERP. The replacement must be atomic, and the table must keep its Delta history and its grants.

What should you use?

- A. `DROP TABLE` followed by `CREATE TABLE ... AS SELECT`
- B. `CREATE OR REPLACE TABLE prod.bronze.products AS SELECT * FROM read_files(...)`
- C. `COPY INTO prod.bronze.products FROM ...`
- D. `INSERT INTO prod.bronze.products SELECT * FROM read_files(...)`

### Q37
A notebook attached to **serverless** compute runs a slow join. The engineer wants to check whether one side of the join is skewed, but finds no Spark UI.

Where should the engineer look?

- A. The Metrics tab of the compute
- B. The `DatabricksClusters` table in Log Analytics
- C. The driver logs delivered to a volume
- D. The query profile, opened with **See performance** under the cell

### Q38
A data engineer configures the job `daily_sales` to **Run as** the service principal `sp-etl-prod`, but cannot select it. You need to follow the principle of least privilege.

What should you grant to the data engineer?

- A. The workspace admin role
- B. The Service principal: Manager role on `sp-etl-prod`
- C. The Service principal: User role on `sp-etl-prod`
- D. CAN MANAGE on the job `daily_sales`

### Q39
A CI pipeline runs integration tests that write to the tables of the catalog `prod`, "to test with real data". The data owners object.

What should you change?

- A. Mock every Databricks call so that the integration tests become unit tests.
- B. Ask the business users to run the tests as user acceptance testing.
- C. Run the integration tests in a dedicated test catalog or schema, after deploying to the test target.
- D. Run the tests with read-only grants on `prod`.

### Q40
Adventure Works must query the tables of a Microsoft Fabric Lakehouse from Azure Databricks without copying the data. Access must be governed by Unity Catalog, and authentication must not use a secret.

What should you implement?

- A. Mount the OneLake path with `dbutils.fs.mount` and a service principal secret.
- B. A nightly ADF Copy activity from the Lakehouse to ADLS Gen2, then Auto Loader
- C. An open sharing recipient for the Fabric tenant
- D. Catalog federation to OneLake with an Access Connector, queried from Databricks Runtime 18.0 or later in Standard access mode

### Q41
You must list the orders whose `customer_id` does not exist in `dim_customer`. The column `dim_customer.customer_id` contains a few NULL values. The following query returns no rows, although orphan orders exist:

```sql
SELECT * FROM orders
WHERE customer_id NOT IN (SELECT customer_id FROM dim_customer)
```

Which query should you use?

- A. `SELECT o.* FROM orders o LEFT ANTI JOIN dim_customer d ON o.customer_id = d.customer_id`
- B. `SELECT o.* FROM orders o LEFT SEMI JOIN dim_customer d ON o.customer_id = d.customer_id`
- C. `SELECT customer_id FROM orders EXCEPT SELECT * FROM dim_customer`
- D. `SELECT o.* FROM orders o INNER JOIN dim_customer d ON o.customer_id <> d.customer_id`

### Q42
Azure Data Factory drops millions of JSON files a day into ADLS Gen2, and their schema changes from time to time. Dashboards are refreshed every four hours. A Python team must load the files into a bronze Delta table at the lowest compute cost.

What should you use?

- A. An Auto Loader stream that runs continuously with `trigger(processingTime="1 minute")`
- B. An Auto Loader stream with `trigger(availableNow=True)`, run by a job scheduled every four hours
- C. An Auto Loader stream with `trigger(once=True)`, run by a job scheduled every four hours
- D. `spark.read.json()` on the whole folder, then `mode("overwrite")`, every four hours

### Q43
Woodgrove Bank runs stable classic workloads 24/7 on Azure Databricks. Finance considers a pre-purchase of Databricks commit units (DBCU).

Which statement is correct?

- A. The pre-purchase reduces both the DBU cost and the cost of the Azure VMs.
- B. The pre-purchase can be cancelled at any time without a fee.
- C. The pre-purchase covers DBU consumption only, for one or three years, and can be neither cancelled nor exchanged.
- D. The pre-purchase applies only to serverless compute.

### Q44
The column `email` of `prod.crm.customers` must show clear values to the account group `grp-hr` and `***` to everyone else. The rule applies to this table only.

Which two actions should you perform? *Each correct answer presents part of the solution. Choose two.*

- A. Create a function `sec.mask_email(email STRING)` that returns `CASE WHEN is_account_group_member('grp-hr') THEN email ELSE '***' END`.
- B. Run `ALTER TABLE prod.crm.customers ALTER COLUMN email SET MASK sec.mask_email`.
- C. Run `GRANT SELECT (email) ON TABLE prod.crm.customers TO grp-hr`.
- D. Create a view on the table and run `ALTER VIEW ... ALTER COLUMN email SET MASK sec.mask_email`.
- E. Create a function that tests membership with `is_member('grp-hr')` on a workspace-local group.

### Q45
An Azure DevOps release stage deploys a Declarative Automation Bundle to the `prod` target, then runs the job `sales_daily`. The Databricks CLI is installed on the agent and authenticated.

**Put the steps in order.** Select the four commands you need and arrange them in the correct order.

- A. `databricks bundle deploy -t prod --auto-approve`
- B. `databricks bundle validate -t prod`
- C. `databricks bundle run -t prod sales_daily`
- D. `databricks bundle plan -t prod`
- E. `databricks bundle init`
- F. `POST /api/2.0/bundles/deploy`

### Q46
At Woodgrove Bank, an admin created `/Workspace/.genie_workspace_instructions.md` to define "NBI = net banking income" and shared it with all users with CAN VIEW. The definition works in Genie One chat conversations. However, users of the Genie Agent "Retail KPIs" report that the agent ignores it.

What should you do?

- A. Share the file with CAN MANAGE instead of CAN VIEW.
- B. Add the definition to the instructions of the Genie Agent itself, as a text instruction or an SQL example.
- C. Copy the file into the home folder of every user.
- D. Wait 24 hours for the instructions to propagate.

### Q47
The fact table `fact_sales` stores `customer_id` (the natural key). It is joined to the SCD type 2 dimension `dim_customer` on `customer_id` only. For customers who moved between regions, the revenue is counted several times. The business wants revenue by the region the customer belonged to **at the time of the sale**.

What should you do?

- A. Store the surrogate key of the dimension version valid at the time of the sale in `fact_sales`, and join on that key.
- B. Add `SELECT DISTINCT` to the reporting query.
- C. Filter the dimension on `is_current = true` before the join.
- D. Convert `dim_customer` to SCD type 1.

### Q48
An Azure Data Factory pipeline starts a six-task Lakeflow job with the **Job** activity. Last night, task 5 failed because of a bug, which is now fixed; tasks 1 to 4 succeeded and took four hours. The operator then used **Rerun from failed activity** in ADF, and the whole job ran again.

Next time, how should the operator recover in the least time?

- A. Use Rerun from failed activity in ADF again, with a retry policy on the Job activity.
- B. Use **Run now** on the job in Azure Databricks.
- C. Use **Repair run** on the failed job run in Azure Databricks.
- D. Replace the Job activity with six Notebook activities in ADF.

### Q49
An Azure DevOps pipeline uses an Azure Resource Manager service connection with workload identity federation, and runs `databricks bundle deploy -t prod` in an `AzureCLI@2` task. `az account show` works, but the deployment fails with an authorization error from the Azure Databricks workspace. You need to follow the principle of least privilege.

What should you do?

- A. Assign the Contributor role on the Azure Databricks workspace resource to the service principal.
- B. Create a personal access token for a developer and store it as a pipeline variable.
- C. Set `useGlobalConfig: false` in the `AzureCLI@2` task.
- D. Add the service principal of the service connection to the Azure Databricks workspace, and give it the permissions the deployment needs.

### Q50
Three days ago, an engineer dropped the **managed** table `sales_prod.silver.returns` by mistake. You need to recover it with its data.

What should you do?

- A. Run `UNDROP TABLE sales_prod.silver.returns`.
- B. Run `RESTORE TABLE sales_prod.silver.returns TO VERSION AS OF` the last version.
- C. Create an external table on the ADLS path of the former managed table.
- D. Nothing can be done: a managed table is deleted immediately with its files.

---

## Corrigé

| Q | Réponse | Domaine | Topic |
|---|---|---|---|
| 1 | C | Environnement | 01 |
| 2 | A | Prepare and process | 03 |
| 3 | D | Deploy and maintain | 05 |
| 4 | D | Sécurité et gouvernance | 02 |
| 5 | B | Prepare and process | 04 |
| 6 | A | Deploy and maintain | 06 |
| 7 | B | Environnement | 01 |
| 8 | C | Prepare and process | 03 |
| 9 | B → D → A → E → C | Sécurité et gouvernance | 02 |
| 10 | B | Deploy and maintain | 05 |
| 11 | B | Prepare and process | 04 |
| 12 | B | Deploy and maintain | 06 |
| 13 | A | Environnement | 01 |
| 14 | C | Prepare and process | 03 |
| 15 | A | Sécurité et gouvernance | 02 |
| 16 | C | Deploy and maintain | 06 |
| 17 | A | Deploy and maintain | 05 |
| 18 | D | Prepare and process | 04 |
| 19 | D | Environnement | 01 |
| 20 | No | Sécurité et gouvernance | 02 |
| 21 | Yes | Sécurité et gouvernance | 02 |
| 22 | No | Sécurité et gouvernance | 02 |
| 23 | A | Prepare and process | 03 |
| 24 | A, C | Deploy and maintain | 06 |
| 25 | C | Deploy and maintain | 05 |
| 26 | B | Environnement | 01 |
| 27 | D | Prepare and process | 04 |
| 28 | A, C | Prepare and process | 03 |
| 29 | D | Deploy and maintain | 06 |
| 30 | C | Sécurité et gouvernance | 02 |
| 31 | B | Deploy and maintain | 05 |
| 32 | A | Environnement | 01 |
| 33 | Yes | Prepare and process | 04 |
| 34 | No | Prepare and process | 04 |
| 35 | No | Prepare and process | 04 |
| 36 | B | Prepare and process | 03 |
| 37 | D | Deploy and maintain | 06 |
| 38 | C | Sécurité et gouvernance | 02 |
| 39 | C | Deploy and maintain | 05 |
| 40 | D | Environnement | 01 |
| 41 | A | Prepare and process | 04 |
| 42 | B | Prepare and process | 03 |
| 43 | C | Deploy and maintain | 06 |
| 44 | A, B | Sécurité et gouvernance | 02 |
| 45 | B → D → A → C | Deploy and maintain | 05 |
| 46 | B | Environnement | 01 |
| 47 | A | Prepare and process | 03 |
| 48 | C | Deploy and maintain | 06 |
| 49 | D | Deploy and maintain | 05 |
| 50 | A | Environnement | 01 |

Répartition des bonnes réponses (39 questions à réponse unique) : A = 10 · B = 10 · C = 10 · D = 9.

Questions sur le **delta Azure** et le vocabulaire Microsoft : 1, 2, 6, 7, 8, 9, 10, 12, 15, 20, 21, 22, 23, 26, 27, 28, 29, 30, 38, 40, 46, 48, 49, soit **23 / 50 (46 %)**.

---

## Explications

### Q1 — C
Dans le programme, *warehouse* désigne le **SQL warehouse**. Le serverless démarre vite et ne demande aucune administration de l'infrastructure. Une vue matérialisée exige un warehouse **pro ou serverless**.
A est faux : un all-purpose sert aux notebooks, pas à Power BI et au SQL des analystes. B est faux : un warehouse classic refuse `CREATE MATERIALIZED VIEW`. D est faux : le job compute exécute des jobs planifiés, pas des requêtes interactives.
https://learn.microsoft.com/en-us/azure/databricks/views/materialized

### Q2 — A
Le connecteur Azure Databricks Delta Lake ne fait de copie directe que depuis Blob Storage ou ADLS Gen2, en Parquet, CSV ou Avro. Pour toute autre source, on active la **staged copy** : ADF dépose d'abord les données dans un stockage intermédiaire.
B est faux : la base on-premises n'est joignable que par le self-hosted IR. C est faux : le connecteur exige un **cluster** Azure Databricks. D va contre la règle Microsoft : ADF copie et orchestre, la transformation se fait dans Databricks.
https://learn.microsoft.com/en-us/azure/data-factory/connector-azure-databricks-delta-lake

### Q3 — D
**At least one failed** lance la tâche dès qu'une dépendance a échoué. Quand la condition n'est pas remplie, la tâche est marquée *Excluded* et ne s'exécute pas. C'est l'équivalent du chemin *Upon Failure* d'ADF.
A lancerait la tâche à chaque run, même quand tout réussit. B exige que les trois chargements échouent. C fait l'inverse de la demande : la tâche tourne quand aucune dépendance n'a échoué.
https://learn.microsoft.com/en-us/azure/databricks/jobs/run-if

### Q4 — D
`MANAGE` permet de gérer les droits, la propriété et la suppression d'un objet **sans en lire les données**. Accordé sur le schéma, il couvre les tables présentes et futures. `USE CATALOG` est nécessaire pour atteindre le schéma.
A est faux : `ALL PRIVILEGES` n'inclut **pas** `MANAGE` et donne `SELECT`. B est trop large : le propriétaire du catalogue a tous les droits sur tout le catalogue, lecture comprise. C permet seulement de découvrir les objets et de demander l'accès.
https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/access-control/privileges-reference

### Q5 — B
`dropDuplicatesWithinWatermark` (DBR 13.3 LTS+) dédoublonne sur `event_id` même si d'autres champs, comme l'heure d'arrivée, diffèrent. Le watermark borne l'état. Il doit dépasser l'écart maximal entre deux doublons : 10 minutes couvrent les 5 minutes de l'énoncé.
A et C gardent un état qui grossit indéfiniment ; de plus, C compare des lignes entières, qui diffèrent ici par l'heure d'arrivée. D est faux : une `PRIMARY KEY` est **informative** et ne bloque aucun doublon.
https://learn.microsoft.com/en-us/azure/databricks/structured-streaming/watermarks

### Q6 — A
Dans les tables `Databricks*`, `RequestParams` est une **chaîne JSON**. On la convertit avec `parse_json`, puis on extrait le champ avec `tostring()`.
B est faux : la catégorie `jobs` alimente bien `DatabricksJobs`, même si Databricks recommande `system.access.audit` pour un audit complet. C est faux : la latence typique est d'environ **15 minutes**. D est faux : l'action d'un run en échec s'appelle `runFailed`.
https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/databricksjobs

### Q7 — B
*Shared compute* = mode d'accès **Standard** (ex-Shared). Ce mode ne prend en charge ni R ni CRAN. Le mode **Dedicated** peut être attribué à un groupe, ce qui permet aux quatre ingénieurs de partager le cluster tout en utilisant R.
A et C sont faux : le mode Standard refuse R, init script ou non. D est un mode legacy, sans Unity Catalog.
https://learn.microsoft.com/en-us/azure/databricks/compute/configure

### Q8 — C
**Event Hubs Capture** écrit les événements en fichiers **Avro** dans ADLS Gen2. Ces fichiers restent disponibles au-delà de la rétention de l'event hub. Auto Loader les relit avec `cloudFiles.format = avro`. Capture est payant en Standard et inclus en Premium et Dedicated.
A est faux : la rétention maximale est de **7 jours** en Standard (90 jours en Premium et Dedicated). B ne relit que ce qui reste dans la rétention. D est faux : un consumer group ne prolonge pas la rétention.
https://learn.microsoft.com/en-us/azure/event-hubs/event-hubs-capture-overview

### Q9 — B → D → A → E → C
La chaîne sans secret est la suivante :
1. l'Access Connector porte la managed identity ;
2. on donne à cette identité le rôle *Storage Blob Data Contributor* sur le compte ;
3. on crée la storage credential *Azure Managed Identity* ;
4. on crée l'external location ;
5. on accorde les grants Unity Catalog.

F est faux : une clé de compte est un secret à faire tourner, et elle contourne Unity Catalog. G est faux : les montages sont un pattern legacy, contraire à Unity Catalog.
https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-storage/azure-managed-identities

### Q10 — B
Un file arrival trigger ne réagit qu'aux **nouveaux** fichiers. Écraser un fichier du même nom ne déclenche rien quand l'emplacement n'a pas les file events. ADF doit donc écrire un nom unique à chaque export.
A est faux : le trigger accepte un **volume** comme une external location. C est faux : le trigger vérifie les nouveaux fichiers environ **chaque minute**. D est hors sujet : aucun run n'est déclenché.
https://learn.microsoft.com/en-us/azure/databricks/jobs/file-arrival-triggers

### Q11 — B
`UNION` vaut `UNION DISTINCT` par défaut et supprime les lignes identiques. `UNION ALL` conserve toutes les lignes.
A garde seulement les lignes présentes des deux côtés. C est le comportement actuel, qui perd des lignes. D garde seulement les lignes de la première table absentes de la seconde.
https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-qry-select-setops

### Q12 — B
Sans **diagnostic setting** sur la ressource `Microsoft.Databricks/workspaces`, rien n'arrive dans Log Analytics : la table `DatabricksJobs` n'existe pas et l'alerte n'a aucune donnée à lire. Le plan Premium est bien requis, et il est déjà en place ici.
A ajoute seulement le texte des commandes à des logs qui n'arrivent pas. C est le rôle de la Logs Ingestion API, qui sert aux logs applicatifs custom. D change la fréquence des notifications, pas l'absence de données.
https://learn.microsoft.com/en-us/azure/databricks/admin/account-settings/audit-log-delivery

### Q13 — A
Photon est coché par défaut **dans l'interface**. Par l'API, il faut le demander explicitement avec `runtime_engine: PHOTON`.
B est faux : le runtime ML sert au GPU et au ML, et il impose le mode Dedicated. C est faux : le mode d'accès n'active pas Photon. D est faux : l'autoscaling local storage est déjà actif d'office sur Azure, et il ne concerne que le disque local.
https://learn.microsoft.com/en-us/azure/databricks/compute/photon

### Q14 — C
**AUTO CDC** applique un flux de changements : `KEYS` identifie la ligne, `SEQUENCE BY` remet les événements dans l'ordre et `APPLY AS DELETE WHEN` traite les suppressions. Le stockage en SCD type 1 garde l'état courant.
A ne traite ni l'ordre ni les deletes. B est faux : `skipChangeCommits` **ignore** les changements au lieu de les appliquer. D applique les événements dans l'ordre d'arrivée, donc faux quand ils arrivent en désordre.
https://learn.microsoft.com/en-us/azure/databricks/ldp/cdc

### Q15 — A
Les événements Delta Sharing (`deltaSharing*`) ne sont visibles que dans la table système **`system.access.audit`**. Ils ne passent pas par les diagnostic settings Azure.
B est faux : les verbose audit logs ajoutent le texte des commandes, pas les événements de partage. C est faux : Event Hubs est une autre destination des mêmes diagnostic settings, donc sans ces événements. D est faux : l'IP access list restreint l'accès, elle ne journalise rien.
https://learn.microsoft.com/en-us/azure/databricks/opensharing/audit-logs

### Q16 — C
On ne gère jamais les fichiers d'une table Delta avec une règle de **lifecycle** : elle supprimerait des fichiers encore référencés et corromprait les tables. Pour les tables externes, on planifie un `VACUUM` et on règle `delta.deletedFileRetentionDuration`.
A est faux : Delta référence encore d'anciens fichiers, quel que soit leur âge. B est faux : le soft delete ne répare rien, il facture les fichiers supprimés pendant sa rétention. D est faux : Predictive Optimization ne couvre que les tables **managées** UC.
https://learn.microsoft.com/en-us/azure/databricks/tables/operations/vacuum

### Q17 — A
Un pipeline n'envoie que des notifications **e-mail**. Pour Teams, on lance le pipeline depuis un **job**, dont la notification d'échec vise une destination système Teams. Ces destinations sont créées par un admin, au plus 3 par type d'événement.
B est faux : un webhook n'est pas une adresse e-mail. C est faux : le mode continu ne crée aucune notification Teams. D est faux : cette option n'existe pas dans les réglages du pipeline.
https://learn.microsoft.com/en-us/azure/databricks/jobs/notifications

### Q18 — D
`MERGE` exige au plus **une ligne source** par ligne cible. On dédoublonne donc la source en gardant la dernière version de chaque client.
A ajoute un `DELETE` sans régler les correspondances multiples. B crée des doublons dans la cible et n'est pas rejouable. C traite une différence de colonnes, pas de lignes.
https://learn.microsoft.com/en-us/azure/databricks/delta/merge

### Q19 — D
Sur serverless, les dépendances se déclarent dans l'**environnement** de la tâche (`environment_key`). Un volume UC est une source recommandée pour une wheel.
A est faux : les bibliothèques de compute concernent le compute classique. B est faux : le serverless n'accepte pas d'init script. C est faux : DBFS est déprécié comme source de bibliothèques.
https://learn.microsoft.com/en-us/azure/databricks/libraries/

### Q20 — No
Un secret scope adossé à Key Vault exige le modèle **Vault access policy**. Sur un vault en Azure RBAC, la création échoue, et l'équipe sécurité refuse de changer le modèle.
https://learn.microsoft.com/en-us/azure/databricks/security/secrets/workspace-secret-scopes

### Q21 — Yes
Une **service credential** UC donne à Python un credential Azure SDK, sans secret, par `getServiceCredentialsProvider()` (DBR 16.2+, privilège `ACCESS`). Le rôle *Key Vault Secrets User* fonctionne avec Azure RBAC, et le secret reste dans Key Vault. Seul un account admin crée une service credential à base de managed identity, ce que fait la solution.
https://learn.microsoft.com/en-us/azure/databricks/connect/unity-catalog/cloud-services/use-service-credentials

### Q22 — No
Le secret serait copié hors de Key Vault, ce que l'objectif interdit. Il faudrait aussi le mettre à jour à la main à chaque rotation.
https://learn.microsoft.com/en-us/azure/databricks/security/secrets/

### Q23 — A
Event Hubs se lit par son **endpoint Kafka** : `<namespace>.servicebus.windows.net:9093`, et l'event hub sert de topic. Avec `databricks.serviceCredential` (DBR 16.1+), on n'ajoute **aucune** option SASL.
B est faux : on ne combine pas une service credential avec des options `kafka.sasl.*`, et la chaîne de connexion est un secret. C est faux : les service credentials s'utilisent avec le connecteur Kafka (`databricks.serviceCredential`), et le format `eventhubs` vient d'une bibliothèque tierce, absente du runtime. D est faux deux fois : le port est **9093**, et le topic est l'event hub, pas le namespace.
https://learn.microsoft.com/en-us/azure/databricks/connect/streaming/kafka/authentication

### Q24 — A, C
Un spill réparti sur toutes les tâches signale un manque de mémoire par partition. Deux leviers : plus de partitions, pour que chacune soit plus petite, et plus de mémoire par cœur, avec la famille E des VM Azure.
B est faux : un restart ne règle pas un spill. D est faux : rien n'indique un skew, puisque le maximum est proche de la médiane. E est faux : un cache ajoute de la pression mémoire.
https://learn.microsoft.com/en-us/azure/databricks/optimizations/spark-ui-guide/

### Q25 — C
Dans un Git folder, on commit et on pousse la branche. La **pull request** se crée, se relit et se fusionne **chez le provider**, ici Azure DevOps Repos.
A contourne la revue, et `main` est protégée. B est faux : un bundle déploie des ressources, il ne crée pas de PR. D est faux : un Git folder ne crée pas de pull request.
https://learn.microsoft.com/en-us/training/modules/implement-development-lifecycle-processes-in-azure-databricks/3-manage-branching-pull-requests-conflicts

### Q26 — B
**CAN USE** permet d'exécuter des requêtes sur le warehouse, sans le modifier. Pour lire une table, il faut aussi les grants UC.
A permet aussi de démarrer le warehouse et d'exécuter des requêtes, mais il ajoute la vue des requêtes de tous les utilisateurs et l'onglet Monitoring : c'est plus que nécessaire. C donne la gestion complète du warehouse. D est un niveau de permission des clusters, pas des warehouses.
https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/

### Q27 — D
Un contrôle d'unicité porte sur **plusieurs lignes**. On le fait avec une agrégation, ici une MV de validation, couplée à une expectation **FAIL UPDATE**. La règle Microsoft : ADF orchestre et copie, Databricks transforme et valide, sans doubler les règles dans deux outils.
A est faux : une `PRIMARY KEY` ne bloque rien. B est faux : un `CHECK` n'accepte ni agrégat ni fenêtre. C double la règle et ne fait pas échouer l'update.
https://learn.microsoft.com/en-us/azure/databricks/ldp/expectations

### Q28 — A, C
L'**identité managée** de la factory remplace le PAT (A). `instancePoolId` démarre les job clusters à partir d'un pool, donc plus vite (C).
B est faux : c'est toujours un PAT, même rangé dans Key Vault. D est faux : un cluster interactif partagé n'est plus un job cluster isolé par run, et la doc recommande des nouveaux clusters pour la fiabilité. E est faux : le self-hosted IR copie depuis un réseau privé, mais l'activité Databricks est dispatchée par l'Azure IR.
https://learn.microsoft.com/en-us/azure/data-factory/compute-linked-services

### Q29 — D
La suppression d'une ressource Azure apparaît dans l'**activity log**. Une **activity log alert**, sans état, notifie à chaque occurrence par un action group.
A est faux : les diagnostic logs couvrent l'activité dans le workspace, pas la suppression de la ressource ARM. B est faux : une métrique ne signale pas une opération de gestion. C est faux : un workspace supprimé ne peut plus exécuter cette alerte, et la suppression de la ressource est une opération Azure, pas un événement Databricks.
https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-types

### Q30 — C
Le destinataire a un metastore Unity Catalog : le partage **Databricks-to-Databricks**, par son *sharing identifier*, n'échange aucun secret.
A et B sont faits pour un destinataire sans Databricks ; de plus, A transmet un bearer token. D est faux : les utilisateurs d'un autre metastore ne sont pas des principals du vôtre.
https://learn.microsoft.com/en-us/azure/databricks/opensharing/create-recipient

### Q31 — B
Sur serverless, l'**auto-optimisation des retries** est activée par défaut et peut relancer la tâche. Un `INSERT INTO` relancé crée des doublons. Il faut rendre l'écriture idempotente ou désactiver l'auto-optimisation pour cette tâche.
A est faux : la file d'attente retarde un run, elle ne rejoue pas une tâche. C est faux : `max_concurrent_runs = 1` empêche justement deux runs simultanés. D est faux : Photon n'a aucun mécanisme de retry.
https://learn.microsoft.com/en-us/azure/databricks/jobs/configure-task

### Q32 — A
Pour placer une managed location sur une external location, il faut `CREATE MANAGED STORAGE` sur cette external location, en plus de `CREATE CATALOG`.
B est faux : l'accès au stockage passe par la storage credential, pas par un rôle Azure donné à l'utilisateur. C sert aux volumes externes. D donnerait bien le droit, mais c'est contraire au moindre privilège.
https://learn.microsoft.com/en-us/azure/databricks/catalogs/create-catalog

### Q33 — Yes
`ON VIOLATION DROP ROW` écarte les lignes invalides, laisse le pipeline continuer et compte les rejets dans les métriques de qualité.
https://learn.microsoft.com/en-us/azure/databricks/ldp/expectations

### Q34 — No
`FAIL UPDATE` fait échouer l'update du flow, donc le pipeline ne continue pas. Cette action ne produit pas non plus de métriques.
https://learn.microsoft.com/en-us/azure/databricks/ldp/expectations

### Q35 — No
Sans clause, l'expectation est en mode **warn** : les lignes invalides sont comptées, mais elles sont **écrites** en silver.
https://learn.microsoft.com/en-us/azure/databricks/ldp/expectations

### Q36 — B
`CREATE OR REPLACE TABLE ... AS` remplace données et schéma de façon atomique. Il conserve l'historique Delta, les grants, les row filters et les column masks.
A perd l'historique et les grants, et la table manque entre les deux instructions. C est incrémental : il ajoute seulement les nouveaux fichiers et n'efface pas les lignes de la veille, donc il ne remplace pas le snapshot. D ajoute les lignes au lieu de remplacer la table.
https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-ddl-create-table-using

### Q37 — D
Sur serverless, il n'y a pas de Spark UI : le diagnostic passe par le **query profile**, ouvert avec *See performance* sous la cellule, et par ses performance insights.
A est faux : l'onglet Metrics n'existe pas pour le serverless. B est faux : ces logs couvrent des événements de gestion, pas l'exécution d'une requête. C est faux : les logs du driver ne montrent pas la répartition des tâches d'une étape.
https://learn.microsoft.com/en-us/azure/databricks/sql/user/queries/query-profile

### Q38 — C
Lancer un job en tant que service principal exige le rôle **Service principal: User** sur ce SP. C'est le minimum.
A et B donnent bien plus que nécessaire : administrer le workspace, ou gérer le SP lui-même. D est faux : la permission sur le job ne donne pas le droit d'utiliser l'identité du SP.
https://learn.microsoft.com/en-us/azure/databricks/admin/users-groups/service-principals

### Q39 — C
Les tests d'intégration tournent sur de vraies ressources Databricks, mais dans un **catalogue ou un schéma de test**, jamais sur la production.
A est faux : un test unitaire ne vérifie plus l'intégration entre composants. B confond l'UAT, faite par les métiers sur des critères métier, avec les tests techniques. D est faux : un test d'intégration qui écrit échouerait, et il lirait toujours la production.
https://learn.microsoft.com/en-us/training/modules/implement-development-lifecycle-processes-in-azure-databricks/4-implement-testing-strategy

### Q40 — D
La **catalog federation** vers OneLake lit les tables Fabric sur place, avec la gouvernance UC. L'authentification passe par un Access Connector (managed identity), sur DBR 18.0+ en mode Standard.
A est faux : un montage avec secret est un pattern legacy, hors Unity Catalog. B copie les données. C est faux : Delta Sharing partage **depuis** Databricks, il ne lit pas un Lakehouse Fabric.
https://learn.microsoft.com/en-us/azure/databricks/query-federation/onelake

### Q41 — A
`LEFT ANTI JOIN` renvoie les lignes de gauche sans correspondance à droite, et les NULL de la dimension ne le perturbent pas. `NOT IN` renvoie un résultat vide dès que la sous-requête contient un NULL.
B renvoie l'inverse : les commandes **avec** client. C compare des lignes entières, par position, et les deux côtés n'ont pas les mêmes colonnes. D produit un quasi-produit cartésien.
https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/sql-ref-syntax-qry-select-join

### Q42 — B
Pour une fraîcheur de quatre heures, un stream **`availableNow`** planifié traite tout ce qui est arrivé, puis s'arrête. On garde ainsi Auto Loader (incrémental, évolution de schéma) sans payer un compute allumé en permanence.
A garde le compute allumé en continu pour rien. C est faux : `once` est **déprécié** au profit d'`availableNow`. D relit tous les fichiers à chaque exécution et perd l'incrémental.
https://learn.microsoft.com/en-us/training/modules/ingest-data-into-unity-catalog/6-ingest-data-spark-structured-streaming

### Q43 — C
Le préachat de **DBCU** porte sur 1 ou 3 ans. Il réduit uniquement le coût des **DBU**, sur tous les workloads, et il n'est ni annulable ni échangeable.
A est faux : les VM restent facturées par Azure. B est faux : le préachat n'est pas annulable. D est faux : il couvre tous les workloads.
https://learn.microsoft.com/en-us/azure/cost-management-billing/reservations/prepay-databricks-reserved-capacity

### Q44 — A, B
Un **column mask** est une UDF (A), posée sur la colonne avec `ALTER TABLE ... ALTER COLUMN ... SET MASK` (B). `is_account_group_member` teste un groupe de **compte**.
C est faux : Unity Catalog n'a pas de grant au niveau colonne. D est faux : on ne pose pas de masque sur une vue. E est faux : Unity Catalog travaille avec les groupes de compte, pas avec les groupes locaux d'un workspace.
https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/filters-and-masks/

### Q45 — B → D → A → C
La séquence de déploiement en CI :
1. `validate` vérifie la configuration ;
2. `plan` montre les changements ;
3. `deploy --auto-approve` déploie sans attendre de confirmation ;
4. `run` lance le job.

E est faux : `init` crée un nouveau projet de bundle, il ne sert pas au déploiement. F est faux : il n'existe pas d'endpoint REST documenté qui déploie un bundle.
https://learn.microsoft.com/en-us/azure/databricks/dev-tools/ci-cd/azure-devops

### Q46 — B
Le fichier d'instructions de workspace ne s'applique qu'au **chat Genie One**. Un Genie Agent a ses propres instructions : texte, exemples SQL, fonctions.
A est faux : CAN VIEW est le partage attendu pour ce fichier. C est faux : l'emplacement du fichier est fixé. D est faux : les instructions s'appliquent en environ 30 secondes, et jamais aux Genie Agents.
https://learn.microsoft.com/en-us/azure/databricks/genie-one/workspace-instructions

### Q47 — A
En SCD 2, chaque version de client a sa **clé de substitution**. Le fait doit porter la clé de la version valide au moment de la vente. Joindre sur la clé naturelle seule multiplie les lignes.
B masque le symptôme sans rattacher la bonne version. C réattribue tout le passé à la région actuelle. D perd l'historique exigé par le métier.
https://learn.microsoft.com/en-us/training/modules/design-implement-data-modeling-unity-catalog/7-implement-slowly-changing-dimension-type-2

### Q48 — C
*Rerun from failed activity* relance l'**activité** ADF, donc tout le job Databricks. **Repair run** ne relance que les tâches non réussies et leurs dépendantes, avec le code actuel.
A relancerait encore les six tâches. B lance un run complet. D déplace l'orchestration dans ADF, ce que Microsoft ne recommande pas, et ne réutilise pas les tâches déjà réussies.
https://learn.microsoft.com/en-us/azure/databricks/jobs/repair-job-failures

### Q49 — D
La service connection authentifie le service principal auprès d'Azure. Databricks refuse pourtant tant que ce SP n'est pas **ajouté au workspace** avec les permissions utiles.
A fonctionnerait, mais un SP Contributor sur le workspace en devient **admin**, ce qui est contraire au moindre privilège. B réintroduit un secret lié à une personne. C ne change rien à l'autorisation.
https://learn.microsoft.com/en-us/azure/databricks/dev-tools/ci-cd/azure-devops

### Q50 — A
Une table managée supprimée reste récupérable **7 jours** avec `UNDROP TABLE`.
B est faux : `RESTORE` agit sur une table qui existe encore. C est faux : l'accès par chemin aux tables managées n'est pas supporté. D est faux : les fichiers sont supprimés après la période de récupération, pas immédiatement.
https://learn.microsoft.com/en-us/azure/databricks/tables/managed

---

## Barème par domaine

| Domaine | Questions | Nb | Mon score |
|---|---|---|---|
| 1. Environnement (*Set up and configure*) — 15–20 % | 1, 7, 13, 19, 26, 32, 40, 46, 50 | 9 | __ / 9 |
| 2. Sécurité et gouvernance (*Secure and govern UC*) — 15–20 % | 4, 9, 15, 20, 21, 22, 30, 38, 44 | 9 | __ / 9 |
| 3. Prepare and process data — 30–35 % | Topic 03 : 2, 8, 14, 23, 28, 36, 42, 47 · topic 04 : 5, 11, 18, 27, 33, 34, 35, 41 | 16 | __ / 16 |
| 4. Deploy and maintain — 30–35 % | Topic 05 : 3, 10, 17, 25, 31, 39, 45, 49 · topic 06 : 6, 12, 16, 24, 29, 37, 43, 48 | 16 | __ / 16 |
| **Total** | | **50** | **__ / 50** (objectif ≥ 40) |

**Lecture du résultat** :
- Tout domaine sous 70 % devient la priorité des jours qui restent avant le 13 août. Relis d'abord la section « Pièges d'examen » du topic concerné.
- Si le total est sous 80 %, envisage de décaler la date. Le report est gratuit jusqu'à 24 h avant l'examen (voir [todo.md](todo.md)).
- Recopie chaque erreur dans la fiche d'erreurs de [suivi.md](suivi.md), avec la règle en une ligne. Exemple : « Écraser un fichier ne déclenche pas un file arrival trigger ».
