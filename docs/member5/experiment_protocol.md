# PostgreSQL index evaluation protocol

**RQ1.** How do secondary indexes change the execution time, planning time and buffer accesses of operational and analytical queries?

**RQ2.** When do point predicates or time ranges justify an index, and when does a scan remain appropriate?

## Data and isolation

Use the pristine full Olist v2 import in the local database named `olist_m5_bench`. Its nine CSVs have 1,550,922 records. M1 also seeds eight order statuses and M2 adds two untranslated Portuguese keys. The data and M5 views should pass `tests/test_analytics.py` before the experiment. Run from the repository root with the project virtual environment. A local connection to the Postgres.app Unix socket at `/tmp`, port 5432, is required for measurement.

| Group | Index configuration |
|---|---|
| E0 | Ten primary-key indexes plus the unique constraint index on the review/order pair |
| E1 | E0 plus all seven explicit secondary indexes defined in M1's schema |
| E2 | E1 plus one single-column B-tree, `idx_orders_purchase_timestamp` on `orders(order_purchase_timestamp)` |

The script validates definitions and index validity in the PostgreSQL catalog before changing any object. An advisory lock serializes M5 runs; share locks on all ten tables prevent concurrent data writes during measurement. Index DDL is confined to a transaction. E0 drops the seven named indexes after a savepoint. Rolling back to the savepoint reinstates the original E1 indexes. E2 creates the approved index after E1 plans have been captured. Rolling back the transaction also restores E1 on client disconnection. On normal completion or a handled measurement failure, a separate catalog check confirms the original OIDs and definitions and refreshes statistics. On success the script runs the full analytics pytest suite against the restored database.

## Measurements and comparisons

1. Resolve one stable repeat-buyer ID (first in C collation with exactly two orders), the Portuguese category `instrumentos_musicais`, and one stable seller ID (first in C collation with exactly twelve item lines). Resolve the parameters once before switching configurations. B4 uses the unfiltered Q1 view. B5a and B5b use the same monthly aggregation, with half-open intervals in source-local time. All orders contribute to their volume; the fulfilment mean includes only delivered orders with a valid purchase-to-delivery interval.
2. Run E0, E1 and E2 in that order. Execute `ANALYZE` after establishing each configuration. Verify the index catalog and record the sum of `pg_indexes_size` across the ten public tables. Each configuration uses the planner's normal settings with sequential scans enabled.
3. Within each configuration run B1, B2, B3, B4, B5a and B5b in order. For each query, retain three warmups and twenty consecutive measured executions of `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`. Immediately afterward run the query once outside the timed sample and compare its ordered result hash and row count with E0. The full design yields 414 plans, including 54 warmups and 360 measured plans.
4. Summarize planning and execution independently in milliseconds. Q1 and Q3 quartiles use linear interpolation at positions \((n-1)p\) for \(p=0.25,0.75\). IQR is Q3 minus Q1. Speedup equals median E0 execution time divided by the configuration's median execution time for the same SQL. Figure 4 shows the Q1–Q3 interval. The reported mean is the arithmetic mean.
5. Take shared hit and read blocks from the root plan node, which includes its descendants. Summing all nodes would count accesses repeatedly. Compute touched blocks per execution as hit plus read, then take the median. A shared read is a buffer miss that PostgreSQL services through the operating system; it can be served from the OS cache. A hit or repeated access to a page still counts. Track temporary reads and writes separately. Report the most frequent scan/join path and the number of runs following it.

These are warm, single-client, instrumented measurements on one snapshot. An `ANALYZE` sample, cache state, background activity and fixed group order can affect small timing differences. No cache flush, write-throughput test, optimizer hint or forced scan is part of this experiment. Use the E1/E2 plans and their buffer counts alongside timings when interpreting differences.

## Plan retention

The repository includes the [18-group summary](results/benchmark_summary.csv) and [one observed plan per group and workload](results/plans/). For each group/workload pair, take the median of the twenty measured PostgreSQL execution times, select the measured run with the smallest absolute distance to that median, and break ties by the earliest measured iteration. Each example records the group median, selected iteration, SQL and the original PostgreSQL JSON array. For an even sample, the median can fall between two observations.

The complete 414 plans (18 bundles of 23 executions) and the per-execution `runs.csv` remain in the local archive `local-results/m5_raw_plans/<run_id>/`. Use the run ID in [environment.json](results/environment.json) to find the matching archive. Rerunning the benchmark creates a new archive.

## Reproduction

```sh
export PGHOST=/tmp PGPORT=5432 PGDATABASE=olist_m5_bench
.venv/bin/python scripts/evaluation.py
# Regenerate only the six figures from the recorded run.
.venv/bin/python scripts/evaluation.py --plot-only
```

The default command measures, restores E1, verifies correctness and renders the figures. `--measure-only` performs the database portion and saves completed evidence before returning. On a successful rerun the previous results are retained under the ignored `local-results/` directory. The narrative reports describe the dated run identified below.

## Recorded environment

| Setting | Recorded value |
| --- | --- |
| Run start | 01 December 2026, 19:03 HKT |
| Run ID | 1a18efb1-22b1-486c-9078-6db565b3fb8f |
| Repository base (M5 files uncommitted) | 1b81973645f3e2dfd31df428585fd48ec783bcfa |
| PostgreSQL | 19.0 (Postgres.app) |
| Host | macOS 26.6 · Apple M5 · arm64 |
| CPU and memory | 10 CPU cores (4 performance, 6 efficiency) · 16 GB |
| Python / psycopg2 | 3.12.14 / 2.9.10 (dt dec pq3 ext lo64) |
| `shared_buffers` | 128MB |
| `work_mem` | 4MB |
| `effective_cache_size` | 4GB |
| `random_page_cost` | 4 |
| `seq_page_cost` | 1 |
| `enable_seqscan` | on |
| `block_size` | 8192 |
| `jit` | off |
| `track_io_timing` | off |
| `max_parallel_workers_per_gather` | 2 |
| `effective_io_concurrency` | 16 |
| `default_statistics_target` | 100 |

## SQL as executed

Parameters below are the resolved, anonymized Olist identifiers and the original Portuguese category key. B4 uses the full category view definition in [analytics_views.sql](../../db/analytics_views.sql).

### B1

~~~sql
SELECT o.order_id, o.order_purchase_timestamp, p.order_payment_value,
       sum(p.order_payment_value) OVER () AS buyer_payment_value
FROM public.customers c JOIN public.orders o USING (customer_id)
CROSS JOIN LATERAL (
    SELECT coalesce(sum(op.payment_value), 0) AS order_payment_value
    FROM public.order_payments op WHERE op.order_id = o.order_id
) p
WHERE c.customer_unique_id = '00172711b30d52eea8b313a7f2cced02'
ORDER BY o.order_purchase_timestamp, o.order_id;
~~~

### B2

~~~sql
SELECT p.product_category_name, coalesce(t.product_category_name_english, p.product_category_name) AS label,
       count(DISTINCT i.order_id) AS order_count, count(*) AS item_count,
       sum(i.price) AS merchandise_value, sum(i.freight_value) AS freight_value,
       sum(i.price + i.freight_value) AS order_item_total
FROM public.products p JOIN public.order_items i USING (product_id)
LEFT JOIN public.category_translation t USING (product_category_name)
WHERE p.product_category_name = 'instrumentos_musicais'
GROUP BY p.product_category_name, t.product_category_name_english;
~~~

### B3

~~~sql
SELECT s.seller_id, s.seller_state, s.seller_city,
       count(DISTINCT i.order_id) AS order_count, count(*) AS item_count,
       count(DISTINCT i.product_id) AS distinct_products, sum(i.price) AS merchandise_value,
       sum(i.freight_value) AS freight_value, sum(i.price + i.freight_value) AS order_item_total
FROM public.sellers s JOIN public.order_items i USING (seller_id)
WHERE s.seller_id = '014d9a685fd57276679edd00e07089e5'
GROUP BY s.seller_id;
~~~

### B4

~~~sql
SELECT category_key, category_label, order_count, item_count, merchandise_value,
       freight_value, order_item_total, sales_rank
FROM public.v_m5_category_sales
ORDER BY sales_rank, category_key NULLS LAST;
~~~

### B5a

~~~sql
SELECT date_trunc('month', order_purchase_timestamp) AS month_start, count(*) AS order_count,
       avg(extract(epoch FROM order_delivered_customer_date - order_purchase_timestamp) / 86400)
           FILTER (WHERE order_status = 'delivered' AND order_delivered_customer_date >= order_purchase_timestamp)
           AS mean_fulfilment_days
FROM public.orders
WHERE order_purchase_timestamp >= '2017-10-01'::timestamp AND order_purchase_timestamp < '2018-01-01'::timestamp
GROUP BY 1 ORDER BY 1;
~~~

### B5b

~~~sql
SELECT date_trunc('month', order_purchase_timestamp) AS month_start, count(*) AS order_count,
       avg(extract(epoch FROM order_delivered_customer_date - order_purchase_timestamp) / 86400)
           FILTER (WHERE order_status = 'delivered' AND order_delivered_customer_date >= order_purchase_timestamp)
           AS mean_fulfilment_days
FROM public.orders
WHERE order_purchase_timestamp >= '2017-11-24'::timestamp AND order_purchase_timestamp < '2017-12-01'::timestamp
GROUP BY 1 ORDER BY 1;
~~~
