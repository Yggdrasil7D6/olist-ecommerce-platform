# Evaluation results

Run beginning 01 December 2026, 19:03 HKT; PostgreSQL 19.0 (Postgres.app). Each row below summarizes twenty measured plans after three warmups. All six query outputs matched E0 by ordered result hash and row count. The final E1 catalog matched its original OIDs and definitions. The verification suite reported **14 passed in 4.18s**.

## Timing distributions

All durations are in milliseconds. Medians retain four decimal places for short point lookups. The replication counts and full-precision statistics are in [benchmark_summary.csv](results/benchmark_summary.csv).

| Query | Group | Plan median | Plan IQR | Plan mean | Exec median | Exec IQR | Exec mean | Speedup |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | E0 | 0.0465 | 0.0123 | 0.0505 | 4.6605 | 0.0995 | 4.6876 | 1.00× |
| B1 | E1 | 0.0420 | 0.0000 | 0.0421 | 0.0110 | 0.0000 | 0.0110 | 423.68× |
| B1 | E2 | 0.0440 | 0.0000 | 0.0440 | 0.0110 | 0.0000 | 0.0110 | 423.68× |
| B2 | E0 | 0.0435 | 0.0052 | 0.0446 | 6.1040 | 0.0775 | 6.1107 | 1.00× |
| B2 | E1 | 0.0565 | 0.0165 | 0.0761 | 5.5155 | 0.1150 | 5.9115 | 1.11× |
| B2 | E2 | 0.0520 | 0.0102 | 0.0565 | 5.5275 | 0.0682 | 5.5331 | 1.10× |
| B3 | E0 | 0.0150 | 0.0013 | 0.0156 | 2.2995 | 0.0435 | 2.3083 | 1.00× |
| B3 | E1 | 0.0160 | 0.0010 | 0.0163 | 0.0160 | 0.0010 | 0.0166 | 143.72× |
| B3 | E2 | 0.0170 | 0.0000 | 0.0171 | 0.0170 | 0.0000 | 0.0171 | 135.26× |
| B4 | E0 | 0.1340 | 0.0328 | 0.1368 | 144.2135 | 1.5165 | 146.2773 | 1.00× |
| B4 | E1 | 0.1910 | 0.0127 | 0.1861 | 140.8780 | 1.4695 | 141.6770 | 1.02× |
| B4 | E2 | 0.1830 | 0.0368 | 0.3848 | 148.3165 | 1.7775 | 152.2577 | 0.97× |
| B5a | E0 | 0.0110 | 0.0043 | 0.0132 | 6.2175 | 0.1110 | 6.2162 | 1.00× |
| B5a | E1 | 0.0200 | 0.0085 | 0.0222 | 6.3380 | 0.1107 | 6.3830 | 0.98× |
| B5a | E2 | 0.0225 | 0.0128 | 0.0315 | 5.1155 | 0.2280 | 5.2402 | 1.22× |
| B5b | E0 | 0.0090 | 0.0000 | 0.0092 | 2.9370 | 0.0478 | 2.9379 | 1.00× |
| B5b | E1 | 0.0120 | 0.0023 | 0.0124 | 2.9690 | 0.0700 | 2.9682 | 0.99× |
| B5b | E2 | 0.0130 | 0.0035 | 0.0149 | 1.0815 | 0.0478 | 1.1027 | 2.72× |

## Buffer accesses

Each number is a median across runs. The last column is the percentage change in shared accesses relative to E0; a negative value denotes fewer accesses. Hits include repeated visits. Temporary reads/writes are reported separately from shared reads.

| Query | Group | Shared hit | Shared read | Hit + read | Temp read | Temp written | Shared change |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | E0 | 3,283 | 0 | 3,283 | 0 | 0 | +0.00% |
| B1 | E1 | 21 | 0 | 21 | 0 | 0 | -99.36% |
| B1 | E2 | 21 | 0 | 21 | 0 | 0 | -99.36% |
| B2 | E0 | 2,738 | 0 | 2,738 | 0 | 0 | +0.00% |
| B2 | E1 | 2,518 | 0 | 2,518 | 0 | 0 | -8.04% |
| B2 | E2 | 2,518 | 0 | 2,518 | 0 | 0 | -8.04% |
| B3 | E0 | 2,303 | 0 | 2,303 | 0 | 0 | +0.00% |
| B3 | E1 | 16 | 0 | 16 | 0 | 0 | -99.31% |
| B3 | E2 | 16 | 0 | 16 | 0 | 0 | -99.31% |
| B4 | E0 | 2,738 | 0 | 2,738 | 1,184 | 1,187 | +0.00% |
| B4 | E1 | 2,738 | 0 | 2,738 | 1,184 | 1,187 | +0.00% |
| B4 | E2 | 2,738 | 0 | 2,738 | 1,184 | 1,187 | +0.00% |
| B5a | E0 | 1,809 | 0 | 1,809 | 0 | 0 | +0.00% |
| B5a | E1 | 1,809 | 0 | 1,809 | 0 | 0 | +0.00% |
| B5a | E2 | 1,859 | 0 | 1,859 | 0 | 0 | +2.76% |
| B5b | E0 | 1,809 | 0 | 1,809 | 0 | 0 | +0.00% |
| B5b | E1 | 1,809 | 0 | 1,809 | 0 | 0 | +0.00% |
| B5b | E2 | 1,566 | 0 | 1,566 | 0 | 0 | -13.43% |

## Index storage

The measurements include all table indexes on the ten public tables. Values in MiB use 1,048,576 bytes per MiB.

| Group | Constraint indexes | Secondary indexes | Total bytes | Total MiB | Increment over E0 (MiB) |
| --- | --- | --- | --- | --- | --- |
| E0 | 11 | 0 | 70,311,936 | 67.05 | 0.00 |
| E1 | 11 | 7 | 109,608,960 | 104.53 | 37.48 |
| E2 | 11 | 8 | 111,853,568 | 106.67 | 39.62 |

## Plans by configuration

Access paths below follow a pre-order traversal of the most common scan/join path, with the number of matching measured runs. Join types, actual rows, index conditions, sort methods, temporary blocks and full node trees can be inspected for an observed run in each of the [18 representative plans](results/plans/).

| Query | Group | Root | Scan and join path | Runs |
| --- | --- | --- | --- | --- |
| B1 | E0 | WindowAgg | Nested Loop → Hash Join → Seq Scan orders → Seq Scan customers → Index Scan order_payments order_payments_pkey | 20/20 |
| B1 | E1 | Sort | Nested Loop → Nested Loop → Index Scan customers idx_customers_unique_id → Index Scan orders idx_orders_customer_purchase → Index Scan order_payments order_payments_pkey | 20/20 |
| B1 | E2 | Sort | Nested Loop → Nested Loop → Index Scan customers idx_customers_unique_id → Index Scan orders idx_orders_customer_purchase → Index Scan order_payments order_payments_pkey | 20/20 |
| B2 | E0 | Aggregate | Nested Loop → Hash Join → Seq Scan order_items → Seq Scan products → Seq Scan category_translation | 20/20 |
| B2 | E1 | Aggregate | Nested Loop → Hash Join → Seq Scan order_items → Bitmap Heap Scan products → Bitmap Index Scan idx_products_category → Seq Scan category_translation | 20/20 |
| B2 | E2 | Aggregate | Nested Loop → Hash Join → Seq Scan order_items → Bitmap Heap Scan products → Bitmap Index Scan idx_products_category → Seq Scan category_translation | 20/20 |
| B3 | E0 | Aggregate | Nested Loop → Index Scan sellers sellers_pkey → Seq Scan order_items | 20/20 |
| B3 | E1 | Aggregate | Nested Loop → Index Scan sellers sellers_pkey → Bitmap Heap Scan order_items → Bitmap Index Scan idx_items_seller | 20/20 |
| B3 | E2 | Aggregate | Nested Loop → Index Scan sellers sellers_pkey → Bitmap Heap Scan order_items → Bitmap Index Scan idx_items_seller | 20/20 |
| B4 | E0 | Sort | Subquery Scan → Hash Join → Hash Join → Seq Scan order_items → Seq Scan products → Seq Scan category_translation | 20/20 |
| B4 | E1 | Sort | Subquery Scan → Hash Join → Hash Join → Seq Scan order_items → Seq Scan products → Seq Scan category_translation | 20/20 |
| B4 | E2 | Sort | Subquery Scan → Hash Join → Hash Join → Seq Scan order_items → Seq Scan products → Seq Scan category_translation | 20/20 |
| B5a | E0 | Aggregate | Seq Scan orders | 20/20 |
| B5a | E1 | Aggregate | Seq Scan orders | 20/20 |
| B5a | E2 | Aggregate | Bitmap Heap Scan orders → Bitmap Index Scan idx_orders_purchase_timestamp | 20/20 |
| B5b | E0 | Aggregate | Seq Scan orders | 20/20 |
| B5b | E1 | Aggregate | Seq Scan orders | 20/20 |
| B5b | E2 | Aggregate | Bitmap Heap Scan orders → Bitmap Index Scan idx_orders_purchase_timestamp | 20/20 |

## Evidence files

- [benchmark_summary.csv](results/benchmark_summary.csv) holds the 18 measured summaries. The local archive `local-results/m5_raw_plans/1a18efb1-22b1-486c-9078-6db565b3fb8f/` retains all 414 plans and the per-execution `runs.csv`.
- [environment.json](results/environment.json) contains hardware, planner settings, resolved SQL, catalog snapshots, per-table index size, result hashes and post-restore pytest output.
- [business_metrics.json](results/business_metrics.json) contains the business aggregates, delivery medians, range counts and fan-out comparison used in the figures and report.
- Each published JSON contains the observed measured plan nearest its group’s median execution time. Ties use the earliest measured iteration. [E1 B5a](results/plans/E1_B5a.json) · [E2 B5a](results/plans/E2_B5a.json) · [E2 B5b](results/plans/E2_B5b.json)

## Interpretation of the observed plans

| Workload | Evidence from the measured plans | Interpretation |
|---|---|---|
| B1 | Two customer records; E1 follows `idx_customers_unique_id` → `idx_orders_customer_purchase` → `order_payments_pkey`. Shared accesses fall from 3,283 to 21. | Both the buyer predicate and the leading customer key limit work. The order-first payment primary key is already available in E0. E1 planning takes 0.0420 ms, exceeding the 0.0110 ms execution median. |
| B2 | The category bitmap identifies 289 of 32,951 products. The hash join produces 680 lines but scans all 112,650 item lines. | Filtering products saves 8.04% of shared accesses. Much of the remaining cost is on the item side. The optimizer leaves the item-product index unused for this join. |
| B3 | The seller has 12 of 112,650 item lines. E1's bitmap index scan on `idx_items_seller` feeds a bitmap heap scan covering ten exact heap pages. | E1 reduces logical accesses by 99.31%. The E2 timestamp index is absent from this plan. The 0.001 ms E1/E2 median difference is one unit of the printed timing precision. |
| B4 | The plan scans 112,650 lines, 32,951 products and 73 translation rows. Two hash joins feed a sort and grouped aggregate; 74 category groups reach the ranking stage. | The unfiltered aggregation needs every item line. All three configurations use the same scan/join path and report the same median shared and temporary blocks. At 4 MB `work_mem` the large sort uses external merge. E2 provides no access path for this workload. |

### Quarter and Black Friday week

Both intervals use the same monthly order count and mean valid fulfilment time defined by the B5 SQL in the protocol. The windows are compared on the same 99,441 orders; the fraction qualifying is a row fraction, not a fraction of heap pages.

| Window | Matching orders | E1 scan / shared accesses | E2 exact heap pages + index-block accesses | E2 total shared accesses | E1/E2 median time |
|---|---:|---|---:|---:|---:|
| 2017 Q4 | 17,848 (17.95%) | Sequential / 1,809 | 1,808 + 51 | 1,859 | 1.24× |
| 24–30 Nov 2017 | 3,439 (3.46%) | Sequential / 1,809 | 1,555 + 11 | 1,566 | 2.75× |

E1's quarter scan rejected 81,593 rows; its week scan rejected 96,002. E2 performed exact, lossless bitmap heap scans in both cases. In the representative E2 plans the corresponding estimates were 17,672 and 3,139 rows. PostgreSQL could locate the qualifying rows in the timestamp B-tree without evaluating the range predicate on the full heap. For Q4 those rows were dispersed over nearly every heap page. E2 touched 2.76% more shared blocks but processed fewer candidate tuples and finished sooner. The week also saved 13.43% of shared accesses. The collection does not isolate CPU time, and its zero measured shared reads cannot quantify physical disk savings. Measured medians, IQRs and means exclude warmups; full plans retain planning buffers as well as execution buffers.
