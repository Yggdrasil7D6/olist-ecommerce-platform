# Olist analytics for the M4 dashboard

## Questions and scope

| Query | Business question | Population and grain |
|---|---|---|
| Q1 | Which categories account for the most merchandise value? | One row per source category with sales, including a bucket for missing categories |
| Q2 | Which sellers recorded the largest merchandise totals? | One row per seller with at least one order line |
| Q3 | How many orders did each buyer place, and how much payment was recorded? | All orders, one row per persistent buyer |
| Q4 | How do order volume and item totals change by month? | All orders, one row per calendar month in the purchase window |
| Q5 | How long did each delivery stage take, and how often was the promised day met? | Delivered orders, one row per metric with its own eligible denominator |
| Q6 | What scores did customers give, and how do ratings vary with delivery punctuality? | All order–review associations for the distribution; reviewed, classifiable deliveries for the comparison |

Install `db/analytics_views.sql` on the populated database. The report queries in `db/analytics_queries.sql` use the same definitions as the dashboard. In each call to a view, specify an outer `ORDER BY` for display or pagination. Q1 and Q2 use descending monetary rank with the source identifier as the display tie-breaker. The rank itself uses merchandise value alone and leaves gaps after ties. For a fixed ten bars use `ORDER BY sales_rank, category_key NULLS LAST LIMIT 10`; a filter on rank can include more than ten rows.

## Financial definitions

All values are in Brazilian reais (BRL). `merchandise_value` sums the recorded item prices, `freight_value` sums the recorded freight, and `order_item_total` sums price plus freight on each line. `payment_value` sums recorded payment components. These are historical amounts across all statuses, including cancellations that have recorded lines or payments. The data do not support inferring refunds, net earnings or the allocation of order payments to individual sellers/categories. Use decimal arithmetic in the database and round for display.

For Q3 and Q4, start with all orders. Group items and payments independently by order ID and left join each result to orders. An absent child contributes zero to the corresponding recorded sum; its zero child count distinguishes absence from a recorded zero amount. With *i* lines and *p* payments on a matched order, joining raw children would repeat each line *p* times and each payment *i* times. The tests use these multiplicities to quantify inflation on the identical set of matched orders. Q1 and Q2 count each order once within its category or seller; summing those order counts across categories or sellers can double-count an order.

## View fields

All views below are in the `public` schema. Counts are integral; PostgreSQL may return sums of counts as `numeric`. Monetary values, means and percentages use `numeric`. Purchase timestamps are source-local timestamps without a time zone. Percent columns use a 0–100 scale. A NULL mean or change should be displayed as unavailable.

| View | Output column(s) | Definition / display guidance |
|---|---|---|
| `v_m5_category_sales` | `category_key`, `category_label` | Portuguese source key (nullable) and display text. Labels use English, then the Portuguese key, then “Uncategorized”. Group and filter on the key; use `IS NULL` for the missing bucket. |
| | `order_count`, `item_count` | Distinct orders in this category and numbered lines sold. An item ID is local to its order. |
| | `merchandise_value`, `freight_value`, `order_item_total`, `sales_rank` | Category line totals and merchandise rank. |
| `v_m5_seller_sales` | `seller_id`, `seller_state`, `seller_city` | Seller key and location recorded in the seller table. |
| | `order_count`, `item_count`, `distinct_product_count` | Distinct orders, lines sold and distinct product IDs for this seller. |
| | `merchandise_value`, `freight_value`, `order_item_total`, `sales_rank` | Seller line totals and merchandise rank. |
| `v_m5_customer_value` | `customer_unique_id`, `order_count`, `is_repeat_buyer` | Persistent buyer ID, total orders and Boolean for at least two orders. The underlying order join uses `customer_id`. |
| | `orders_without_items`, `orders_without_payments` | Orders in the buyer's history lacking the respective child type. |
| | `merchandise_value`, `freight_value`, `order_item_total`, `payment_value` | Lifetime line amounts and total recorded spending. |
| | `avg_payment_per_order`, `first_purchase_at`, `last_purchase_at` | Total recorded payment divided by all orders (rounded to cents); earliest and latest purchases. The latter supports recency at a caller-specified reference date. |
| `v_m5_monthly_trends` | `month_start`, `is_boundary_month` | First calendar date of each month. The first and last observed months are flagged for incomplete coverage in v2. |
| | `order_count`, `active_buyer_count` | All orders and distinct persistent buyers that month. A buyer may be active in several months. |
| | `order_item_total`, `payment_value` | Recorded amounts on orders purchased during the month, irrespective of when the order was delivered. |
| | `order_count_mom_pct`, `order_item_total_mom_pct` | 100 × (current − prior) / prior, rounded to two decimals. The calendar includes intervening zero-order months. A missing/zero prior value yields NULL. Changes involving a partial boundary month require caution. |
| `v_m5_delivery_performance` | `metric_name`, `metric_unit`, `delivered_order_count` | Metric/unit listed below and the full delivered cohort before pair exclusions. |
| | `valid_count`, `missing_count`, `negative_count`, `excluded_count` | Eligible observations, missing required milestones, invalid chronology among complete records, and their combined exclusions. Valid plus excluded equals the delivered cohort for each metric. |
| | `mean_duration`, `on_time_count`, `on_time_rate_pct` | Duration mean for elapsed-time rows; punctual count and percentage for the on-time row. Inapplicable outputs are NULL. |
| `v_m5_review_distribution` | `review_score`, `review_count`, `review_pct` | Integer bin 1–5, count of distinct review–order associations and share of all such associations. All five bins are returned, including empty bins. |
| `v_m5_reviews_by_delivery` | `delivery_group`, `review_count`, `reviewed_order_count`, `avg_review_score` | “on_time” or “late”, number of eligible review associations, distinct reviewed orders, and review-weighted mean score. Both groups are returned; an empty group has a NULL mean. |
| `v_m5_order_amounts` | `order_id`, `customer_id`, `order_purchase_timestamp`, `item_count`, `payment_count` | Shared Q3/Q4 input; exactly one row per order with customer record ID, purchase time and child counts. |
| | `merchandise_value`, `freight_value`, `order_item_total`, `payment_value` | Independently summed amounts per order. |
| `v_m5_delivery_observations` | `order_id`, `metric_name`, `metric_unit`, `exclusion_reason`, `metric_value` | One row per delivered order per metric. Reason is NULL for eligible rows, otherwise “missing” or “negative”. Value is NULL when excluded. Filter eligible duration rows to plot a distribution. |

### Delivery and review denominators

| Metric | Unit | Required pair or rule |
|---|---|---|
| `purchase_to_approval` | hours | Purchase → approval |
| `approval_to_carrier` | days | Approval → handoff to carrier |
| `carrier_to_customer` | days | Handoff to carrier → delivery to customer |
| `purchase_to_customer` | days | Purchase → delivery to customer |
| `on_time_delivery` | fraction per order | Actual delivery on or before the promised **calendar day** earns 1; later earns 0. The summary reports a percentage. |

For each duration, require both timestamps and an end at or after the start. Elapsed durations use fractions of a 24-hour day or 60-minute hour. Each interval has its own exclusions. For punctuality require purchase, actual delivery and estimated delivery. Count missing values first. Of the complete rows, exclude actual delivery before purchase or a promised day earlier than the purchase day. Delivery after the promised day remains an eligible late observation. For Q6b, each eligible review contributes one score. Multiple reviews of one order can contribute; M1 enforces uniqueness of the pair `(review_id, order_id)`. Differences between the group means describe reviewed deliveries and do not establish cause.

## Candidate index for B5

The seven explicit M1 indexes cover customer identity, customer–purchase lookups, item product and seller, review order, product category, and ZIP prefix. The order-item and order-payment primary keys both start with `order_id`, supporting per-order lookups even under E0. The leading `customer_id` in `idx_orders_customer_purchase` suits customer-scoped history. A range on the second column alone does not describe one contiguous time range in that B-tree across all customers.

For the all-status B5 workload, the approved E2 candidate is `CREATE INDEX idx_orders_purchase_timestamp ON public.orders (order_purchase_timestamp)`. Use a half-open predicate on the raw timestamp (e.g. 2017-10-01 inclusive to 2018-01-01 exclusive); apply month truncation only for grouping. A narrow range might benefit from an index or bitmap scan, while a broad range may retain a sequential scan. The benchmark records the E1 plans before adding this index and compares the quarter with 24–30 November 2017. Measured outcomes are reported in [Evaluation results](evaluation_results.md).

The Gate 2 planning-only check on PostgreSQL 19.0 used the quarter above with M1's indexes. Its plan read `orders` by sequential scan, sorted by purchase month and used GroupAggregate. This supplies the E1 observation motivating the candidate. The repeated timing and buffer comparisons belong to Gate 3.

## Gate 2 acceptance on Olist v2

The full import into `olist_m5_bench` committed 1,550,922 CSV records. All eight foreign-key checks returned zero orphans and all ten tables matched the source comparison in both directions. Nine M5 views were installed. All six report queries and the Q6 delivery comparison ran, and the full-snapshot suite passed 14 tests.

| Reconciliation (BRL) | Item total | Payment value |
|---|---:|---:|
| All 99,441 orders, children aggregated independently | 15,843,553.24 | 16,008,872.12 |
| 98,665 orders with both kinds of child, same aggregation | 15,843,409.78 | 15,846,280.17 |
| Same 98,665 orders, amounts weighted by the opposite child count to reproduce raw inner-join multiplicity | 16,566,543.85 | 20,308,134.71 |

For a local rerun on the verified full snapshot, use:

```sh
export PGDATABASE=olist_m5_bench
psql -X -v ON_ERROR_STOP=1 -d "$PGDATABASE" -f db/analytics_views.sql
psql -X -v ON_ERROR_STOP=1 -d "$PGDATABASE" -o /dev/null -f db/analytics_queries.sql
.venv/bin/python -m pytest -q tests/test_analytics.py
```
