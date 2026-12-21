# Examen blanc — Databricks DE Associate

> 45 questions · 90 minutes · conditions réelles : pas de doc, chrono lancé. Visé : ≥ 80 %.
> Reporter le score par section dans [suivi.md](suivi.md).

Calé sur le guide officiel du 6 août 2026 (même pondération que l'examen). Questions en anglais comme le jour J. Corrigé et explications en fin de fichier : ne scrolle pas avant d'avoir fini.

---

## Questions

### Q1

A data engineer runs the following PySpark code to build a silver table from a bronze table:

```python
from pyspark.sql import functions as F

bronze = spark.read.table("main.bronze.orders")

silver = (bronze
    .na.drop(subset=["order_id"])
    .fillna({"discount": 0})
    .withColumn("order_ts", F.to_timestamp("order_ts"))
    .withColumn("amount", F.col("amount").cast("decimal(10,2)")))

silver.write.mode("overwrite").saveAsTable("main.silver.orders")
```

Which statement correctly describes the result?

- A. Rows with a null `order_id` are removed, null `discount` values become 0, and the result is written as a Unity Catalog managed Delta table `main.silver.orders`.
- B. Rows containing a null value in any column are removed, and the result is written as a Unity Catalog managed Delta table `main.silver.orders`.
- C. `fillna` replaces every `discount` value equal to 0 with null, and `saveAsTable` registers an external table.
- D. Only the `order_id` column is kept, and `saveAsTable` writes Parquet files without registering a table in Unity Catalog.

### Q2

A Lakeflow Job has two ingestion tasks, `ingest_a` and `ingest_b`, that run in parallel. A third task, `cleanup`, drops temporary staging tables. `cleanup` must run once both ingestion tasks have finished, **whether they succeeded or failed**.

Which "Run if" dependency should be configured on `cleanup`?

- A. All succeeded
- B. At least one failed
- C. All done
- D. None failed

### Q3

A data engineer loads CSV files with this statement, scheduled daily:

```sql
COPY INTO main.bronze.invoices
FROM 's3://acme-landing/invoices/'
FILEFORMAT = CSV
FORMAT_OPTIONS ('header' = 'true')
COPY_OPTIONS ('mergeSchema' = 'true');
```

After someone accidentally deletes all rows from `main.bronze.invoices`, the engineer re-runs the statement to reload every file still present in the source path. The command succeeds but inserts 0 rows.

What explains this, and how can the engineer reload the files?

- A. `mergeSchema` blocks reloads when the table is empty; set it to `'false'` and re-run.
- B. `COPY INTO` is idempotent and skips files it has already loaded; add `'force' = 'true'` to `COPY_OPTIONS` to load them again.
- C. `COPY INTO` only reads files modified after the table's last commit; touch the files in S3 to update their timestamps.
- D. Deleted rows are still in the transaction log; run `VACUUM` on the table before re-running `COPY INTO`.

### Q4

A Lakeflow Job runs as the service principal `sp-etl`. An administrator ran:

```sql
GRANT SELECT ON TABLE main.sales.orders TO `sp-etl`;
```

The job still fails with a `PERMISSION_DENIED` error when reading `main.sales.orders`. No other grants exist for `sp-etl`.

What is the most likely cause?

- A. Service principals cannot be granted privileges in Unity Catalog; the job must run as a user.
- B. `sp-etl` also needs `MODIFY` on the table to read it from a job.
- C. `sp-etl` must be the owner of the table.
- D. `sp-etl` also needs `USE CATALOG` on `main` and `USE SCHEMA` on `main.sales`.

### Q5

A nightly PySpark ETL job must run with a compute-scoped init script that installs a proprietary native driver, and with a cluster policy mandated by the platform team. The team wants the most appropriate and cost-efficient compute for this automated workload.

Which compute should they use?

- A. Serverless compute for jobs
- B. Classic jobs compute defined in the job, created for the run and terminated afterwards
- C. A shared all-purpose cluster that stays on so the job starts faster
- D. A serverless SQL warehouse

### Q6

A team deploys this bundle configuration (`databricks.yml`):

```yaml
bundle:
  name: sales_etl

variables:
  catalog:
    description: Target catalog
    default: dev_catalog

targets:
  dev:
    default: true
  prod:
    variables:
      catalog: prod_catalog

resources:
  jobs:
    nightly:
      name: nightly-${var.catalog}
```

The CI pipeline runs `databricks bundle deploy -t prod`. No `--var` option is passed and no `BUNDLE_VAR_*` environment variable is set.

What is the name of the deployed job?

- A. `nightly-dev_catalog`
- B. `nightly-${var.catalog}`, because variables are only resolved at run time
- C. `nightly-prod_catalog`
- D. The deployment fails because a variable cannot have both a default and a target value.

### Q7

An Auto Loader stream ingests JSON events. No schema is provided:

```python
(spark.readStream.format("cloudFiles")
    .option("cloudFiles.format", "json")
    .option("cloudFiles.schemaLocation", "/Volumes/main/raw/chk/events_schema")
    .load("/Volumes/main/raw/landing/events/")
  .writeStream
    .option("checkpointLocation", "/Volumes/main/raw/chk/events")
    .option("mergeSchema", "true")
    .trigger(availableNow=True)
    .toTable("main.bronze.events"))
```

The source system starts sending a new field, `device_os`.

What does Auto Loader do with its default schema evolution settings?

- A. It silently ignores `device_os` and keeps processing with the original schema.
- B. It never changes the schema and writes `device_os` only into the `_rescued_data` column.
- C. It adds `device_os` to the tracked schema, then the stream fails with an `UnknownFieldException`; when the stream is restarted, it continues with the new column.
- D. The stream fails and stays down until an engineer manually updates the schema or removes the file.

### Q8

A job joins a 2-billion-row fact table with a 40 MB `countries` dimension table. The query plan shows a sort-merge join with a large shuffle of the fact table. The automatic broadcast threshold is left at its default value.

Which change most directly removes the shuffle of the fact table?

- A. Increase `spark.sql.shuffle.partitions` to 2000.
- B. Replace the join with a cross join followed by a filter.
- C. Repartition the `countries` DataFrame to a single partition before the join.
- D. Add a broadcast hint on the `countries` DataFrame, for example `fact.join(broadcast(countries), "country_code")`.

### Q9

A batch job's longest stage processes a 2 TB shuffle with `spark.sql.shuffle.partitions = 50`. In the Spark UI, the stage's summary metrics show task durations of Min 40 s, Median 45 s, 75th percentile 48 s, Max 52 s. The stage details report **Spill (Memory) 120 GB** and **Spill (Disk) 35 GB**.

What is the most likely problem and the best first fix?

- A. Data skew on the grouping key; add a salt column to the key.
- B. Partitions are too large for executor memory; increase the number of shuffle partitions (or set `spark.sql.shuffle.partitions` to `auto`) so each task handles less data.
- C. The driver is overloaded; double the driver instance size.
- D. Too many small tasks; reduce `spark.sql.shuffle.partitions` to 10.

### Q10

A gold reporting job reads `main.silver.orders` and `main.silver.customers`. Each table is refreshed by another team's pipeline at irregular times. The job should start only after **both** tables have been updated, and should not run when nothing has changed.

Which trigger configuration meets these requirements?

- A. A file arrival trigger on the managed storage paths of both tables
- B. A scheduled trigger every 15 minutes with a notebook that checks table versions
- C. A table update trigger monitoring both tables, with the condition "All tables are updated"
- D. A continuous trigger

### Q11

An analyst has a 5 MB CSV mapping file on their laptop. They need it as a Unity Catalog table today, once, without writing code or setting up a pipeline.

What is the most appropriate approach?

- A. Use the "Add data" UI to upload the file and create a managed Delta table.
- B. Configure a Lakeflow Connect managed connector for the analyst's laptop.
- C. Start an Auto Loader stream in file notification mode on the laptop's Downloads folder.
- D. Read the file with a JDBC connection from a notebook.

### Q12

In a Unity Catalog metastore, the group `analysts` has `SELECT` on the schema `main.finance`, so it can read every table in it. A new requirement says that `analysts` must no longer read `main.finance.salaries`, while keeping access to the other tables in the schema.

Which approach meets the requirement?

- A. Run `DENY SELECT ON TABLE main.finance.salaries TO analysts`.
- B. Run `REVOKE SELECT ON TABLE main.finance.salaries FROM analysts`; a table-level revoke overrides the schema-level grant.
- C. Revoke `SELECT` on the schema from `analysts`, then grant `SELECT` only on the tables they may read (or move `salaries` to a separate schema).
- D. Transfer ownership of `salaries` to another user; ownership changes remove inherited grants.

### Q13

A DataFrame `df` contains three rows:

| id | tags |
|---|---|
| 1 | `"a,b"` |
| 2 | `NULL` |
| 3 | `"c"` |

```python
from pyspark.sql import functions as F
result = df.select("id", F.explode(F.split("tags", ",")).alias("tag"))
```

How many rows does `result` contain, and what change would keep `id = 2` in the output with a null `tag`?

- A. 4 rows; replace `explode` with `posexplode`.
- B. 3 rows; replace `explode` with `explode_outer`.
- C. 3 rows; replace `explode` with `flatten`.
- D. 4 rows; no change is needed because `explode` already keeps nulls.

### Q14

A data engineer works in a Databricks Git folder linked to a GitHub repository. The `main` branch is protected and requires a reviewed pull request before merging.

Which workflow should the engineer follow?

- A. Create a feature branch from the Git dialog, make changes, use **Commit & Push** to push the branch, then open a pull request in GitHub to merge it into `main`.
- B. Make changes on `main` in the Git folder and use **Commit & Push** directly; branch protection does not apply to Git folders.
- C. Export the notebooks as a DBC archive and send it to the reviewer.
- D. Copy the notebooks into a personal workspace folder, edit them, and ask an admin to overwrite the Git folder.

### Q15

An Auto Loader stream reads from a cloud storage location that contains millions of files across a deep directory tree. Cloud listing costs and file discovery latency keep growing.

What does Databricks recommend?

- A. Increase `cloudFiles.maxFilesPerTrigger`.
- B. Replace Auto Loader with `COPY INTO` using `'force' = 'true'`.
- C. Set `cloudFiles.schemaEvolutionMode` to `rescue`.
- D. Switch to file notification mode using file events enabled on the Unity Catalog external location.

### Q16

In a Lakeflow Job, the notebook task `validate` ends with:

```python
dbutils.jobs.taskValues.set(key="bad_rows", value=bad_rows_count)
```

It is followed by an If/else condition task that must route the run to a `quarantine` task when `bad_rows` is greater than 0.

How should the condition be configured?

- A. Left operand `{{tasks.validate.values.bad_rows}}`, operator `>`, right operand `0`
- B. Left operand `{{job.parameters.bad_rows}}`, operator `>`, right operand `0`
- C. Left operand `{{validate.bad_rows}}`, operator `>`, right operand `0`
- D. Left operand `dbutils.jobs.taskValues.get("bad_rows")`, operator `>`, right operand `0`

### Q17

The BI team needs a gold "daily revenue by region" dataset built from `main.silver.orders`, a table that receives updates and deletes. Dashboards query it many times per hour. The team wants precomputed results that stay correct when source rows change, refreshed incrementally when possible.

Which Unity Catalog object should the data engineer create?

- A. A standard view
- B. A materialized view
- C. A streaming table
- D. A temporary view

### Q18

Which component records every commit made to a Delta table, which provides ACID transactions and makes time travel possible?

- A. The Unity Catalog metastore
- B. Hive-style partition directories
- C. The Spark driver logs
- D. The Delta transaction log (`_delta_log`)

### Q19

A data engineer applies a row filter:

```sql
CREATE FUNCTION main.sec.region_filter(region STRING)
RETURNS BOOLEAN
RETURN is_account_group_member('global_sales') OR region = 'EMEA';

ALTER TABLE main.sales.orders
  SET ROW FILTER main.sec.region_filter ON (region);
```

A user who belongs to `emea_sales` but **not** to `global_sales` runs `SELECT * FROM main.sales.orders`.

What does the user see?

- A. Only the rows where `region = 'EMEA'`
- B. All rows, because row filters apply only to workspace admins
- C. All rows except those where `region = 'EMEA'`
- D. All rows, with the `region` column replaced by NULL

### Q20

A notebook scheduled by a Lakeflow Job lands a PostgreSQL table into Unity Catalog:

```python
df = (spark.read.format("jdbc")
    .option("url", "jdbc:postgresql://pg.internal:5432/erp")
    .option("dbtable", "public.invoices")
    .option("user", dbutils.secrets.get("erp", "user"))
    .option("password", dbutils.secrets.get("erp", "pwd"))
    .option("partitionColumn", "invoice_id")
    .option("lowerBound", "1")
    .option("upperBound", "1000000")
    .option("numPartitions", "8")
    .load())

df.write.mode("append").saveAsTable("main.bronze.invoices")
```

`public.invoices` contains `invoice_id` values from 1 to 3,000,000.

Which statement is true?

- A. Only invoices with `invoice_id` between 1 and 1,000,000 are read.
- B. The read runs as a single query because `partitionColumn` must be a string column.
- C. All 3,000,000 rows are read; `lowerBound` and `upperBound` only define how the range is split into 8 parallel queries.
- D. The job fails because secrets cannot be passed as JDBC options.

### Q21

A daily job has started missing its SLA. The data engineer wants to see whether one specific task has been getting slower over the past weeks compared with earlier runs, and to spot at a glance which task runs failed.

Where should the engineer look first?

- A. The Spark UI of the latest run
- B. The cluster event log
- C. The query history of a SQL warehouse
- D. The job's **Runs** tab in matrix view, where each run and task shows its status and duration

### Q22

Two DataFrames hold the same columns in a different order: `df_eu(id, name, country)` and `df_us(country, id, name)`. The engineer must combine them into one DataFrame, keep duplicate rows, and match columns by name.

Which operation should be used?

- A. `df_eu.unionByName(df_us)`
- B. `df_eu.union(df_us)`
- C. `df_eu.unionAll(df_us).distinct()`
- D. `df_eu.join(df_us, "id", "outer")`

### Q23

A notebook task calls an external REST API that sometimes returns HTTP 503 errors for a few minutes. When this happens, the task should be retried automatically without rerunning the whole job.

What should the data engineer configure?

- A. Set the job's maximum concurrent runs to 3.
- B. Add a retry policy on the task, with a number of retries and an interval between attempts.
- C. Switch the job to a continuous trigger.
- D. Increase the task's timeout threshold.

### Q24

Developers deploy a Declarative Automation Bundle to a target configured with `mode: development`.

Which behavior should they expect?

- A. Job schedules and triggers are activated as soon as the bundle is deployed.
- B. Resources are deployed with exactly the names written in the YAML.
- C. The deployment fails unless `run_as` is set to a service principal.
- D. Resource names are prefixed with `[dev <user name>]`, and schedules and triggers are paused.

### Q25

A team must ingest Salesforce objects (Account, Opportunity) incrementally every day into Unity Catalog tables. They don't want to write or maintain API code, and they want serverless compute and Unity Catalog governance.

Which approach should they choose?

- A. A notebook that calls the Salesforce REST API with the `requests` library, scheduled with Lakeflow Jobs
- B. Manual CSV exports from Salesforce uploaded through the "Add data" UI
- C. A Lakeflow Connect managed connector for Salesforce
- D. Auto Loader configured with the Salesforce instance URL as its input path

### Q26

On a classic cluster with Adaptive Query Execution disabled for a test, a data engineer runs a `groupBy().agg()` on a 20 GB DataFrame. To reduce the number of tasks in the aggregation stage, they set `spark.default.parallelism = 50`, but the stage still runs 200 tasks.

Why?

- A. Shuffles in DataFrame and SQL operations use `spark.sql.shuffle.partitions` (default 200); `spark.default.parallelism` applies to RDD operations.
- B. `spark.default.parallelism` only takes effect after `spark.executor.memory` is increased.
- C. `spark.sql.autoBroadcastJoinThreshold` sets the number of partitions after a `groupBy`.
- D. A `groupBy` always produces exactly 200 tasks, whatever the configuration.

### Q27

A data engineer runs `DROP TABLE` on two Unity Catalog tables: `main.sales.tmp_orders` (managed) and `main.sales.ext_orders` (external, with a `LOCATION` in ADLS).

What happens to the underlying data files?

- A. Both tables' files are deleted immediately.
- B. The managed table's files are purged after the recovery period (the table can be restored with `UNDROP` during the default 7 days); the external table's files stay in cloud storage.
- C. Both tables' files stay in cloud storage until someone deletes them manually.
- D. The external table's files are deleted, and the managed table's files are kept.

### Q28

A bronze table has a column `raw` of type `STRING` that contains JSON such as:

```json
{"order": {"id": 17, "items": [{"sku": "A1", "qty": 2}, {"sku": "B7", "qty": 1}]}, "ts": "2026-12-01T10:00:00Z"}
```

Which Databricks SQL expression returns the `sku` of the **first** item?

- A. `raw.order.items[0].sku`
- B. `raw:order.items[1].sku`
- C. `raw->order->items[0]->sku`
- D. `raw:order.items[0].sku`

### Q29

A job must run the same notebook for 40 country codes stored as a JSON array, with at most 5 countries processed at the same time. The team wants to maintain a single task definition.

How should this be implemented?

- A. Create 40 notebook tasks in the job, each with a hard-coded country code.
- B. Use a continuous trigger and pass a different country code to each run.
- C. Use a For each task with the array as input and a concurrency of 5; the nested notebook task receives the current country through `{{input}}`.
- D. Use an If/else condition task that tests each country code.

### Q30

A 30 TB Unity Catalog managed table is partitioned by `event_date` and Z-ordered on two columns. Query patterns change often, and the team doesn't want to choose clustering keys or schedule `OPTIMIZE` jobs. Predictive optimization is enabled in the account.

What should the data engineer do?

- A. Rebuild the table without partitioning using automatic liquid clustering (`CLUSTER BY AUTO`), and let predictive optimization select keys and run maintenance.
- B. Keep the `event_date` partitioning and add `CLUSTER BY` columns on top of it.
- C. Run `OPTIMIZE ... ZORDER BY` on every column once a week.
- D. Repartition the table by `user_id`, a high-cardinality column.

### Q31

A silver table contains several rows per `customer_id`, each with an `updated_at` timestamp. The gold table must keep only the latest row per customer, with all its columns.

Which approach is correct?

- A. `df.dropDuplicates(["customer_id"])`
- B. `df.distinct()`
- C. `df.groupBy("customer_id").agg(F.max("updated_at"))`
- D. Add `row_number()` over `Window.partitionBy("customer_id").orderBy(F.desc("updated_at"))` and keep rows where it equals 1.

### Q32

A catalog `hr` contains hundreds of tables across several schemas. Many columns carry the governed tag `pii : ssn`, and new tables are added every week. Security requires those columns to be masked for everyone except the `hr_admins` group, without configuring each table one by one.

What should the data engineer implement?

- A. A nightly script that runs `ALTER TABLE ... ALTER COLUMN ... SET MASK` on every new table
- B. An ABAC column mask policy on the `hr` catalog that matches columns with the governed tag and exempts `hr_admins`
- C. One dynamic view per table, with analysts pointed at the views
- D. `DENY SELECT` on the tagged columns for all users except `hr_admins`

### Q33

IoT devices write millions of small JSON files per day to an ADLS container. Data must be available in a Unity Catalog table within minutes, the schema changes occasionally, and every file must be processed exactly once.

Which ingestion method best fits?

- A. Auto Loader (`cloudFiles`) with a checkpoint and a schema location, writing to a Unity Catalog table
- B. A Lakeflow Connect managed SQL Server CDC connector pointed at the container
- C. A notebook that reads the container through a JDBC connection
- D. `COPY INTO` with `'force' = 'true'`, scheduled every minute

### Q34

A GitHub Actions workflow runs on every merge to `main`. It must check the bundle configuration, deploy it to production, then start the job whose resource key is `nightly_etl`.

Which command sequence is correct?

- A. `databricks bundle init` → `databricks bundle deploy` → `databricks jobs run-now`
- B. `databricks bundle deploy -t prod` → `databricks bundle validate -t prod` → `databricks bundle run -t prod`
- C. `databricks bundle validate -t prod` → `databricks bundle deploy -t prod` → `databricks bundle run -t prod nightly_etl`
- D. `databricks bundle validate -t prod` → `databricks bundle destroy -t prod` → `databricks bundle run -t prod nightly_etl`

### Q35

A Lakeflow Declarative Pipeline defines:

```sql
CREATE OR REFRESH STREAMING TABLE silver_payments (
  CONSTRAINT valid_amount   EXPECT (amount > 0),
  CONSTRAINT has_id         EXPECT (payment_id IS NOT NULL) ON VIOLATION DROP ROW,
  CONSTRAINT known_currency EXPECT (currency IN ('EUR', 'USD')) ON VIOLATION FAIL UPDATE
)
AS SELECT * FROM STREAM(bronze_payments);
```

A new batch contains two records:
- r1: `payment_id = 'P1'`, `amount = -5`, `currency = 'EUR'`
- r2: `payment_id = NULL`, `amount = 10`, `currency = 'USD'`

What is the outcome of the update?

- A. Both records are dropped.
- B. The update fails, and neither record is written.
- C. Both records are written, and two violations are recorded.
- D. r1 is written and counted as a `valid_amount` violation, r2 is dropped, and the update succeeds.

### Q36

At the end of a job, after a pipeline task refreshes the gold tables, a published Databricks dashboard must be refreshed and emailed to subscribers as part of the same job.

Which task should be added?

- A. A notebook task that calls `display()` on the gold tables
- B. A dashboard task that depends on the pipeline task
- C. A Python wheel task that generates a PDF
- D. A second pipeline task pointed at the dashboard

### Q37

The security team asks where compute resources run in a Databricks workspace that uses both serverless and classic compute.

Which statement is correct?

- A. Serverless compute runs in a serverless compute plane in the Databricks account; classic compute runs in the customer's cloud account; the control plane is in the Databricks account.
- B. Both serverless and classic compute run in the customer's cloud account; only the web application runs in the Databricks account.
- C. Serverless compute runs inside the customer's virtual network; classic compute runs in the Databricks account.
- D. The control plane runs in the customer's cloud account, next to the classic compute.

### Q38

A team wants to convert the Unity Catalog external table `main.sales.orders_ext` into a managed table to benefit from predictive optimization. They want to keep the same table name and history, with minimal downtime.

What should they run (on Databricks Runtime 17.3 LTS or above, or serverless)?

- A. `CREATE TABLE main.sales.orders AS SELECT * FROM main.sales.orders_ext`, then drop the external table
- B. `ALTER TABLE main.sales.orders_ext SET TBLPROPERTIES ('external' = 'false')`
- C. `ALTER TABLE main.sales.orders_ext SET MANAGED`
- D. `CONVERT TO DELTA main.sales.orders_ext`

### Q39

An Auto Loader stream reads JSON with a provided schema `id INT, amount DOUBLE` and the option `rescuedDataColumn = "_rescued_data"`. One record arrives with `"amount": "N/A"`.

What happens to this record?

- A. The whole file is rejected and the stream fails.
- B. The record is silently dropped.
- C. Auto Loader changes the type of `amount` to `STRING`.
- D. The record is written with `amount` as NULL, and the original value is stored in `_rescued_data` with the source file path.

### Q40

Which DataFrame method returns, by default, count, mean, stddev, min, 25 %, 50 %, 75 %, and max for numeric columns?

- A. `df.describe()`
- B. `df.summary()`
- C. `df.agg(F.approx_count_distinct("col"))`
- D. `df.count()`

### Q41

A notebook on a classic cluster fails with "The spark driver has stopped unexpectedly and is restarting" and a `java.lang.OutOfMemoryError`. The failing line is `rows = events_df.collect()`, where `events_df` holds about 80 GB. Executors show no memory issues.

What is the best fix?

- A. Avoid `collect()` on the full dataset and keep the processing distributed (for example, write the result to a table or aggregate first); increase driver memory only if a large result is truly needed on the driver.
- B. Add more worker nodes.
- C. Increase `spark.sql.shuffle.partitions`.
- D. Enable autoscaling local storage on the workers.

### Q42

A finance report job must start at 06:30 every business day. The upstream nightly ingestion reliably finishes by 04:00. Stakeholders want the report at that fixed time, and changes made to the data later in the day must not trigger new runs.

Which trigger fits best?

- A. A file arrival trigger on the landing location
- B. A table update trigger on the source tables
- C. A scheduled trigger (cron) on business days at 06:30
- D. A continuous trigger

### Q43

Production jobs deployed with a bundle must keep running even after the engineer who deployed them leaves the company. Production must not depend on a human identity.

How should the `prod` target be configured?

- A. Set `mode: development` on the `prod` target.
- B. Grant `CAN_VIEW` on the jobs to all users.
- C. Store the personal access token of a senior engineer in the CI secrets.
- D. Set `run_as` with `service_principal_name: <application-id>` on the `prod` target.

### Q44

The `analysts` group must be able to read all current **and future** tables in the schema `main.marketing`, with as little maintenance as possible and without giving more privileges than needed.

Which grants meet the requirement?

- A. `GRANT SELECT` on each table to each analyst individually, repeated whenever a table is created
- B. `GRANT USE CATALOG ON CATALOG main TO analysts;` and `GRANT USE SCHEMA, SELECT ON SCHEMA main.marketing TO analysts;`
- C. Make `analysts` the owner of the schema `main.marketing`.
- D. `GRANT ALL PRIVILEGES ON CATALOG main TO analysts;`

### Q45

Given these two DataFrames:

`o` (orders)

| store_id | day | amount |
|---|---|---|
| 1 | 2026-12-01 | 100 |
| 1 | 2026-12-02 | 50 |
| 2 | 2026-12-01 | 70 |

`t` (targets)

| store_id | day | target |
|---|---|---|
| 1 | 2026-12-01 | 90 |
| 2 | 2026-12-02 | 60 |

```python
result = o.join(t, ["store_id", "day"], "left")
```

Which statement describes `result`?

- A. 3 rows; only the row for store 1 on 2026-12-01 has a non-null `target`; `store_id` and `day` each appear once.
- B. 4 rows; the targets row for store 2 on 2026-12-02 is added with a null `amount`.
- C. 1 row; only the matching key combination is kept.
- D. 3 rows; `store_id` and `day` appear twice (once from each side).

---

## Corrigé

| Q | Réponse | Section | Objectif (court) |
|---|---|---|---|
| 1 | A | S3 Transformation | Nettoyage bronze → silver (nulls, types, saveAsTable) |
| 2 | C | S4 Lakeflow Jobs | Run if « All done » |
| 3 | B | S2 Ingestion | COPY INTO idempotent / `force` |
| 4 | D | S7 Gouvernance | USE CATALOG + USE SCHEMA + SELECT (service principal) |
| 5 | B | S1 Plateforme | Choix du compute : classic jobs compute vs serverless |
| 6 | C | S5 CI/CD | Variables de bundle et surcharge par cible |
| 7 | C | S2 Ingestion | Auto Loader `addNewColumns` (défaut) |
| 8 | D | S3 Transformation | Broadcast join |
| 9 | B | S6 Troubleshooting | Spill dans le Spark UI |
| 10 | C | S4 Lakeflow Jobs | Déclencheur table update (« All tables ») |
| 11 | A | S2 Ingestion | Upload de fichier local (Add data UI) |
| 12 | C | S7 Gouvernance | Pas de DENY dans UC : restructurer les GRANT |
| 13 | B | S3 Transformation | `split` + `explode` vs `explode_outer` |
| 14 | A | S5 CI/CD | Git folders : branche, Commit & Push, PR |
| 15 | D | S2 Ingestion | Directory listing vs file notification (file events) |
| 16 | A | S4 Lakeflow Jobs | If/else + task values |
| 17 | B | S3 Transformation | Gold : materialized view vs view vs streaming table |
| 18 | D | S1 Plateforme | Delta Lake : journal de transactions |
| 19 | A | S7 Gouvernance | Row filter + `is_account_group_member` |
| 20 | C | S2 Ingestion | JDBC parallèle (bornes = découpage) |
| 21 | D | S6 Troubleshooting | Historique des runs (matrix view) |
| 22 | A | S3 Transformation | `unionByName` vs `union` |
| 23 | B | S4 Lakeflow Jobs | Retries sur une tâche |
| 24 | D | S5 CI/CD | `mode: development` |
| 25 | C | S2 Ingestion | Lakeflow Connect connecteur managé (SaaS) |
| 26 | A | S3 Transformation | `spark.sql.shuffle.partitions` vs `spark.default.parallelism` |
| 27 | B | S7 Gouvernance | DROP d'une table managée vs externe |
| 28 | D | S2 Ingestion | JSON semi-structuré : syntaxe `:` |
| 29 | C | S4 Lakeflow Jobs | Boucle For each + concurrence |
| 30 | A | S6 Troubleshooting | Liquid clustering auto + predictive optimization |
| 31 | D | S3 Transformation | Dédoublonnage « dernière version » (window) |
| 32 | B | S7 Gouvernance | Politique ABAC de masquage par tag |
| 33 | A | S2 Ingestion | Choix de la méthode : Auto Loader |
| 34 | C | S5 CI/CD | CLI : validate → deploy → run |
| 35 | D | S3 Transformation | Expectations (warn / drop / fail) |
| 36 | B | S4 Lakeflow Jobs | Types de tâches : tâche dashboard |
| 37 | A | S1 Plateforme | Control plane / compute plane (serverless vs classic) |
| 38 | C | S7 Gouvernance | Conversion externe → managée (`SET MANAGED`) |
| 39 | D | S2 Ingestion | Rescued data column |
| 40 | B | S3 Transformation | `summary()` vs `describe()` |
| 41 | A | S6 Troubleshooting | OOM du driver (`collect()`) |
| 42 | C | S4 Lakeflow Jobs | Déclencheur horaire vs piloté par la donnée |
| 43 | D | S5 CI/CD | `run_as` service principal en prod |
| 44 | B | S7 Gouvernance | Héritage des privilèges au niveau schéma |
| 45 | A | S3 Transformation | Jointure gauche multi-clés |

Répartition des bonnes réponses : A = 12, B = 11, C = 11, D = 11.

---

## Explications

### Q1 — A
`na.drop(subset=["order_id"])` ne supprime que les lignes où `order_id` est null, et `fillna({"discount": 0})` ne remplace que les nulls de `discount`. `saveAsTable` sans `path` crée une table **managée** Delta dans UC (Delta est le format par défaut).
B : ce serait `na.drop()` sans `subset`. C : `fillna` remplace les nulls par 0, pas l'inverse, et la table n'est pas externe. D : aucune sélection de colonnes, et `saveAsTable` enregistre bien la table.
Doc : https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.dropna.html

### Q2 — C
« All done » lance la tâche une fois toutes les dépendances terminées, **quel que soit leur statut**. C'est le choix pour un nettoyage.
A (défaut) : `cleanup` passerait en *Upstream failed* si une ingestion échoue. B : la tâche ne tournerait qu'en cas d'échec (sinon *Excluded*). D : « None failed » exige qu'aucune dépendance n'ait échoué.
Doc : https://docs.databricks.com/aws/en/jobs/run-if

### Q3 — B
`COPY INTO` garde la trace des fichiers déjà chargés et les **ignore** aux exécutions suivantes. Supprimer les lignes ne remet pas cet état à zéro. `COPY_OPTIONS ('force' = 'true')` désactive l'idempotence et recharge les fichiers.
A : `mergeSchema` sert à faire évoluer le schéma, il n'a aucun lien avec les rechargements. C : le suivi se fait par fichier, pas par horodatage de commit. D : `VACUUM` purge des fichiers de données obsolètes et ne réinitialise pas le suivi des fichiers chargés.
Doc : https://docs.databricks.com/aws/en/sql/language-manual/delta-copy-into

### Q4 — D
Pour lire une table UC, il faut `SELECT` sur la table **plus** `USE CATALOG` sur le catalogue parent et `USE SCHEMA` sur le schéma parent. C'est vrai pour les utilisateurs, les groupes et les service principals.
A : on peut accorder des droits à un service principal. B : `MODIFY` sert à écrire. C : être propriétaire n'est pas nécessaire pour lire.
Doc : https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges

### Q5 — B
Le serverless ne supporte ni les **init scripts au niveau du compute** ni les **cluster policies**. Le *classic jobs compute* est fait pour les jobs non SQL qui ont besoin de réglages de cluster personnalisés. Il est créé pour le run puis détruit, donc on ne paie pas de cluster inactif.
A : bloqué par les limitations du serverless. C : un cluster all-purpose est « à éviter » pour les workloads automatisés (tarif plus élevé, cluster allumé en permanence). D : un SQL warehouse n'exécute que du SQL, pas du PySpark avec init script.
Doc : https://docs.databricks.com/aws/en/compute/ (+ https://docs.databricks.com/aws/en/compute/serverless/limitations)

### Q6 — C
Ordre de priorité des variables : `--var` > variable d'env `BUNDLE_VAR_*` > `variable-overrides.json` > `variables` sous `targets` > `default`. Comme rien n'est passé en CLI ni en variable d'environnement, la valeur de la cible `prod` (`prod_catalog`) l'emporte sur le `default`.
A : `dev_catalog` est la valeur par défaut, qui a la priorité la plus basse. B : `${var.*}` est résolu au déploiement. D : avoir un default et une surcharge par cible est justement le mécanisme prévu.
Doc : https://docs.databricks.com/aws/en/dev-tools/bundles/variables

### Q7 — C
Sans schéma fourni, le mode par défaut est `addNewColumns`. Auto Loader ajoute la nouvelle colonne à la fin du schéma suivi (dans `schemaLocation`), puis le stream s'arrête avec une `UnknownFieldException`. Au redémarrage, il reprend avec le nouveau schéma. D'où la recommandation de le faire tourner dans un Lakeflow Job avec retries.
A : c'est le mode `none`. B : c'est le mode `rescue`. D : c'est le mode `failOnNewColumns`.
Doc : https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema

### Q8 — D
Une table de 40 MB dépasse le seuil de broadcast automatique par défaut, d'où le sort-merge join. Le hint `broadcast()` envoie une copie de la petite table à chaque executor, ce qui supprime le shuffle de la table de faits. On peut aussi relever `spark.sql.autoBroadcastJoinThreshold`.
A : plus de partitions ne supprime pas le shuffle. B : un cross join produit un produit cartésien énorme. C : une seule partition côté dimension ne change pas la stratégie de jointure.
Doc : https://spark.apache.org/docs/latest/sql-performance-tuning.html

### Q9 — B
La durée des tâches est homogène, donc **pas de skew** : le Max (52 s) reste proche de la médiane (règle d'examen : skew si Max ≫ Median) et sous 1,5 × P75 = 72 s (seuil de la doc). Le spill important vient de partitions trop grosses : 2 TB / 50 ≈ 40 GB par partition. Les remèdes documentés sont `spark.sql.shuffle.partitions=auto` (ou une valeur plus élevée), réduire les données en mémoire, ou des instances avec plus de mémoire.
A : le salting corrige le skew, absent ici. C : rien n'indique un problème de driver. D : moins de partitions donnerait des partitions encore plus grosses, donc plus de spill.
Doc : https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/long-spark-stage-page

### Q10 — C
Le déclencheur *table update* surveille des tables UC et lance le job quand elles changent. Avec plusieurs tables, on choisit « Any table is updated » ou « **All tables are updated** ». Aucun run n'est lancé tant que rien ne change.
A : un chemin de file arrival ne peut pas contenir de tables externes ni d'emplacements managés. B : un polling toutes les 15 min lance des runs inutiles. D : un trigger continu relance le job en boucle, donc consomme en permanence.
Doc : https://docs.databricks.com/aws/en/jobs/trigger-table-update

### Q11 — A
Pour un petit fichier local et ponctuel, l'UI « Add data » (*Create or modify a table from file upload*) crée une table Delta managée sans code.
B : les connecteurs managés visent des SaaS et des bases de données, pas un poste de travail. C : Auto Loader lit du stockage cloud, pas un disque local. D : JDBC sert à lire des bases de données, pas un CSV.
Doc : https://docs.databricks.com/aws/en/ingestion/overview

### Q12 — C
**`DENY` n'existe pas en Unity Catalog** : les privilèges sont additifs et hérités. `DENY` n'existe que dans le Hive metastore legacy. Les politiques ABAC DENY (Beta) ne couvrent que `MANAGE ACCESS CONTROL`. Il faut donc restructurer : retirer le grant au niveau schéma, puis accorder table par table, ou isoler `salaries` dans un autre schéma.
A : `DENY` n'existe pas en UC, la commande échoue. B : un REVOKE au niveau table ne retire pas un privilège hérité du schéma. D : changer le propriétaire ne touche pas aux grants hérités.
Doc : https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges (+ https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/deny-policies)

### Q13 — B
`split(NULL)` renvoie NULL, et `explode` ne produit **aucune ligne** pour un tableau null ou vide. Le résultat contient donc (1,a), (1,b), (3,c), soit 3 lignes. `explode_outer` garde la ligne avec `tag = NULL`.
A : `posexplode` ajoute la position mais ignore aussi les nulls. C : `flatten` aplatit un tableau de tableaux et ne génère pas de lignes. D : faux, `explode` élimine les nulls.
Doc : https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.functions.explode_outer.html

### Q14 — A
Dans un Git folder, on crée la branche depuis le dialogue Git (*Create Branch*), puis on fait **Commit & Push**. La pull request se crée **dans le fournisseur Git** (ici GitHub), qui gère la revue et la fusion vers `main`.
B : la protection de branche est appliquée par GitHub, donc le push sur `main` serait refusé. C et D : on perd le versionnement Git.
Doc : https://docs.databricks.com/aws/en/repos/git-operations-with-repos

### Q15 — D
Databricks recommande le **mode file notification avec file events** (activés sur l'external location UC) plutôt que le directory listing pour la plupart des workloads. C'est plus performant et plus scalable, car on évite de lister les répertoires.
A : ce réglage limite la taille d'un micro-batch, sans réduire le coût de découverte des fichiers. B : `force` recharge tout, d'où des doublons. C : `rescue` concerne l'évolution du schéma, pas la découverte des fichiers.
Doc : https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/file-detection-modes

### Q16 — A
Une valeur publiée par `taskValues.set` se référence avec `{{tasks.<task_name>.values.<value_name>}}`. La tâche If/else compare deux opérandes avec un opérateur.
B : c'est un paramètre de job, pas une task value. C : syntaxe invalide. D : on ne met pas de code Python dans un opérande de condition.
Doc : https://docs.databricks.com/aws/en/jobs/dynamic-value-references

### Q17 — B
Une **materialized view** stocke le résultat précalculé (c'est une table Delta spéciale), se rafraîchit **de manière incrémentale** quand c'est possible et reste correcte quand la source change. C'est idéal pour un agrégat gold très consulté.
A : une vue recalcule tout à chaque requête. C : une streaming table est faite pour des sources *append-only* et traite chaque ligne une seule fois, donc elle ne reflète pas les updates ni les deletes. D : une vue temporaire est limitée à la session.
Doc : https://docs.databricks.com/aws/en/views/ (+ https://docs.databricks.com/aws/en/ldp/dbsql/materialized)

### Q18 — D
Le **journal de transactions Delta** (`_delta_log`) enregistre chaque commit sous forme ordonnée. C'est lui qui fournit l'ACID et le time travel (`VERSION AS OF`, `RESTORE`).
A : Unity Catalog gère la gouvernance (droits, lignage), pas les versions des données. B et C : ni les partitions ni les logs du driver ne tracent les versions.
Doc : https://docs.databricks.com/aws/en/delta/

### Q19 — A
Le filtre renvoie TRUE si l'utilisateur est membre de `global_sales` **ou** si `region = 'EMEA'`. Pour un membre de `emea_sales` seulement, la première condition est fausse, donc il ne voit que les lignes EMEA. Les lignes pour lesquelles la fonction renvoie FALSE sont exclues.
B : le filtre s'applique à tous les utilisateurs. C : c'est l'inverse de la logique. D : ce serait un column mask, pas un row filter.
Doc : https://docs.databricks.com/aws/en/data-governance/unity-catalog/filters-and-masks/manually-apply

### Q20 — C
`lowerBound` et `upperBound` servent uniquement à calculer le **pas de découpage** des partitions. Ils ne filtrent pas les lignes : les ids au-delà de 1 000 000 tombent dans la dernière partition. On lit tout en 8 requêtes parallèles.
A : piège classique, il n'y a aucun filtrage. B : `partitionColumn` doit être numérique, date ou timestamp. D : passer les identifiants via `dbutils.secrets.get` est justement la bonne pratique recommandée.
Doc : https://docs.databricks.com/aws/en/connect/external-systems/jdbc (+ https://spark.apache.org/docs/latest/sql-data-sources-jdbc.html)

### Q21 — D
La **matrix view** de l'onglet *Runs* affiche l'historique des runs et de chaque tâche. La hauteur des barres représente la durée et leur couleur le statut. C'est l'outil pour comparer un run à la tendance (historique conservé 60 jours). Pour une analyse plus poussée, on peut utiliser les system tables `system.lakeflow`.
A : le Spark UI montre un seul run. B : le journal d'événements du cluster concerne le cycle de vie du cluster. C : l'historique des requêtes SQL ne couvre pas les tâches du job.
Doc : https://docs.databricks.com/aws/en/jobs/monitor

### Q22 — A
`unionByName` associe les colonnes **par nom** et garde les doublons.
B : `union` (comme `unionAll`, son alias) associe les colonnes **par position**, ce qui mélangerait country, id et name. C : `distinct()` supprime les doublons et l'association reste positionnelle. D : une jointure n'est pas une union.
Piège : en SQL, `UNION` dédoublonne et `UNION ALL` non, alors que la méthode DataFrame `union()` équivaut à `UNION ALL`.
Doc : https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.unionByName.html

### Q23 — B
La politique de **retries** d'une tâche (nombre de tentatives et intervalle) relance seulement la tâche en échec. Le timeout s'applique ensuite à chaque tentative.
A : la concurrence des runs ne relance rien. C : un trigger continu relance tout le job. D : le timeout limite la durée d'exécution et ne relance pas sur erreur.
Doc : https://docs.databricks.com/aws/en/jobs/configure-task

### Q24 — D
`mode: development` préfixe les ressources (autres que fichiers et notebooks) par `[dev ${workspace.current_user.short_name}]`, **met en pause tous les schedules et triggers**, marque les pipelines `development: true` et désactive le verrou de déploiement.
A : c'est l'inverse, ils sont mis en pause. B : les noms sont préfixés. C : les exigences sur `run_as` concernent `mode: production`.
Doc : https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes

### Q25 — C
Les **connecteurs managés Lakeflow Connect** (Salesforce, Workday, SQL Server…) créent des pipelines d'ingestion incrémentale gouvernés par UC, sur compute serverless, sans code d'API à maintenir.
A : ça fonctionne, mais c'est du code à maintenir, ce que l'énoncé exclut. B : manuel, non incrémental. D : Auto Loader lit des fichiers dans un stockage cloud, pas une API SaaS.
Doc : https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/

### Q26 — A
Pour les shuffles des DataFrames et du SQL (joins, agrégations), c'est `spark.sql.shuffle.partitions` (200 par défaut) qui compte. `spark.default.parallelism` ne s'applique qu'aux RDD (`reduceByKey`, `parallelize`…). Avec AQE actif, Spark pourrait regrouper les petites partitions, mais il est désactivé ici.
B et C : aucun lien avec le nombre de partitions. D : 200 est une valeur par défaut configurable, pas une constante.
Doc : https://spark.apache.org/docs/latest/sql-performance-tuning.html

### Q27 — B
Table **managée** : après un DROP, les fichiers sont purgés automatiquement à la fin de la période de récupération (7 jours par défaut), pendant laquelle `UNDROP TABLE` est possible. Table **externe** : seules les métadonnées sont supprimées et les fichiers restent dans le stockage cloud, à nettoyer soi-même. `UNDROP` fonctionne aussi pour une table externe, mais ne restaure que ses métadonnées.
A, C et D inversent ou confondent ces deux comportements.
Doc : https://docs.databricks.com/aws/en/tables/managed

### Q28 — D
Sur une colonne STRING qui contient du JSON, on utilise la syntaxe `colonne:chemin`, avec la notation pointée et des index **commençant à 0**. Ajouter `::type` permet de caster le résultat.
A : la notation pointée seule s'applique à un STRUCT, pas à un STRING. B : `[1]` désigne le 2e élément. C : `->` n'est pas une syntaxe Databricks SQL.
Doc : https://docs.databricks.com/aws/en/semi-structured/json

### Q29 — C
La tâche **For each** itère sur un tableau, avec une seule tâche imbriquée. Le paramètre **Concurrency** fixe le nombre d'itérations en parallèle (1 par défaut). La valeur courante se lit avec `{{input}}`, ou `{{input.<clé>}}` pour des objets.
A : 40 tâches à maintenir. B : un trigger continu relance le job, il n'itère pas sur des valeurs. D : If/else sert à brancher, pas à boucler.
Doc : https://docs.databricks.com/aws/en/jobs/for-each

### Q30 — A
Le liquid clustering automatique (`CLUSTER BY AUTO`) **exige la predictive optimization**, qui choisit les clés et lance `OPTIMIZE`, `VACUUM`, `ANALYZE` et `REFRESH INDEX` sur les tables managées UC (jamais de `ZORDER`). Le liquid clustering est **incompatible avec le partitionnement et ZORDER**, d'où la reconstruction (par exemple `CREATE OR REPLACE TABLE … CLUSTER BY AUTO AS SELECT …`).
B : partitionnement et clustering ne peuvent pas être combinés. C : un ZORDER sur toutes les colonnes est inefficace et à planifier à la main. D : partitionner sur une colonne à forte cardinalité crée une explosion de petits fichiers.
Doc : https://docs.databricks.com/aws/en/tables/clustering (+ https://docs.databricks.com/aws/en/tables/automatic-liquid-clustering)

### Q31 — D
`row_number()` sur une fenêtre partitionnée par client et triée par `updated_at` décroissant, avec un filtre `= 1`, garde **la ligne complète la plus récente**.
A : `dropDuplicates` garde une ligne **arbitraire** par clé. B : `distinct` ne supprime que les doublons exacts. C : l'agrégat perd toutes les autres colonnes.
Doc : https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.functions.row_number.html

### Q32 — B
Une politique **ABAC** s'attache au catalogue (ou au schéma), s'applique automatiquement aux objets qui portent le **governed tag** visé, y compris les tables futures, et peut exempter des principals (`EXCEPT`). Databricks la recommande pour masquer de façon cohérente sur de nombreuses tables.
A : fonctionne, mais c'est fragile et non centralisé. C : une vue par table, donc une maintenance lourde. D : `DENY` n'existe pas en Unity Catalog.
Doc : https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/

### Q33 — A
Auto Loader passe à l'échelle (des millions de fichiers par heure, des milliards au total). Il gère la dérive de schéma (schema location, rescued data) et garantit l'**exactly-once** grâce aux métadonnées des fichiers stockées dans le checkpoint (RocksDB).
B : un connecteur CDC lit une base de données, pas des fichiers. C : JDBC ne lit pas un container ADLS. D : `force = true` recharge tous les fichiers à chaque exécution, d'où des doublons.
Doc : https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/

### Q34 — C
La séquence CI/CD type est `bundle validate -t prod`, puis `bundle deploy -t prod`, puis `bundle run -t prod <KEY>`, où KEY est la clé de la ressource dans le YAML.
A : `bundle init` crée un nouveau projet à partir d'un template. B : la validation doit précéder le déploiement, et sans KEY `bundle run` demande interactivement quelle ressource lancer, ce qui ne marche pas en CI. D : `destroy` supprime les ressources déployées.
Doc : https://docs.databricks.com/aws/en/dev-tools/cli/bundle-commands

### Q35 — D
Sans `ON VIOLATION`, l'expectation est en mode **warn** : r1 est écrit et la violation est comptée dans les métriques. r2 viole `has_id`, qui a `DROP ROW`, donc il est supprimé avant l'écriture. Aucune ligne ne viole `known_currency` (EUR et USD sont acceptés), donc pas de `FAIL UPDATE`.
A : r1 n'est pas supprimé. B : aucun enregistrement ne viole la contrainte `FAIL`. C : r2 est supprimé.
Doc : https://docs.databricks.com/aws/en/ldp/expectations

### Q36 — B
La **tâche dashboard** rafraîchit un dashboard Databricks publié et peut l'envoyer aux abonnés (pièce jointe PDF, données de widgets). On la fait dépendre de la tâche pipeline dans le DAG.
A : `display()` n'a d'effet que dans le notebook. C : générer un PDF soi-même, c'est réinventer la fonctionnalité. D : une tâche pipeline lance une Lakeflow Declarative Pipeline, pas un dashboard.
Doc : https://docs.databricks.com/aws/en/jobs/dashboard

### Q37 — A
Le **control plane** (services backend, application web) est dans le compte Databricks. Le compute **serverless** tourne dans le *serverless compute plane* du compte Databricks, dans la même région que le workspace. Le compute **classic** tourne dans le compte cloud du client, dans son réseau virtuel.
B, C et D placent un de ces éléments au mauvais endroit.
Doc : https://docs.databricks.com/aws/en/getting-started/high-level-architecture

### Q38 — C
`ALTER TABLE … SET MANAGED` (DBR 17.3 LTS+ ou serverless) copie les données et le journal Delta vers l'emplacement managé, avec une interruption minimale (les écritures sont brièvement bloquées). La table garde son nom et son historique. Rollback possible pendant 14 jours avec `UNSET MANAGED`.
A : crée une nouvelle table, sans l'historique et sous un autre nom. B : cette propriété n'existe pas. D : `CONVERT TO DELTA` convertit du Parquet en Delta et ne change pas le type de table.
Doc : https://docs.databricks.com/aws/en/tables/convert-external-managed

### Q39 — D
Avec un schéma fourni et `rescuedDataColumn`, une valeur qui ne correspond pas au type (« N/A » pour un DOUBLE) est **sauvée** dans `_rescued_data` (un blob JSON qui contient aussi le chemin du fichier source), et la colonne typée reçoit NULL.
A : l'enregistrement n'est pas rejeté. B : rien n'est perdu, c'est tout l'intérêt de la rescued data column. C : Auto Loader ne change pas le type d'une colonne existante.
Doc : https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema

### Q40 — B
`summary()` renvoie par défaut count, mean, stddev, min, 25 %, 50 %, 75 % et max.
A : `describe()` renvoie count, mean, stddev, min et max, sans les quartiles. C : `approx_count_distinct` donne une estimation rapide du nombre de valeurs distinctes. D : `count()` renvoie seulement le nombre de lignes.
Doc : https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.summary.html

### Q41 — A
`collect()` rapatrie **toutes les données sur le driver**, d'où l'OOM du driver alors que les executors vont bien. La solution est de garder le traitement distribué (écrire dans une table, agréger, utiliser `limit`) et de n'augmenter la mémoire du driver que si un gros résultat local est vraiment nécessaire.
B : plus de workers ne soulage pas le driver. C : les shuffle partitions concernent les executors. D : le stockage local des workers n'a aucun effet sur la mémoire du driver.
Doc : https://kb.databricks.com/cloud/apache-spark-driver-failing-with-unexpected-stop-and-restart-message (+ https://spark.apache.org/docs/latest/rdd-programming-guide.html#printing-elements-of-an-rdd)

### Q42 — C
Ici, le besoin est une **heure fixe** et la donnée est garantie disponible bien avant. Un déclencheur horaire (cron du lundi au vendredi à 06:30) convient donc. Les déclencheurs pilotés par la donnée relanceraient le job à chaque changement dans la journée, ce qui est explicitement exclu.
A et B : ils relancent le job à chaque arrivée de fichier ou mise à jour de table. D : un trigger continu tourne en boucle.
Doc : https://docs.databricks.com/aws/en/jobs/scheduled (+ https://docs.databricks.com/aws/en/jobs/triggers)

### Q43 — D
`run_as` avec `service_principal_name` (l'application ID) fait tourner les jobs de prod sous une identité non humaine. Databricks recommande les service principals pour `mode: production`.
A : le mode development met en pause les schedules et préfixe les noms. B : ne change pas l'identité d'exécution. C : le PAT d'une personne reste lié à cette personne et pose un problème de sécurité.
Doc : https://docs.databricks.com/aws/en/dev-tools/bundles/run-as

### Q44 — B
Un `SELECT` accordé **au niveau du schéma** s'hérite sur toutes les tables et vues actuelles **et futures**. On ajoute `USE CATALOG` et `USE SCHEMA` pour pouvoir naviguer jusqu'aux tables. On accorde au groupe, pas aux personnes une par une.
A : maintenance lourde, et pas aux groupes. C : la propriété donne tous les droits, bien plus que la lecture. D : `ALL PRIVILEGES` sur le catalogue est excessif.
Doc : https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/privileges

### Q45 — A
Une jointure **left** garde les 3 lignes de `o`. Seule la combinaison (1, 2026-12-01) existe dans `t`, donc `target` vaut 90 pour cette ligne et NULL pour les deux autres. Joindre sur une **liste de noms de colonnes** fait apparaître chaque clé une seule fois.
B : ce serait une jointure *full outer* (ou *right*). C : ce serait une jointure *inner*. D : les colonnes seraient dupliquées avec une condition du type `o.store_id == t.store_id`, pas avec une liste de noms.
Doc : https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.join.html

---

## Barème par section

| Section | Poids officiel | Questions | Nb | Mon score |
|---|---|---|---|---|
| S1 — Databricks Intelligence Platform | 6 % | Q5, Q18, Q37 | 3 | __ / 3 |
| S2 — Data Ingestion and Loading | 21 % | Q3, Q7, Q11, Q15, Q20, Q25, Q28, Q33, Q39 | 9 | __ / 9 |
| S3 — Data Transformation and Modeling | 22 % | Q1, Q8, Q13, Q17, Q22, Q26, Q31, Q35, Q40, Q45 | 10 | __ / 10 |
| S4 — Working with Lakeflow Jobs | 16 % | Q2, Q10, Q16, Q23, Q29, Q36, Q42 | 7 | __ / 7 |
| S5 — Implementing CI/CD | 10 % | Q6, Q14, Q24, Q34, Q43 | 5 | __ / 5 |
| S6 — Troubleshooting, Monitoring & Optimization | 10 % | Q9, Q21, Q30, Q41 | 4 | __ / 4 |
| S7 — Governance and Security | 15 % | Q4, Q12, Q19, Q27, Q32, Q38, Q44 | 7 | __ / 7 |
| **Total** | 100 % | | **45** | **__ / 45** |

**Lecture du score**
- **≥ 36/45 (80 %)** : prêt. Ne revois que les questions ratées et ta fiche d'erreurs.
- **30–35** : zone grise. Reprends les 2 sections les plus faibles (règle 70/30), puis refais l'examen dans une semaine.
- **< 30** : décale la révision intensive sur les sections sous 60 % avant de réserver ou de garder la date.

Pour chaque erreur, note dans ta fiche d'erreurs le **piège** (pas la réponse) : par exemple « bornes JDBC ≠ filtre », « explode élimine les nulls », « pas de DENY en UC ».
