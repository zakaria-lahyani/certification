# Examen blanc — Databricks DE Professional

> 60 questions · 120 minutes · conditions réelles : pas de doc, chrono lancé. Visé : ≥ 80 %.
> Reporter le score par section dans [suivi.md](suivi.md).
> Gardé intact pour le **lundi 5 juillet 2027** (S11, 11 jours avant l'examen du ven. 16 juil.) : ne pas l'ouvrir avant.
>
> Calé sur le guide officiel publié le 9 oct. 2026 (9 sections, mêmes pondérations). Questions en anglais comme le vrai examen, corrigé et explications en français. Faits vérifiés sur docs.databricks.com en déc. 2026. Anciens noms et retraits : voir la table [Retraits et renommages](fiche-synthese.md#retraits-et-renommages).

---

## Questions

### Q1
A team owns 300 Unity Catalog **managed** Delta tables and 40 **external** Delta tables. A nightly job runs `OPTIMIZE`, `VACUUM` and `ANALYZE TABLE … COMPUTE STATISTICS` on all 340 tables. Predictive optimization is enabled at the account level (the default). The team wants to remove as much of this maintenance code as possible without degrading performance.

What should they do?

- A. Delete the job entirely: predictive optimization maintains every Delta table registered in Unity Catalog, managed or external.
- B. Keep the job for the managed tables, because predictive optimization runs `OPTIMIZE` but never `VACUUM`.
- C. Remove the maintenance for the managed tables and keep it only for the external tables, because predictive optimization runs `OPTIMIZE`, `VACUUM` and `ANALYZE` on Unity Catalog managed tables only.
- D. Rewrite the job to use `OPTIMIZE … ZORDER BY` so that predictive optimization takes over the Z-ordering automatically.

### Q2
A Structured Streaming query runs on classic compute:

```python
(events
  .withWatermark("event_time", "10 minutes")
  .groupBy(window("event_time", "5 minutes"), "device_id")
  .agg(count("*").alias("n"))
  .writeStream
  .outputMode("append")
  .option("checkpointLocation", "/Volumes/ops/chk/device_counts")
  .toTable("gold.device_counts"))
```

The latest `event_time` processed so far is 10:14. When is the row for window `[10:00, 10:05)` of device `d1` written to the target, and what happens to an event for that window (`event_time` = 10:02) that arrives after the row has been written?

- A. The row is rewritten at the end of every micro-batch while the count changes; the late event updates the row.
- B. The row is written once, only after the watermark (max event time seen − 10 minutes) passes 10:05, i.e. after an event with `event_time` ≥ 10:15 has been processed; the window state is then evicted and the late event is not reflected in the target.
- C. The row is written as soon as the wall clock passes 10:05; the late event creates a second row for the same window.
- D. The row is never written, because the append output mode cannot be used with aggregations.

### Q3
An engineer reads JSON order events from Kafka:

```python
schema = "order_id STRING, amount DOUBLE, ts TIMESTAMP"

raw = (spark.readStream.format("kafka")
       .option("kafka.bootstrap.servers", "broker:9092")
       .option("subscribe", "orders")
       .option("startingOffsets", "earliest")
       .load())

parsed = raw.select(from_json(col("value"), schema).alias("o")).select("o.*")
```

The query fails at analysis time with a data type mismatch on `from_json`. What is the fix?

- A. Add `.option("valueDeserializer", "json")` to the Kafka reader.
- B. Replace `startingOffsets` `earliest` with `latest`.
- C. Read the topic with `format("cloudFiles")` and `cloudFiles.format = "kafka"`.
- D. Cast the binary `value` column to a string before parsing: `from_json(col("value").cast("string"), schema)`.

### Q4
The table `bronze.customer_updates` contains several versions of each `customer_id`, with an `updated_at` timestamp. The engineer needs only the latest version of each customer, in one SQL statement.

Which query is correct?

- A. `SELECT * FROM bronze.customer_updates QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) = 1`
- B. `SELECT DISTINCT customer_id, * FROM bronze.customer_updates`
- C. `SELECT customer_id, MAX(updated_at), * FROM bronze.customer_updates GROUP BY customer_id`
- D. `SELECT * FROM bronze.customer_updates WHERE RANK() OVER (PARTITION BY customer_id ORDER BY updated_at DESC) = 1`

### Q5
A Lakeflow job has six tasks: `extract_a` and `extract_b` (2 hours each, expensive) → `transform` → `load_silver` → `load_gold` and `publish`. Last night `transform` failed because the job parameter `run_date` was passed as `2026/12/01` instead of `2026-12-01`. The downstream tasks were skipped. The extracts succeeded.

How should the engineer recover with the least time and cost?

- A. Click **Run now with different parameters** and pass `run_date = 2026-12-01`.
- B. Delete the failed run, fix the default parameter value, and wait for the next scheduled run.
- C. Use **Repair run** on the failed run and override `run_date` with `2026-12-01`; only `transform` and the skipped downstream tasks are rerun.
- D. Remove the two extract tasks from the job definition, then repair the run so that they cannot be rerun.

### Q6
In a Lakeflow pipeline, `silver.orders` is a streaming table fed by Auto Loader (append-only). `gold.orders_enriched` joins orders with `dim_customer` to add the customer segment. `dim_customer` is updated in place every day with `MERGE`. The business requires that, when a customer's segment changes, **all** their historical orders in `gold.orders_enriched` show the new segment after the next refresh. The gold object is refreshed hourly; a few minutes of latency are acceptable.

How should `gold.orders_enriched` be defined?

- A. As a streaming table with a stream-static join, because every micro-batch joins against the latest version of `dim_customer`, which updates historical rows.
- B. As a materialized view, because each refresh returns results that reflect the current state of all its inputs (computed incrementally when possible), so dimension changes are applied to historical orders.
- C. As a streaming table that reads `dim_customer` as a stream with `skipChangeCommits`, so updates are propagated.
- D. As a temporary view in the pipeline, because it is recomputed and published to the catalog for BI tools.

### Q7
A governance engineer runs:

```sql
CREATE FUNCTION gov.fn.mask_email(email STRING) RETURNS STRING
  RETURN concat('***@', split_part(email, '@', 2));

CREATE POLICY mask_pii_email
ON SCHEMA prod.crm
COLUMN MASK gov.fn.mask_email
TO `account users` EXCEPT `pii_readers`
FOR TABLES
MATCH COLUMNS has_tag_value('pii', 'email') AS e
ON COLUMN e;
```

Which statement is true?

- A. The policy applies only to tables that exist when it is created; new tables need `ALTER TABLE … ALTER COLUMN … SET MASK`.
- B. Members of `pii_readers` see masked values; all other users see the email in clear.
- C. A column tagged `pii = email` in `prod.sales.leads` is also masked, because governed tags are defined at account level.
- D. A table created next month in `prod.crm` with a column tagged `pii = email` is masked automatically for every user except members of `pii_readers`.

### Q8
The platform team must list, with SQL, every Lakeflow job run that **failed** during the last 30 days, with the job name, across all workspaces of the account located in the same cloud region.

Which approach works?

- A. From a workspace in that region, query `system.lakeflow.job_run_timeline` filtered on `result_state = 'FAILED'` and the time window, and join `system.lakeflow.jobs` (latest record per `job_id`) to get the name.
- B. Query `system.billing.usage` and filter rows whose `usage_metadata.job_run_id` has a failed status column.
- C. Call the Jobs API `runs/list` endpoint once in any workspace; it returns the runs of all workspaces of the account.
- D. Query `system.compute.clusters` filtered on the cluster termination code.

### Q9
A team is moving to Declarative Automation Bundles. Today, shared transformation logic is pulled into notebooks with `%run`, which makes it hard to test. They want modular code, unit tests that run with `pytest` both locally and in GitHub Actions, and deployment of two jobs and one pipeline to `dev` and `prod`.

Which project structure best meets these goals?

- A. One `databricks.yml` that inlines all notebook source code, with tests written as extra notebook cells.
- B. `databricks.yml` at the root (bundle name, `include: resources/*.yml`, `dev`/`prod` targets); reusable logic in a Python package under `src/<package>/` built as a wheel artifact and referenced by the tasks; job and pipeline definitions in `resources/*.yml`; `pytest` tests in `tests/` that import the package.
- C. Keep the `%run` chains, store the notebooks in a Git folder, and let CI copy them to production with `databricks workspace import`.
- D. Create one bundle per job, each containing its own copy of the shared code, so that each can be deployed independently.

### Q10
A SQL warehouse query on an 8 TB table `events`, liquid-clustered by `event_date` (a DATE column derived from `event_ts`), is slow:

```sql
SELECT count(*) FROM events
WHERE date_format(event_ts, 'yyyy-MM-dd') = '2026-12-01';
```

The query profile shows that the scan reads almost every file and prunes almost nothing. What is the most effective fix?

- A. Scale the warehouse up; a larger warehouse prunes more files.
- B. Run `OPTIMIZE events ZORDER BY (event_ts)` on top of liquid clustering.
- C. Rewrite the predicate to filter directly on the clustering column, `WHERE event_date = DATE'2026-12-01'`: wrapping `event_ts` in a function prevents file statistics from being used for data skipping.
- D. Disable Photon on the warehouse so that the predicate is pushed down to the files.

### Q11
A UC managed fact table is 6 TB and grows by 5 GB per day. It is partitioned by `customer_id` (2 million distinct values), which has produced millions of tiny files. Most queries filter on a range of `event_date`, and some also filter on `customer_id`.

What layout should the engineer adopt?

- A. Keep the `customer_id` partitioning and add a nightly `ZORDER BY (event_date)`.
- B. Recreate the table without partitioning, using liquid clustering on `(event_date, customer_id)`.
- C. Repartition the table by `event_ts`, the raw event timestamp.
- D. Partition the table by `event_date` and `customer_id`.

### Q12
A pipeline contains:

```python
from pyspark import pipelines as dp
from pyspark.sql.functions import col, expr

dp.create_streaming_table("customers_hist")

dp.create_auto_cdc_flow(
  target = "customers_hist",
  source = "bronze_customers_cdc",
  keys = ["customer_id"],
  sequence_by = col("event_seq"),
  apply_as_deletes = expr("op = 'D'"),
  except_column_list = ["op", "event_seq"],
  stored_as_scd_type = "2",
  track_history_except_column_list = ["last_login"]
)
```

Which statement is correct?

- A. A change to `last_login` only creates a new version of the customer with a new `__START_AT`.
- B. Change events are applied in arrival order; `event_seq` is only used to remove exact duplicates.
- C. A delete event physically removes every historical version of the customer from the target.
- D. The current version of each customer is the row where `__END_AT IS NULL`, and a change to `last_login` only updates that current row in place without opening a new version.

### Q13
`bronze.events` has a `payload VARIANT` column. This query fails with `INVALID_VARIANT_CAST`:

```sql
SELECT payload:device.id::string                          AS device_id,
       variant_get(payload, '$.reading.value', 'double')  AS reading
FROM bronze.events;
```

Some devices send `"reading": {"value": "N/A"}`, and some rows have no `reading` field at all. The requirement is to return NULL in both cases without failing the query.

What should the engineer do?

- A. Replace `variant_get` with `try_variant_get(payload, '$.reading.value', 'double')`; a missing path already returns NULL with both functions.
- B. Wrap the expression in `coalesce(variant_get(...), 0)`.
- C. Use `payload:reading.value` without a cast; the result is automatically typed as DOUBLE.
- D. Convert the column to a string with `to_json` and use `get_json_object`, because VARIANT cannot return NULL for invalid values.

### Q14
A company must share a curated UC managed Delta table with an external partner. The partner uses pandas and Power BI and has **no Databricks account**. The partner's security policy forbids long-lived secrets, but the partner has an identity provider that issues JWTs.

Which approach fits?

- A. Databricks-to-Databricks sharing using the partner's metastore sharing identifier.
- B. A Clean Room in which the partner runs approved notebooks.
- C. Databricks-to-Open sharing with an OIDC federation policy for the recipient, so the partner exchanges JWTs from its own IdP for short-lived tokens instead of using a long-lived bearer token.
- D. A Lakehouse Federation connection created by the partner to the company's metastore.

### Q15
The `analysts` group must be able to read all current **and future** tables and views in schema `sales.gold`, and nothing else in catalog `sales`. What is the minimal set of grants?

- A. `GRANT USE CATALOG ON CATALOG sales TO analysts; GRANT USE SCHEMA, SELECT ON SCHEMA sales.gold TO analysts;`
- B. `GRANT SELECT ON CATALOG sales TO analysts;`
- C. `GRANT USE SCHEMA, SELECT ON SCHEMA sales.gold TO analysts;`
- D. `GRANT SELECT` on each existing table, plus a scheduled job that grants `SELECT` on new tables.

### Q16
A bundle defines this job:

```yaml
tasks:
  - task_key: count_rows
    notebook_task:
      notebook_path: ../src/count_rows.ipynb
  - task_key: check_threshold
    depends_on:
      - task_key: count_rows
    condition_task:
      op: EQUAL_TO
      left: "{{tasks.count_rows.values.ratio}}"
      right: "12"
  - task_key: full_reload
    depends_on:
      - task_key: check_threshold
        outcome: "true"
    notebook_task:
      notebook_path: ../src/full_reload.ipynb
  - task_key: incremental_load
    depends_on:
      - task_key: check_threshold
        outcome: "false"
    notebook_task:
      notebook_path: ../src/incremental_load.ipynb
```

`count_rows` runs `dbutils.jobs.taskValues.set(key="ratio", value=12.0)`. Which task runs after `check_threshold`?

- A. `full_reload`, because 12.0 is numerically equal to 12.
- B. Both `full_reload` and `incremental_load`.
- C. Neither: the condition task fails because task values must be integers.
- D. `incremental_load`, because `EQUAL_TO` (`==`) compares the operands as strings, and `12.0` is not equal to `12`.

### Q17
`silver.customers` has Change Data Feed enabled. A downstream job reads the changes since version 121 and applies them to `gold.customers` with a `MERGE` (upsert new and updated rows, delete deleted rows):

```sql
SELECT * FROM table_changes('silver.customers', 121);
```

How should the change rows be prepared before the `MERGE`?

- A. Keep all rows; `MERGE` automatically ignores pre-images and post-images.
- B. Exclude `_change_type = 'update_preimage'`, keep `insert`, `update_postimage` and `delete`, and when a key changed several times in the range keep only its row with the highest `_commit_version`.
- C. Keep only `insert` rows, because CDF records updates as a delete followed by an insert.
- D. Keep rows where `_change_type` is `'update'` or `'delete'`.

### Q18
A pipeline publishes its event log to `ops.monitoring.pipeline_events`. The engineer wants a dashboard showing the number of failed records per expectation and per dataset.

Which query logic is correct?

- A. Filter `event_type = 'update_progress'` and read `details:update_progress.expectations`.
- B. Query `system.lakeflow.pipeline_update_timeline` and read its `expectations` column.
- C. Filter `event_type = 'flow_progress'`, explode `from_json(details:flow_progress.data_quality.expectations, 'array<struct<name:string,dataset:string,passed_records:int,failed_records:int>>')`, and sum `failed_records` by dataset and expectation name.
- D. Query `system.access.audit` for `action_name = 'expectationFailed'`.

### Q19
In `databricks.yml`, target `dev` has `mode: development`. Developer `jdoe` runs `databricks bundle deploy -t dev`. The bundle contains a job with a daily schedule and a pipeline.

Which statement is true?

- A. The job is deployed as `[dev jdoe] <job name>` with its schedule paused, and the pipeline is deployed with `development: true`.
- B. The deployment fails, because development mode requires `run_as` to be a service principal.
- C. The job is deployed with its production name and an active schedule, overwriting the production job.
- D. Development mode forces `max_concurrent_runs = 1` and enables the deployment lock.

### Q20
A job is migrated from a classic job cluster to serverless compute. On the classic cluster, a cluster-scoped init script ran `pip install` of a private wheel from internal storage, plus a pinned `pandas` version. On serverless, the task fails because the library is missing.

What is the right fix?

- A. Attach the init script to serverless compute through a compute policy.
- B. Install the wheel as a cluster library on the serverless compute.
- C. Add `%pip install pyspark==3.5.0 mylib` at the top of the notebook so that versions are aligned.
- D. Upload the wheel to a Unity Catalog volume and declare it, with the pinned `pandas`, in the task's serverless environment dependencies (e.g. `/Volumes/main/libs/wheels/mylib-1.2-py3-none-any.whl`), with a fixed `environment_version`.

### Q21
Table `txns` contains, for account 1: (`2026-01-01`, 100), (`2026-01-02`, 10), (`2026-01-02`, 20). The engineer runs:

```sql
SELECT account_id, txn_date, amount,
       SUM(amount) OVER (PARTITION BY account_id ORDER BY txn_date) AS running
FROM txns;
```

What values of `running` are returned for account 1?

- A. 100, 110, 130
- B. 100, 10, 30
- C. 100, 130, 130
- D. 130, 130, 130

### Q22
`crm.customers` is a UC managed Delta table with deletion vectors enabled and the default 7-day `delta.deletedFileRetentionDuration`. For a GDPR erasure request, the engineer ran `DELETE FROM crm.customers WHERE customer_id = 'C-123'`. The data must be **physically** removed from storage.

What must happen next?

- A. Nothing: `DELETE` physically removes the rows from the data files.
- B. Run `REORG TABLE crm.customers APPLY (PURGE)` to rewrite the files that contain soft-deleted rows, then run `VACUUM` once the retention period has passed, to remove the old files.
- C. Disable the retention duration check, set `delta.deletedFileRetentionDuration = 'interval 0 hours'` and run `VACUUM crm.customers` immediately after the `DELETE`.
- D. Run `OPTIMIZE crm.customers ZORDER BY (customer_id)`.

### Q23
A team must continuously replicate inserts, updates and deletes from 40 tables of a SQL Server database into Unity Catalog managed tables, with minimal custom code. Deletes must be propagated.

Which approach fits?

- A. Enable change tracking (or CDC) on the source SQL Server tables, create a Unity Catalog connection, and configure a Lakeflow Connect SQL Server managed ingestion pipeline that writes to Unity Catalog.
- B. Create a Lakehouse Federation foreign catalog on SQL Server and read the foreign tables with `spark.readStream` to capture changes.
- C. Run a nightly JDBC full extract and overwrite the targets.
- D. Share the SQL Server tables with OpenSharing.

### Q24
A streaming query uses `foreachBatch`:

```python
def upsert_and_log(batch_df, batch_id):
    batch_df.createOrReplaceTempView("updates")
    batch_df.sparkSession.sql("""
      MERGE INTO silver.accounts t USING updates s
      ON t.account_id = s.account_id
      WHEN MATCHED THEN UPDATE SET *
      WHEN NOT MATCHED THEN INSERT *""")
    (batch_df.withColumn("batch_id", lit(batch_id))
       .write.mode("append")
       .saveAsTable("audit.account_events"))

(stream.writeStream
   .foreachBatch(upsert_and_log)
   .option("checkpointLocation", "/Volumes/ops/chk/accounts")
   .start())
```

After a failure in the middle of a micro-batch, the batch was replayed: `silver.accounts` is correct, but `audit.account_events` contains duplicate rows. What is the fix?

- A. Switch to `outputMode("complete")`.
- B. Delete the checkpoint and restart the query.
- C. Use `trigger(availableNow=True)` instead of the default trigger.
- D. Make the append idempotent with `.option("txnAppId", "accounts_audit").option("txnVersion", batch_id)`, so that Delta skips a replayed `batch_id`; `foreachBatch` only guarantees at-least-once.

### Q25
On a classic job cluster, many queries read the same 200 GB of Delta tables again and again. The data files change several times a day. The team wants faster repeated reads **without code changes**, and cached data must stay consistent when files change.

What should they do?

- A. Call `df.persist(StorageLevel.MEMORY_ONLY)` in every notebook.
- B. Use worker instance types with local SSDs, so the disk cache is enabled automatically: it caches remote Parquet/Delta files on local disk at first read and detects modified or deleted files by itself.
- C. Run `CACHE SELECT * FROM <table>` at the start of every job.
- D. Increase `spark.sql.shuffle.partitions`.

### Q26
A job is defined as follows:

```yaml
resources:
  jobs:
    nightly_etl:
      name: nightly_etl
      timeout_seconds: 5400
      health:
        rules:
          - metric: RUN_DURATION_SECONDS
            op: GREATER_THAN
            value: 2700
      email_notifications:
        on_duration_warning_threshold_exceeded:
          - oncall@example.com
        on_failure:
          - oncall@example.com
```

A run has now been running for 50 minutes. What has happened?

- A. The run was canceled at 45 minutes with a `TIMED_OUT` state.
- B. Nothing; notifications are only sent when the run fails.
- C. At 45 minutes a duration warning was sent to `oncall@example.com` and the run kept running; it will only be canceled (timed out) if it reaches 90 minutes.
- D. The run was automatically restarted on larger compute at 45 minutes.

### Q27
The data engineering team wants a phone-number normalization function written in Python (using the `phonenumbers` library). Analysts on SQL warehouses and pipelines in several workspaces attached to the same metastore must be able to call it, with access controlled centrally.

What should they build?

- A. A Unity Catalog Python function, `CREATE FUNCTION main.utils.normalize_phone(p STRING) RETURNS STRING LANGUAGE PYTHON …`, with the library declared in the function's environment, and `EXECUTE` granted to the consumers.
- B. A function registered with `spark.udf.register("normalize_phone", f)` in a shared notebook.
- C. A `pandas_udf` defined in a utility notebook that every consumer includes with `%run`.
- D. A dynamic view that applies `regexp_replace` to every phone column.

### Q28
A pipeline classifies 2 million support tickets with `ai_query` on a model serving endpoint. Occasionally the endpoint returns an error for a few rows, which fails the whole update. The requirement is to keep processing and store the failed rows in a quarantine table for retry.

What should the engineer do?

- A. Wrap the `ai_query` call in `try_cast`.
- B. Pass `modelParameters => named_struct('max_tokens', 0)` to avoid errors.
- C. Pass a `responseFormat` JSON schema, which guarantees the endpoint never returns an error.
- D. Call `ai_query(..., failOnError => false)`, which returns a STRUCT with `response` and `errorMessage`, and route rows with a non-null `errorMessage` to the quarantine table.

### Q29
A notebook task running on serverless compute for jobs became four times slower after a code change. The engineer wants to inspect stages, operators and shuffles to find the bottleneck.

What should they use?

- A. The Spark UI, opened from the job's compute page.
- B. The query profile of the run's queries (from the run output or the query history), because serverless compute does not provide the Spark UI.
- C. The Spark event logs downloaded through cluster log delivery.
- D. `spark.conf.set("spark.eventLog.enabled", "true")` in the notebook, then the Spark History Server.

### Q30
The engineer is creating a new UC managed table for self-service BI. Query patterns are unknown and will evolve. The team does not want to choose or maintain clustering keys.

Which option fits best?

- A. `CREATE TABLE … CLUSTER BY AUTO`, with predictive optimization enabled, so Databricks selects and evolves the clustering keys from the observed query workload.
- B. Partition the table by every column that is frequently filtered on.
- C. Enable deletion vectors only.
- D. Schedule a nightly `OPTIMIZE … ZORDER BY` on all columns.

### Q31
A job must ingest 60 tables listed by an upstream task `list_tables`, which sets a task value `tables` as a JSON array of objects (`{"name": ..., "mode": ...}`). At most 10 ingestions may run in parallel, and the ingestion notebook needs the table name and mode.

How should the job be built?

- A. A For each task nested inside another For each task, to process the tables in groups of 10.
- B. 60 separate notebook tasks in YAML, with `max_concurrent_runs: 10` on the job.
- C. A For each task with inputs `{{tasks.list_tables.values.tables}}` and concurrency 10, whose nested notebook task receives `table = {{input.name}}` and `mode = {{input.mode}}`.
- D. An If/else condition task that loops until all tables are processed.

### Q32
Analysts must run live, read-only queries on an operational PostgreSQL database from Databricks SQL, governed by Unity Catalog. Analysts must never see the database credentials.

Which setup is correct?

- A. Store the database password in a secret scope readable by analysts, and let them query with JDBC from notebooks.
- B. Configure a Lakeflow Connect PostgreSQL ingestion pipeline, so that analysts query the source live.
- C. Let each analyst create a personal foreign catalog with their own database credentials.
- D. A metastore admin (or a user with `CREATE CONNECTION`) creates a connection that stores the credentials (ideally from secrets); a user with `CREATE CATALOG` and `CREATE FOREIGN CATALOG` on the connection (or its owner) creates a foreign catalog; analysts receive `USE CATALOG`, `USE SCHEMA` and `SELECT` on the foreign catalog.

### Q33
An operations team must be able to start a production job (including with different parameters), cancel its runs and view its logs, but must not modify the job's tasks or settings. Which job permission follows least privilege?

- A. CAN VIEW
- B. CAN MANAGE RUN
- C. IS OWNER
- D. CAN MANAGE

### Q34
A pipeline defines:

```python
rules = {
  "valid_id":     "id IS NOT NULL",
  "valid_amount": "amount IS NOT NULL AND amount > 0",
}
```

Which implementation writes valid rows to `orders_clean` and invalid rows to `orders_quarantine`, without failing the pipeline?

- A.
  ```python
  @dp.table(name="orders_clean")
  @dp.expect_all_or_drop(rules)
  def orders_clean():
      return spark.readStream.table("bronze.orders")

  @dp.table(name="orders_quarantine")
  def orders_quarantine():
      return (spark.readStream.table("bronze.orders")
              .filter(f"NOT ({' AND '.join(rules.values())})"))
  ```
- B. `@dp.expect_all_or_fail(rules)` on `orders_clean`, and `orders_quarantine` reading the rows rejected by the failure.
- C. `@dp.expect_all(rules)` on `orders_clean` only; the invalid rows are moved to quarantine automatically.
- D. `@dp.expect_all_or_drop(rules)` on both `orders_clean` and `orders_quarantine`.

### Q35
A unit test contains:

```python
from pyspark.testing import assertDataFrameEqual
from pyspark.sql import functions as F

def add_vat(df):
    return df.withColumn("ttc", F.round(F.col("ht") * 1.2, 2))

input_df = spark.createDataFrame([(1, 50.0), (2, 100.0)], "id int, ht double")
actual = input_df.transform(add_vat)
expected = spark.createDataFrame([(2, 100.0, 120.0), (1, 50.0, 60.0)],
                                 "id int, ht double, ttc double")

assertDataFrameEqual(actual, expected)
```

What is the result?

- A. The test fails because the rows are not in the same order.
- B. The test fails because `DataFrame.transform` cannot be used in tests.
- C. The test passes: by default `assertDataFrameEqual` ignores row order (`checkRowOrder=False`) and compares schemas and values.
- D. The test passes only if `checkRowOrder=True` is added.

### Q36
A batch job performs a `FULL OUTER JOIN` between `orders` (3 TB) and `payments` (2 TB) on `customer_id`, executed as a sort-merge join. AQE is enabled (default). The profile shows one join task reading 60 GB while the median is 300 MB: millions of rows on both sides have `customer_id = 'UNKNOWN'`.

Why is AQE not fixing the skew, and what should the engineer do?

- A. AQE handles skew only for broadcast joins; add a `BROADCAST(payments)` hint.
- B. AQE is automatically disabled when Photon is enabled; disable Photon.
- C. Set `spark.sql.shuffle.partitions` to 10000; more partitions spread a single hot key across tasks.
- D. AQE skew handling works for sort-merge and shuffle hash joins, but it cannot split skewed partitions on either side of a `FULL OUTER` join; handle the hot key explicitly (e.g. process the `'UNKNOWN'` rows separately or salt the key) and union the results.

### Q37
A metric view is defined as:

```sql
CREATE OR REPLACE VIEW gold.sales_metrics
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
source: gold.fact_sales
fields:
  - name: region
    expr: region
  - name: order_month
    expr: DATE_TRUNC('MONTH', order_date)
measures:
  - name: net_revenue
    expr: SUM(gross_amount - discount_amount - refund_amount)
$$;
```

Which query returns net revenue per region?

- A. `SELECT region, SUM(net_revenue) FROM gold.sales_metrics GROUP BY region`
- B. `SELECT region, MEASURE(net_revenue) FROM gold.sales_metrics GROUP BY region`
- C. `SELECT * FROM gold.sales_metrics`
- D. `SELECT region, net_revenue FROM gold.sales_metrics`

### Q38
FinOps asks to notify a Slack channel when the DBUs consumed today by workloads tagged `team = growth` exceed 500. The check must run every hour.

What should the engineer implement?

- A. A SQL query on `system.billing.usage` (filter `custom_tags['team'] = 'growth'`, today's usage) with a Databricks SQL alert: condition `> 500`, hourly schedule, Slack notification destination.
- B. A job health rule on `RUN_DURATION_SECONDS` for every job of the team.
- C. A pipeline expectation `expect_or_fail` on the usage table.
- D. A compute policy that limits the DBUs per hour of the team's clusters.

### Q39
A nightly serverless job has 8 tasks. It starts at 1 a.m., runs for 1 hour, and its SLA is 6 a.m. Reducing cost is the priority. One task calls an external payment API that is not idempotent and must never be executed twice automatically.

Which configuration fits?

- A. Keep performance-optimized mode and set `max_retries: 3` on the payment task.
- B. Move the job to an all-purpose cluster, because retries cannot be disabled on serverless.
- C. Turn off **Performance optimized** (standard mode costs less and its typical 4–6 minute startup is acceptable), and on the payment task uncheck **Enable serverless auto-optimization (may include additional retries)**.
- D. Enable high memory for every task to avoid failures and therefore retries.

### Q40
A bundle contains:

```yaml
variables:
  catalog:
    default: dev_cat

targets:
  dev:
    mode: development
    default: true
  prod:
    mode: production
    variables:
      catalog: prod_cat
```

The CI runs:

```bash
BUNDLE_VAR_catalog=uat_cat databricks bundle deploy -t prod --var="catalog=hotfix_cat"
```

Which value does `${var.catalog}` take?

- A. `prod_cat`, because target values override every other source.
- B. `dev_cat`, because it is the default value.
- C. `uat_cat`, because environment variables take precedence over command-line options.
- D. `hotfix_cat`, because `--var` has the highest precedence, followed by `BUNDLE_VAR_` environment variables, the `variable-overrides.json` file, the target values and the default.

### Q41
A retailer and a consumer-goods brand, both on Databricks with Unity Catalog and serverless compute, want to measure their audience overlap on hashed emails. Neither may see the other's rows, only aggregated results may come out, and both must agree on the code that runs.

Which solution fits?

- A. A Clean Room: each party adds its tables, the analysis notebook must be approved by the other collaborator before it runs, and results are written to output tables.
- B. Databricks-to-Databricks sharing of each party's tables, with the join run in each workspace.
- C. A Lakehouse Federation connection from each workspace to the other.
- D. ABAC row filters on the tables each party shares with the other.

### Q42
A 20 TB table is liquid-clustered by `event_date`. Queries now filter mostly on `tenant_id` and `event_type`. The engineer runs `ALTER TABLE events CLUSTER BY (tenant_id, event_type)`.

Which statement is true?

- A. The command immediately rewrites the 20 TB with the new keys.
- B. Existing data is not rewritten; new writes and later `OPTIMIZE` runs use the new keys, and `OPTIMIZE events FULL` is needed to recluster the existing data (which may take hours).
- C. The command fails: clustering keys cannot be changed without recreating the table.
- D. `ZORDER BY (tenant_id, event_type)` must also be run for the new keys to take effect.

### Q43
In PySpark, the engineer must find the orders whose `customer_id` does not exist in `dim_customer`, returning only the order columns. Which expression is correct and efficient?

- A. `orders.join(dim_customer, "customer_id", "left_semi")`
- B. `orders.join(dim_customer, "customer_id", "inner").filter(dim_customer.customer_id.isNull())`
- C. `orders.join(dim_customer, "customer_id", "left_anti")`
- D. `orders.crossJoin(dim_customer).filter(orders.customer_id != dim_customer.customer_id)`

### Q44
Customer national IDs are confidential. Analysts must join tables on the customer and count distinct customers, but must never see real IDs. The fraud team must occasionally re-identify a customer.

Which technique fits?

- A. Suppression: drop the ID column from the analytics tables.
- B. Generalization: keep only the first three characters of the ID.
- C. An unsalted SHA-256 hash of the ID.
- D. Tokenization: replace each ID with a consistent random token, and store the token-to-ID mapping in a restricted table that only the fraud team can read.

### Q45
An external orchestrator must trigger an existing Lakeflow job (`job_id` 123), pass `run_date`, and keep the run history on that job. Which call should it make?

- A. `POST /api/2.2/jobs/create` with the job definition and `run_date`, for each run.
- B. `POST /api/2.2/jobs/run-now` with `{"job_id": 123, "job_parameters": {"run_date": "2026-12-20"}}` (or the CLI equivalent `databricks jobs run-now`).
- C. `POST /api/2.2/jobs/reset` with the new parameter value, which starts a run.
- D. `POST /api/2.2/jobs/runs/submit` with `job_id: 123`, which attaches a one-time run to the existing job.

### Q46
To improve discoverability, a table needs a business description that is searchable in Catalog Explorer, and the column `email` must be classified as `pii` using a centrally controlled set of values.

What should the engineer do?

- A. `COMMENT ON TABLE crm.customers IS '…'` and `ALTER TABLE crm.customers ALTER COLUMN email SET TAGS ('pii' = 'email')`, using a governed tag whose allowed values and assignment permissions are managed centrally.
- B. Put the description and the classification in the table name, e.g. `customers_pii_email`.
- C. Store descriptions and classifications in a separate Delta metadata table.
- D. Put the description and the classification in `TBLPROPERTIES` only.

### Q47
A CI pipeline written in Python must check the result state and duration of every run of job 123 during the last 24 hours. Which approach fits?

- A. `w.jobs.get(job_id=123)` with the Databricks SDK.
- B. `w.clusters.events(...)` on the job cluster.
- C. `w.jobs.list_runs(job_id=123, start_time_from=<epoch ms>)` with the Databricks SDK (`GET /api/2.2/jobs/runs/list`), reading the state and timing fields of each run.
- D. A query on `system.access.audit` filtered on the job ID.

### Q48
A bronze table is defined in a pipeline:

```python
@dp.table(name="bronze_devices")
def bronze_devices():
    return (spark.readStream.format("cloudFiles")
        .option("cloudFiles.format", "json")
        .option("cloudFiles.schemaEvolutionMode", "<MODE>")
        .load("/Volumes/raw/iot/devices/"))
```

The upstream team adds fields without notice. Requirements: the stream must never fail or restart because of new fields, the bronze schema must not change without review, and the data in the new fields must not be lost.

Which mode should replace `<MODE>`?

- A. `addNewColumns`
- B. `failOnNewColumns`
- C. `none`
- D. `rescue`

### Q49
A query on classic compute joins `fact_sales` (15 TB) with `dim_product` (400 MB). The query profile shows a sort-merge join with a huge shuffle of `fact_sales`. Workers have 64 GB of memory. AQE did not convert the join to a broadcast join.

What should the engineer do?

- A. Add a `/*+ BROADCAST(dim_product) */` hint, so the dimension is broadcast to every executor and `fact_sales` is not shuffled.
- B. Add a `/*+ SHUFFLE_MERGE(dim_product) */` hint.
- C. Disable AQE.
- D. Partition `fact_sales` by `product_id`.

### Q50
PDF files and images land in a Unity Catalog volume. They must be ingested incrementally into a bronze table that keeps the file content for downstream document processing.

Which approach fits?

- A. Auto Loader with `cloudFiles.format = "text"`.
- B. Auto Loader with `cloudFiles.format = "binaryFile"` (optionally `pathGlobFilter = "*.pdf"`); each row contains `path`, `modificationTime`, `length` and `content`.
- C. `read_files` with `format => 'json'`.
- D. `COPY INTO` with `FILEFORMAT = PARQUET`.

### Q51
A team does not use bundles yet. Notebooks in the production workspace must always match the `main` branch after a pull request is merged, and nobody may edit production code by hand.

Which setup follows the recommended practice?

- A. Each engineer pulls `main` into their own Git folder in production.
- B. An engineer manually imports the notebooks into production after each merge.
- C. Give every user CAN MANAGE on the production Git folder so that anyone can pull.
- D. A production Git folder that most users can only run, updated only by automation (e.g. GitHub Actions calling the Repos API or SDK to check out the latest `main`) when a PR is merged; jobs reference the notebooks in that folder.

### Q52
In a **triggered** pipeline, `silver_payments` has `@dp.expect_or_fail("positive_amount", "amount > 0")`. `silver_refunds` is an independent flow in the same pipeline. One record with `amount = -5` arrives.

What happens?

- A. The record is written and flagged in the metrics, and the update succeeds.
- B. The record is dropped and the dropped count is logged.
- C. The `silver_payments` update fails and its transaction is rolled back atomically; the independent `silver_refunds` flow is not stopped; the data or rule must be fixed before reprocessing.
- D. All the tables of the pipeline are rolled back, including flows that already completed.

### Q53
Hundreds of tables are ingested continuously (batch and streaming), and new tables and columns appear regularly. PII columns must be detected and masked automatically for non-privileged users, including in new tables.

Which approach fits?

- A. Enable Unity Catalog data classification with automatic tagging on the catalog (it scans new tables and columns incrementally and applies classification tags to detected columns), and define ABAC column-mask policies on the catalog that match those tags.
- B. Review new tables every week and run `ALTER TABLE … ALTER COLUMN … SET MASK` on each PII column.
- C. Add `regexp_replace` calls in every pipeline to remove PII patterns.
- D. Create a dynamic view for each table.

### Q54
A team builds 25 bronze → silver → gold transformations (streaming and batch) in SQL and Python. They want automatic dependency resolution between datasets, managed checkpoints and retries, built-in data quality metrics, and minimal orchestration code. They do not need custom stateful logic.

Which approach fits best?

- A. One Structured Streaming job per transformation, with checkpoints managed by hand.
- B. Lakeflow Spark Declarative Pipelines (streaming tables, materialized views and expectations).
- C. `foreachBatch` for every transformation.
- D. Lakeflow Jobs with notebooks running batch `spark.sql` statements only.

### Q55
A 40 TB table is partitioned by `ingest_date`. A nightly `OPTIMIZE … ZORDER BY (customer_id, product_id)` takes 5 hours and rewrites a large share of the data. The filter columns change every quarter. Predictive optimization is enabled.

What should the engineer do?

- A. Keep Z-ordering: predictive optimization will run the `ZORDER` automatically.
- B. Add `customer_id` and `product_id` as extra partition columns.
- C. Add more columns to the `ZORDER BY`.
- D. Migrate to liquid clustering, removing the partitioning and Z-ordering it is not compatible with: clustering is incremental, keys can be changed with `ALTER TABLE … CLUSTER BY` without rewriting the data, and predictive optimization can run `OPTIMIZE` automatically.

### Q56
Security wants to know who dropped the table `finance.gold.budget` yesterday, and from which IP address. Which source should the engineer query?

- A. `system.billing.usage`
- B. `DESCRIBE HISTORY finance.gold.budget`
- C. `system.access.audit`, filtered on `service_name = 'unityCatalog'` and `action_name = 'deleteTable'` with the table name in `request_params`, reading `user_identity` and `source_ip_address`.
- D. `system.lakeflow.jobs`

### Q57
A star schema for sales analytics has `fact_sales` (12 TB, 3 billion rows per year) joined with `dim_date`, `dim_store` and `dim_product` (each under 1 GB). Dashboards mostly filter on a date range and a store, and show daily revenue by store and product category.

Which design fits best?

- A. `fact_sales` as a UC managed table liquid-clustered by `(date_key, store_key)`, small unpartitioned dimension tables, and a materialized view of daily revenue by store and category that the dashboards read.
- B. One wide denormalized table partitioned by `store_key` and `product_key`.
- C. Each dimension table partitioned by its primary key.
- D. Streaming tables for the gold aggregates, because they recompute the full aggregate at each refresh.

### Q58
A job on a classic job cluster has become slow: stage 12 (an aggregation followed by a join) now takes 40 minutes. The engineer wants to confirm memory pressure and skew.

Where should they look first?

- A. The output of the notebook cells.
- B. The Spark UI: in the **Stages** tab, the detail of stage 12 (task summary metrics comparing the max and median duration and shuffle read size, and the **Spill (Memory)** / **Spill (Disk)** columns), then the executor logs in the cluster logs for OOM or GC errors.
- C. `system.billing.usage` for the job's DBUs.
- D. The query history of a SQL warehouse.

### Q59
An external engine (Trino or Spark outside Databricks) owned by another team must **read and write** a table that Databricks pipelines also use. The table must be governed by Unity Catalog and stored in the open Iceberg format.

Which option fits?

- A. A foreign Iceberg table registered through catalog federation.
- B. A Delta table with Iceberg reads (UniForm), to which the external engine writes through the Iceberg metadata.
- C. A Unity Catalog managed Iceberg table, which the external engine accesses through the Unity Catalog Iceberg REST Catalog API.
- D. A nightly export of the table to Parquet files that the external engine loads.

### Q60
The group `analysts` has `SELECT` on schema `hr.core`. User `bob` belongs to `analysts`. An admin runs `REVOKE SELECT ON TABLE hr.core.salaries FROM bob`, but Bob can still read the table.

Why, and how should this be fixed?

- A. `REVOKE` only takes effect after a cluster restart.
- B. The admin should run `DENY SELECT ON TABLE hr.core.salaries TO bob`.
- C. Unity Catalog applies revokes after 24 hours.
- D. Bob gets `SELECT` through his group's schema-level grant, which is inherited by every table in the schema; the table-level `REVOKE` only removes a direct grant to Bob, which did not exist. Unity Catalog privileges are additive and there is no `DENY` statement: restructure the grants (e.g. move `salaries` to a schema not granted to `analysts`, or grant per table) or remove Bob from the group.

---

## Corrigé

| Q | Réponse | Section | Objectif (court) |
|---|---|---|---|
| 1 | C | S5 Coût & perf | Predictive Optimization : managées UC seulement |
| 2 | B | S1 Code | Watermark + mode append |
| 3 | D | S2 Ingestion | Kafka : `value` binaire |
| 4 | A | S3 Manipulation | Dédoublonnage `QUALIFY ROW_NUMBER()` |
| 5 | C | S8 Debug & déploiement | Repair run + surcharge de paramètre |
| 6 | B | S1 Code | ST vs MV : dimension mise à jour |
| 7 | D | S6 Sécurité | Politique ABAC de masquage de colonne |
| 8 | A | S4 Monitoring | `system.lakeflow.job_run_timeline` |
| 9 | B | S1 Code | Structure de projet d'un bundle |
| 10 | C | S5 Coût & perf | Query profile : pas de data skipping |
| 11 | B | S9 Modélisation | Partitionnement vs grain → Liquid Clustering |
| 12 | D | S1 Code | AUTO CDC SCD2 + `track_history_except` |
| 13 | A | S3 Manipulation | VARIANT : `try_variant_get` |
| 14 | C | S2 Ingestion | OpenSharing Databricks-to-Open + OIDC |
| 15 | A | S7 Gouvernance | Héritage des droits au niveau schéma |
| 16 | D | S1 Code | If/else : `==` compare des chaînes |
| 17 | B | S5 Coût & perf | CDF : `_change_type` |
| 18 | C | S4 Monitoring | Event log : métriques d'expectations |
| 19 | A | S8 Debug & déploiement | Bundle `mode: development` |
| 20 | D | S1 Code | Dépendances serverless (wheel en volume) |
| 21 | C | S3 Manipulation | Fenêtre : cadre RANGE par défaut |
| 22 | B | S6 Sécurité | RGPD : DELETE → REORG PURGE → VACUUM |
| 23 | A | S2 Ingestion | Lakeflow Connect SQL Server |
| 24 | D | S1 Code | `foreachBatch` idempotent (`txnVersion`) |
| 25 | B | S5 Coût & perf | Cache disque |
| 26 | C | S4 Monitoring | Règles de santé d'un job (durée) |
| 27 | A | S1 Code | Fonction Python UC |
| 28 | D | S3 Manipulation | `ai_query` avec `failOnError => false` |
| 29 | B | S8 Debug & déploiement | Serverless : query profile, pas de Spark UI |
| 30 | A | S5 Coût & perf | `CLUSTER BY AUTO` |
| 31 | C | S1 Code | Tâche For each |
| 32 | D | S2 Ingestion | Lakehouse Federation : connexion + droits UC |
| 33 | B | S6 Sécurité | ACL de job : CAN MANAGE RUN |
| 34 | A | S3 Manipulation | Expectations : quarantaine |
| 35 | C | S1 Code | `assertDataFrameEqual` |
| 36 | D | S5 Coût & perf | AQE : skew et FULL OUTER JOIN |
| 37 | B | S9 Modélisation | Metric view : `MEASURE()` |
| 38 | A | S4 Monitoring | Alerte SQL sur coûts |
| 39 | C | S1 Code | Serverless : mode standard + sans auto-optimisation |
| 40 | D | S8 Debug & déploiement | Précédence des variables de bundle |
| 41 | A | S2 Ingestion | Clean Rooms |
| 42 | B | S5 Coût & perf | Changer les clés + `OPTIMIZE FULL` |
| 43 | C | S3 Manipulation | Jointure `left_anti` |
| 44 | D | S6 Sécurité | Tokenisation (pseudonymisation réversible) |
| 45 | B | S1 Code | API Jobs `run-now` + `job_parameters` |
| 46 | A | S7 Gouvernance | Commentaires et governed tags |
| 47 | C | S4 Monitoring | SDK/API `runs/list` |
| 48 | D | S1 Code | Auto Loader `schemaEvolutionMode = rescue` |
| 49 | A | S5 Coût & perf | Query profile : hint BROADCAST |
| 50 | B | S2 Ingestion | Auto Loader `binaryFile` |
| 51 | D | S8 Debug & déploiement | CI/CD avec Git folder de production |
| 52 | C | S3 Manipulation | `expect_or_fail` |
| 53 | A | S6 Sécurité | Data classification + ABAC |
| 54 | B | S1 Code | Structured Streaming vs Declarative Pipelines |
| 55 | D | S5 Coût & perf | Liquid Clustering vs partitionnement/ZORDER |
| 56 | C | S4 Monitoring | `system.access.audit` |
| 57 | A | S9 Modélisation | Modèle en étoile + MV |
| 58 | B | S8 Debug & déploiement | Spark UI : spill et skew |
| 59 | C | S2 Ingestion | Table Iceberg managée UC + REST Catalog |
| 60 | D | S7 Gouvernance | Droits additifs, pas de DENY |

Répartition des bonnes réponses : A = 15 · B = 15 · C = 15 · D = 15.

---

## Explications

### Q1 — C
Predictive Optimization lance automatiquement `OPTIMIZE`, `VACUUM` et `ANALYZE` **uniquement sur les tables managées UC**. Les tables externes restent à ta charge.
A est faux parce que les tables externes sont exclues. B est faux parce que `VACUUM` fait bien partie des opérations. D est faux parce que Predictive Optimization ne lance **jamais** `ZORDER`.
https://docs.databricks.com/aws/en/optimizations/predictive-optimization

### Q2 — B
En mode append, une fenêtre n'est écrite qu'**une fois finalisée**, c'est-à-dire quand le watermark (max(event_time) − 10 min) dépasse sa fin. Ici, il faut avoir vu un événement ≥ 10:15. L'état est ensuite purgé, donc l'événement tardif n'est pas pris en compte.
A décrit le mode update. C est faux parce que le temps de l'horloge ne compte pas, seul le temps des événements compte. D est faux parce qu'append fonctionne avec une agrégation si un watermark est défini.
https://docs.databricks.com/aws/en/structured-streaming/watermarks

### Q3 — D
La source Kafka expose `key` et `value` en **binaire**. Il faut un `CAST(value AS STRING)` avant `from_json`.
`valueDeserializer` n'est pas une option du lecteur Kafka de Spark (A). `startingOffsets` ne change pas le type de la colonne (B). Auto Loader ne lit pas Kafka (C).
https://docs.databricks.com/aws/en/connect/streaming/kafka

### Q4 — A
`QUALIFY` filtre sur le résultat d'une fonction de fenêtre. `ROW_NUMBER()` garantit une seule ligne par clé, même en cas d'égalité.
B ne dédoublonne pas par clé. C est invalide : `*` contient des colonnes non agrégées. D est invalide parce qu'une fonction de fenêtre est interdite dans `WHERE`, et `RANK()` pourrait de toute façon renvoyer des ex æquo.
https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-qualify

### Q5 — C
Repair run relance uniquement les tâches en échec, annulées ou sautées, avec leurs dépendantes. On peut y surcharger les paramètres. Les extractions réussies ne sont pas relancées.
A relance les 6 tâches, dont 4 h d'extraction. B perd une nuit. D est interdit : le graphe de tâches doit rester identique à celui du run d'origine pour pouvoir le réparer.
https://docs.databricks.com/aws/en/jobs/repair-job-failures

### Q6 — B
Une streaming table traite chaque ligne **une seule fois**. Avec une jointure stream-static, les lignes déjà écrites ne sont jamais revues quand la dimension change. Une **materialized view** renvoie à chaque refresh un résultat cohérent avec l'état courant des sources.
A est faux parce que l'historique n'est pas recalculé. C : `skipChangeCommits` **ignore** les mises à jour au lieu de les propager. D : une vue temporaire n'est pas publiée dans le catalogue.
https://docs.databricks.com/aws/en/ldp/materialized-views

### Q7 — D
Une politique ABAC s'applique à toutes les tables de son périmètre (`ON SCHEMA prod.crm`), **y compris les futures**, dès qu'une colonne porte le tag. `EXCEPT` exclut `pii_readers` du masque.
A est faux : c'est justement ce que l'ABAC évite. B inverse le rôle de `EXCEPT`. C est faux parce que la politique est limitée au schéma `prod.crm`.
https://docs.databricks.com/aws/en/data-governance/unity-catalog/abac/policies

### Q8 — A
`system.lakeflow.job_run_timeline` contient `result_state` (`FAILED`…). Les tables `system.lakeflow` sont **régionales** : elles couvrent tous les workspaces du compte dans la région. `system.lakeflow.jobs` est en SCD2, d'où le « dernier enregistrement par job ».
B : la table de facturation n'a pas d'état de run. C : l'API Jobs ne couvre qu'un seul workspace. D : on y trouve des clusters, pas des runs.
https://docs.databricks.com/aws/en/admin/system-tables/jobs

### Q9 — B
C'est la structure recommandée : un package Python sous `src/`, construit en wheel (section `artifacts`), des ressources séparées dans `resources/*.yml` via `include`, des cibles dev/prod et des tests `pytest` qui importent le package.
A et C gardent un code non modulaire et non testable. D duplique le code partagé, ce qui garantit des écarts entre copies.
https://docs.databricks.com/aws/en/dev-tools/bundles/python-wheel

### Q10 — C
Le data skipping repose sur les statistiques min/max par fichier des colonnes filtrées. Appliquer une fonction à la colonne (`date_format(event_ts…)`) empêche de les utiliser, et le filtre ne porte même pas sur la clé de clustering. Filtrer directement sur `event_date` rétablit le pruning.
A ajoute de la puissance, pas du pruning. B : ZORDER est incompatible avec le Liquid Clustering. D n'a pas de sens.
https://docs.databricks.com/aws/en/sql/user/queries/query-profile

### Q11 — B
Règles Databricks : ne pas partitionner sous 1 To, viser au moins 1 Go par partition, et ne partitionner que sur des colonnes de faible cardinalité. Entre 1 et 100 To, privilégier le Liquid Clustering. Partitionner par `customer_id` (2 M de valeurs) produit des petits fichiers. Le Liquid Clustering sur `(event_date, customer_id)` sert les deux types de filtre.
A garde le problème des petits fichiers. C (timestamp) et D sont encore plus fins.
https://docs.databricks.com/aws/en/tables/partitions

### Q12 — D
En SCD2, la version courante est celle où `__END_AT IS NULL`. Les colonnes listées dans `track_history_except_column_list` sont mises à jour **sur place**, sans nouvelle version.
A est donc faux. B : l'ordre est donné par `sequence_by`, ce qui gère les événements arrivés dans le désordre. C : en SCD2, une suppression **ferme** la version courante (`__END_AT` renseigné), l'historique reste.
https://docs.databricks.com/aws/en/ldp/cdc

### Q13 — A
`variant_get` renvoie NULL si le chemin n'existe pas, mais lève `INVALID_VARIANT_CAST` si le cast échoue. `try_variant_get` renvoie NULL dans les deux cas.
B : `coalesce` n'empêche pas l'erreur, et 0 n'est pas NULL. C : le résultat reste un VARIANT, pas un DOUBLE. D est faux, puisque `try_variant_get` existe.
https://docs.databricks.com/aws/en/sql/language-manual/functions/variant_get

### Q14 — C
Pour un destinataire hors Databricks, on utilise le partage **Databricks-to-Open**. L'authentification se fait par bearer token ou par **fédération OIDC** : les JWT de l'IdP du partenaire sont échangés contre des tokens de courte durée.
A et B exigent un workspace Databricks UC chez le partenaire. D n'existe pas dans ce sens : Federation sert à lire des sources externes depuis Databricks.
https://docs.databricks.com/aws/en/opensharing/

### Q15 — A
Un privilège accordé sur un schéma est hérité par tous ses objets, présents **et futurs**. Il faut aussi `USE CATALOG` sur le catalogue parent et `USE SCHEMA` sur le schéma.
B est trop large (tout le catalogue) et ne donne pas les `USE`. C oublie `USE CATALOG`, donc aucun accès. D est fragile et inutile.
https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/

### Q16 — D
Dans une tâche If/else, `==` et `!=` comparent des **chaînes** : `12.0 == 12` donne false. Seuls `>`, `>=`, `<` et `<=` comparent des nombres. La branche `false` (`incremental_load`) s'exécute.
A est le piège. B : une seule branche s'exécute. C : une task value peut être numérique, chaîne ou booléenne.
https://docs.databricks.com/aws/en/jobs/if-else

### Q17 — B
CDF émet `insert`, `update_preimage`, `update_postimage` et `delete`. Pour un upsert, on ignore les pre-images. On garde aussi la dernière version par clé (`_commit_version` max), sinon le `MERGE` échoue (plusieurs lignes source pour une même cible) ou applique un état intermédiaire.
A : les pre-images créeraient des conflits. C : une update n'est pas stockée comme delete + insert. D : la valeur `update` n'existe pas.
https://docs.databricks.com/aws/en/delta/delta-change-data-feed

### Q18 — C
Les métriques d'expectations se trouvent dans les événements `flow_progress`, au chemin `details:flow_progress.data_quality.expectations` (un tableau JSON à éclater).
A : mauvais type d'événement et mauvais chemin. B : `pipeline_update_timeline` suit les mises à jour (états), pas les expectations. D : l'audit ne trace pas la qualité des données.
https://docs.databricks.com/aws/en/ldp/monitor-event-logs

### Q19 — A
`mode: development` préfixe les noms par `[dev <short_name>]`, met les schedules et triggers en pause, déploie les pipelines en `development: true`, autorise les runs concurrents et **désactive** le verrou de déploiement.
B décrit une recommandation du mode production. C décrit l'inverse du comportement réel. D est l'inverse aussi : runs concurrents autorisés et verrou désactivé.
https://docs.databricks.com/aws/en/dev-tools/bundles/deployment-modes

### Q20 — D
Le serverless ne supporte ni les init scripts au niveau compute, ni les librairies de cluster, ni les compute policies. Les dépendances se déclarent dans l'**environnement serverless** : PyPI, wheel dans un volume UC ou dans `/Workspace/`, ou `-r requirements.txt`. Fixer `environment_version` rend les runs reproductibles.
A et B sont non supportés. C : il ne faut **jamais** installer PySpark en serverless, cela arrête la session.
https://docs.databricks.com/aws/en/compute/serverless/dependencies

### Q21 — C
Avec `ORDER BY` et sans cadre explicite, le cadre par défaut est `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`. Il inclut les lignes **ex æquo** (même `txn_date`), d'où 130 pour les deux lignes du 02/01.
Pour obtenir 100 / 110 / 130 (A), il faut `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` et un critère de tri unique.
https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-window-functions

### Q22 — B
Avec les deletion vectors, `DELETE` ne fait qu'une suppression logique : les lignes restent dans les fichiers Parquet. `REORG TABLE … APPLY (PURGE)` réécrit ces fichiers, puis `VACUUM`, après la période de rétention, supprime les anciens fichiers (et donc le time travel vers ces versions).
A est faux à cause des DV. C : une rétention à 0 h est dangereuse pour les lecteurs concurrents et le time travel, exige de désactiver un contrôle de sécurité, et `VACUUM` ne supprime que les fichiers qui ne sont plus référencés : les fichiers actifs, qui contiennent encore les lignes marquées par les DV, restent. (La syntaxe actuelle de `VACUUM` n'a plus de clause `RETAIN` : la durée vient de `delta.deletedFileRetentionDuration`, 7 jours par défaut.) D n'est pas une procédure de purge.
https://docs.databricks.com/aws/en/delta/deletion-vectors

### Q23 — A
Lakeflow Connect fournit des connecteurs managés pour SQL Server, MySQL et PostgreSQL. Ils ingèrent le CDC, suppressions comprises. Côté SQL Server, il faut activer le change tracking ou le CDC sur la source. Selon le mode, une ingestion gateway alimente le pipeline d'ingestion.
B : Federation fait du requêtage fédéré en lecture, sans flux de changements. C : recharge complète, et les suppressions sont mal gérées. D : OpenSharing ne s'applique pas à une base opérationnelle.
https://docs.databricks.com/aws/en/ingestion/lakeflow-connect/sql-server-overview

### Q24 — D
`foreachBatch` ne garantit que l'**at-least-once** : un batch peut être rejoué. Le `MERGE` est naturellement idempotent, l'append ne l'est pas. `txnAppId` + `txnVersion = batch_id` permettent à Delta d'ignorer un batch déjà écrit. Il faut changer `txnAppId` si l'on repart d'un nouveau checkpoint.
A : le mode complete ne s'applique pas ici. B : supprimer le checkpoint retraite tout et crée encore plus de doublons. C : le trigger ne change pas la sémantique.
https://docs.databricks.com/aws/en/structured-streaming/foreach

### Q25 — B
Le cache disque est automatique sur les types d'instance avec SSD. Il couvre les fichiers Parquet, Delta inclus, et détecte seul les fichiers créés, modifiés ou supprimés. Aucun code n'est à changer.
A exige du code, consomme la mémoire et ne se met pas à jour quand les fichiers changent. C : `CACHE SELECT` est ignoré depuis DBR 14.2. D est sans rapport.
https://docs.databricks.com/aws/en/optimizations/disk-cache

### Q26 — C
Une règle de santé `RUN_DURATION_SECONDS` ne fait que **notifier** (`on_duration_warning_threshold_exceeded`). Le run continue. `timeout_seconds` (5400 s = 90 min), lui, annule le run.
A confond le seuil d'alerte et le timeout. B : les notifications de durée existent bien. D : aucun mécanisme de ce type.
https://docs.databricks.com/aws/en/jobs/notifications

### Q27 — A
Une fonction Python UC est gouvernée (`EXECUTE`) et réutilisable sur les SQL warehouses serverless/pro et sur les clusters UC de tous les workspaces du metastore. Ses dépendances PyPI se déclarent dans sa clause `ENVIRONMENT`.
B et C sont limités à la session ou au notebook, sans gouvernance centrale. D n'est pas une fonction réutilisable et ne normalise pas de vrais numéros.
https://docs.databricks.com/aws/en/udf/unity-catalog

### Q28 — D
Avec `failOnError => false`, `ai_query` renvoie un STRUCT `{response, errorMessage}`. Les lignes en erreur n'arrêtent plus la requête et peuvent partir en quarantaine. Seules les erreurs hors endpoint arrêtent encore la requête.
A : `try_cast` ne s'applique pas aux appels de modèle. B : limiter les tokens n'évite pas les erreurs. C : un format de réponse ne garantit pas l'absence d'erreur.
https://docs.databricks.com/aws/en/sql/language-manual/functions/ai_query

### Q29 — B
Le serverless n'a **pas de Spark UI** ni de logs Spark. On diagnostique avec le **query profile** (opérateurs, shuffles, jointures, pruning) et la query history.
A et C n'existent pas en serverless : il n'y a pas de page de cluster ni de livraison de logs de cluster. D : la plupart des confs Spark ne sont pas modifiables en serverless.
https://docs.databricks.com/aws/en/compute/serverless/limitations

### Q30 — A
Le Liquid Clustering automatique (`CLUSTER BY AUTO`) choisit et fait évoluer les clés à partir de la charge de requêtes observée. Il **exige Predictive Optimization**.
B : un partitionnement multi-colonnes crée des petits fichiers. C : les deletion vectors accélèrent les écritures, pas le data skipping. D : ZORDER sur toutes les colonnes est inefficace et coûteux.
https://docs.databricks.com/aws/en/delta/clustering

### Q31 — C
La tâche For each accepte en entrée un tableau JSON, ici une référence à une task value. On accède à l'élément courant avec `{{input}}` ou `{{input.<clé>}}`, et le paramètre **Concurrency** limite le parallélisme.
A : on ne peut pas imbriquer un For each dans un For each. B : `max_concurrent_runs` limite les runs du job, pas des tâches, et 60 tâches statiques ne suivent pas la liste dynamique. D : If/else ne fait pas de boucle.
https://docs.databricks.com/aws/en/jobs/for-each

### Q32 — D
La **connexion** stocke les identifiants, et le foreign catalog les réutilise : les analystes ne les voient jamais. Il faut `CREATE CONNECTION` pour la connexion, et `CREATE CATALOG` + `CREATE FOREIGN CATALOG` sur la connexion (ou en être propriétaire) pour le catalogue. On donne ensuite les droits UC classiques sur le foreign catalog. La fédération est en lecture seule.
A expose le mot de passe. B copie les données au lieu de les requêter en direct. C multiplie les identifiants et casse la gouvernance.
https://docs.databricks.com/aws/en/query-federation/database-federation

### Q33 — B
CAN MANAGE RUN couvre CAN VIEW, plus Run now (y compris avec d'autres paramètres), l'annulation des runs et l'accès à la Spark UI et aux logs, **sans modifier** le job.
A ne permet pas de lancer de runs. C et D permettent de modifier le job, de le supprimer et de gérer ses permissions, ce qui est trop large. CAN EDIT, en bêta, permettrait aussi de modifier le job.
https://docs.databricks.com/aws/en/security/auth/access-control/

### Q34 — A
C'est le patron de quarantaine : `expect_all_or_drop` sur la table propre, et une table de quarantaine qui lit la même source avec la **négation** des règles. Les règles ne renvoient jamais NULL (grâce aux `IS NOT NULL`), donc aucune ligne ne se perd entre les deux tables.
B fait échouer l'update. C laisse passer les lignes invalides dans la table propre (`expect` ne fait qu'avertir), sans quarantaine automatique. D vide la table de quarantaine.
https://docs.databricks.com/aws/en/ldp/expectation-patterns

### Q35 — C
`assertDataFrameEqual` compare les schémas et les valeurs. Par défaut, `checkRowOrder=False` : l'ordre des lignes est ignoré. Tester avec `DataFrame.transform` est une bonne pratique, car la fonction de transformation devient testable.
A et D inversent le comportement par défaut. B est faux.
https://docs.databricks.com/aws/en/notebooks/testing

### Q36 — D
AQE ne gère le skew que dans les jointures avec shuffle (sort-merge, shuffle hash). Le côté optimisable dépend du type de jointure : les deux côtés pour INNER, gauche seulement pour LEFT, **aucun pour FULL OUTER**. Il faut traiter la clé chaude explicitement.
A : les jointures broadcast ne sont jamais optimisées pour le skew, et diffuser 2 To est impossible. B : AQE fonctionne avec Photon. C : une même clé tombe toujours dans une seule partition.
https://docs.databricks.com/aws/en/optimizations/aqe

### Q37 — B
Dans une metric view, toute mesure s'évalue avec `MEASURE()`, et on groupe par les champs (dimensions).
A et D lisent la mesure sans `MEASURE()`, ce qui provoque une erreur. C : `SELECT *` est refusé (`SELECT_STAR_NOT_SUPPORTED`). Note : `fields` est le mot-clé préféré, `dimensions` est accepté comme synonyme ; `version: 1.1` est la version de la spec YAML (metric views dès DBR 16.4, exemples YAML 1.1 et `materialization` en DBR 17.3+).
https://docs.databricks.com/aws/en/uc-semantics/metric-views/query

### Q38 — A
Une alerte Databricks SQL évalue une requête selon un planning, la compare à un seuil et notifie une destination (Slack, e-mail, webhook). `system.billing.usage` contient `custom_tags` et `usage_quantity`.
B surveille la durée d'un job, pas un coût. C est un contrôle de qualité de données. D est une limite préventive (et sans effet sur le serverless), pas une alerte.
https://docs.databricks.com/aws/en/sql/user/alerts/

### Q39 — C
Le mode **standard** consomme moins de DBU, avec un démarrage typique de 4 à 6 min, acceptable vu la marge avant le SLA. L'auto-optimisation serverless peut ajouter des **retries**. Pour une tâche non idempotente, on la décoche dans la Retry Policy de la tâche.
A va contre l'objectif de coût et ajoute des retries. B : on peut désactiver les retries en serverless. D est hors sujet et coûte plus cher.
https://docs.databricks.com/aws/en/jobs/run-serverless-jobs

### Q40 — D
Ordre de précédence d'une variable de bundle : `--var` > variable d'environnement `BUNDLE_VAR_<nom>` > `variable-overrides.json` > valeur de la cible > `default`.
A, B et C inversent cet ordre.
https://docs.databricks.com/aws/en/dev-tools/bundles/variables

### Q41 — A
Clean Rooms : aucun collaborateur ne voit les lignes de l'autre, seulement les noms et types de colonnes. Un notebook doit être **approuvé** avant d'être exécuté. Les résultats sortent dans des tables de sortie en lecture seule. Il faut UC, serverless et OpenSharing activés, et jusqu'à 10 collaborateurs sont possibles.
B expose les données brutes. C n'existe pas entre deux workspaces dans ce but. D ne contrôle ni le code exécuté ni les sorties.
https://docs.databricks.com/aws/en/clean-rooms/

### Q42 — B
`ALTER TABLE … CLUSTER BY` **ne réécrit pas** l'existant : les prochaines écritures et les prochains `OPTIMIZE` utilisent les nouvelles clés. `OPTIMIZE … FULL` (DBR 16.0+) reclustère toutes les données, ce qui peut prendre des heures sur une grosse table.
A et C sont faux. D : ZORDER est incompatible avec le Liquid Clustering.
https://docs.databricks.com/aws/en/delta/clustering

### Q43 — C
`left_anti` renvoie les lignes de gauche **sans** correspondance à droite, avec uniquement les colonnes de gauche.
A (`left_semi`) fait l'inverse. B : après une jointure interne, la clé de droite n'est jamais NULL, donc le résultat est vide. D : un produit cartésien est catastrophique et logiquement faux.
https://docs.databricks.com/aws/en/transform/join

### Q44 — D
La tokenisation est une pseudonymisation **réversible** pour les seules personnes qui ont accès à la table de correspondance. Les tokens étant stables, les jointures et les `COUNT DISTINCT` fonctionnent.
A et B cassent les jointures et ne permettent pas de ré-identifier. C est irréversible, même pour l'équipe fraude, et un hachage non salé d'identifiants à faible entropie s'attaque par dictionnaire.
https://docs.databricks.com/aws/en/security/privacy/gdpr-delta

### Q45 — B
`jobs/run-now` déclenche un job existant, avec des `job_parameters` qui surchargent les valeurs par défaut. Le run apparaît dans l'historique du job.
A crée un nouveau job à chaque fois. C : `reset` remplace la définition du job et ne lance pas de run. D : `runs/submit` crée un run ponctuel, sans job associé (il ne prend pas de `job_id`).
https://docs.databricks.com/aws/en/jobs/run-now

### Q46 — A
Les **commentaires** décrivent l'objet et sont indexés par la recherche. Les **tags** classifient les objets. Avec un governed tag, les valeurs autorisées et le droit d'assigner le tag sont contrôlés au niveau du compte, et le tag peut ensuite alimenter l'ABAC.
B, C et D ne sont ni des métadonnées UC ni exploitables par la recherche et la gouvernance.
https://docs.databricks.com/aws/en/database-objects/tags

### Q47 — C
`runs/list` (SDK : `jobs.list_runs`) filtre par `job_id` et par fenêtre de temps (`start_time_from`, `start_time_to`). Il renvoie pour chaque run l'état, le résultat, les horodatages et les durées.
A ne renvoie que la définition du job. B renvoie des événements de cluster. D trace des actions d'audit, pas des durées de run.
https://docs.databricks.com/api/workspace/jobs/listruns

### Q48 — D
Avec `rescue`, le schéma n'évolue jamais et le flux n'échoue pas. Les nouvelles colonnes partent dans `_rescued_data` (un JSON qui contient aussi le chemin du fichier source).
A : `addNewColumns` fait échouer puis redémarrer le flux et change le schéma. B : `failOnNewColumns` arrête le flux. C : avec `none`, les nouvelles colonnes sont ignorées et donc perdues, sauf si `rescuedDataColumn` est défini.
https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader/schema

### Q49 — A
AQE ne convertit en broadcast que sous son seuil (30 Mo par défaut). Une dimension de 400 Mo tient largement en mémoire, et un hint `BROADCAST` au moment de la compilation évite tout le shuffle de la table de faits. La doc précise qu'un hint à la compilation fait souvent mieux que la bascule d'AQE à l'exécution.
B force justement le sort-merge. C supprime d'autres optimisations utiles. D ne règle pas la jointure et crée des petits fichiers.
https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-qry-select-hints

### Q50 — B
Le format `binaryFile`, utilisable avec Auto Loader pour un traitement incrémental, lit chaque fichier entier en une ligne avec `path`, `modificationTime`, `length` et `content` (binaire). `pathGlobFilter` filtre par extension.
A coupe des fichiers binaires en lignes de texte. C et D supposent un format structuré.
https://docs.databricks.com/aws/en/query/formats/binary

### Q51 — D
Pratique recommandée sans bundles : un **Git folder de production** en run-only pour la plupart des utilisateurs, mis à jour **uniquement par l'automatisation** (CI, Repos API ou SDK, ou à défaut un job planifié) au merge dans la branche de déploiement. Databricks recommande par ailleurs les bundles pour le CI/CD complet.
A, B et C reposent sur des actions manuelles ou des droits trop larges.
https://docs.databricks.com/aws/en/repos/ci-cd

### Q52 — C
Avec `expect_or_fail`, un enregistrement invalide arrête l'update du flux et la transaction est annulée atomiquement. Aucune métrique n'est enregistrée pour cette action. En pipeline **triggered**, les flux parallèles indépendants ne sont pas arrêtés. En **continu**, le flux en échec et ses dépendants s'arrêtent.
A décrit `expect` (warn). B décrit `expect_or_drop`. D est exagéré : l'annulation ne concerne que le flux en échec.
https://docs.databricks.com/aws/en/ldp/expectations

### Q53 — A
La data classification d'UC détecte les colonnes sensibles par IA. Avec le tagging automatique, elle applique des tags de classification aux détections existantes et futures, en scan incrémental (nouvelles tables en général sous 24 h, sans rétroactivité immédiate). Des politiques ABAC sur ces tags masquent ensuite les colonnes à l'échelle, en batch comme en streaming, puisque le contrôle se fait à la lecture.
B, C et D sont manuels, sujets aux oublis et ne couvrent pas les futures tables.
https://docs.databricks.com/aws/en/data-governance/unity-catalog/data-classification

### Q54 — B
Les Spark Declarative Pipelines apportent la résolution automatique des dépendances, la gestion des checkpoints, les retries, les expectations et leurs métriques, et le choix ST ou MV par dataset. On réserve Structured Streaming « brut » aux besoins de contrôle fin (état personnalisé, sinks spécifiques…).
A et C demandent beaucoup de code d'orchestration. D n'offre pas de streaming.
https://docs.databricks.com/aws/en/ldp/

### Q55 — D
Le Liquid Clustering est incrémental. Ses clés se changent sans réécriture. Il remplace partitionnement et ZORDER, avec lesquels il est incompatible. Predictive Optimization peut lancer `OPTIMIZE` automatiquement, mais **jamais** `ZORDER` (A est faux). La doc recommande le Liquid Clustering entre 1 et 100 To.
B multiplie les petits fichiers. C alourdit encore la réécriture.
https://docs.databricks.com/aws/en/delta/clustering

### Q56 — C
`system.access.audit` trace les actions Unity Catalog (`deleteTable`…) avec `user_identity`, `source_ip_address`, `request_params` et `event_time`.
A : facturation. B : l'historique Delta ne donne pas l'IP de l'appelant, et une table supprimée n'est plus interrogeable. D : définitions de jobs.
https://docs.databricks.com/aws/en/admin/system-tables/audit-logs

### Q57 — A
Dans un modèle en étoile, on clustere la table de faits sur les clés les plus filtrées ou jointes (date, magasin). On garde des dimensions petites, diffusables en broadcast. On précalcule les agrégats lus par les dashboards dans une **materialized view**.
B : un partitionnement à forte cardinalité produit des petits fichiers. C n'apporte rien sur des tables de moins de 1 Go. D : une streaming table ne recalcule pas un agrégat complet, c'est le rôle d'une MV.
https://docs.databricks.com/aws/en/ldp/materialized-views

### Q58 — B
Sur un compute classique, la Spark UI est l'outil de référence. Les métriques de tâches (max vs médiane de la durée et du shuffle read) révèlent le skew. Les colonnes Spill révèlent la pression mémoire. Les logs des exécuteurs (cluster logs) confirment les OOM et la pression GC.
A, C et D ne donnent pas ces informations au niveau de l'étape.
https://docs.databricks.com/aws/en/optimizations/spark-ui-guide/

### Q59 — C
Une table Iceberg **managée** UC est accessible en lecture **et en écriture** par des moteurs externes via l'API Iceberg REST Catalog d'Unity Catalog, tout en restant gouvernée par UC.
A : une table Iceberg étrangère est en lecture seule dans Databricks. B : UniForm expose une vue Iceberg en lecture d'une table Delta, les clients Iceberg ne peuvent pas y écrire. D crée une copie non gouvernée.
https://docs.databricks.com/aws/en/iceberg/

### Q60 — D
Les privilèges UC sont additifs et hérités : le `SELECT` sur le schéma, accordé au groupe, couvre `salaries`. Le `REVOKE` au niveau de la table ne retire qu'un grant direct, ici inexistant. `DENY` n'est pas une commande de privilèges UC (B). Il faut restructurer les grants ou l'appartenance aux groupes.
A et C sont faux : un REVOKE est immédiat. (Hors programme : des politiques ABAC de type DENY existent en bêta.)
https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/

---

## Barème par section

| Section | Questions | Nb | Mon score |
|---|---|---|---|
| S1 — Developing Code (Python & SQL) — 23 % | 2, 6, 9, 12, 16, 20, 24, 27, 31, 35, 39, 45, 48, 54 | 14 | __ / 14 |
| S2 — Data Ingestion & Acquisition — 12 % | 3, 14, 23, 32, 41, 50, 59 | 7 | __ / 7 |
| S3 — Data Manipulation — 12 % | 4, 13, 21, 28, 34, 43, 52 | 7 | __ / 7 |
| S4 — Monitoring & Alerting — 10 % | 8, 18, 26, 38, 47, 56 | 6 | __ / 6 |
| S5 — Cost & Performance Optimization — 15 % | 1, 10, 17, 25, 30, 36, 42, 49, 55 | 9 | __ / 9 |
| S6 — Security & Compliance — 8 % | 7, 22, 33, 44, 53 | 5 | __ / 5 |
| S7 — Data Governance — 5 % | 15, 46, 60 | 3 | __ / 3 |
| S8 — Debugging & Deploying — 10 % | 5, 19, 29, 40, 51, 58 | 6 | __ / 6 |
| S9 — Data Modeling — 5 % | 11, 37, 57 | 3 | __ / 3 |
| **Total** | | **60** | **__ / 60** (objectif ≥ 48) |

**Lecture du résultat** : toute section sous 70 % devient une priorité dans les 70 / 30 des semaines suivantes. Recopie chaque erreur dans ta fiche « pièges » avec la règle en une ligne, par exemple : « `==` dans If/else = comparaison de chaînes ».
