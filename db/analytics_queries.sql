-- Install db/analytics_views.sql first. The views hold the canonical query logic
-- for PostgreSQL and M4. These six reports specify stable columns and result order.
-- Monetary amounts are BRL. No payment is allocated to a category or seller.

-- Q1. Across all lines, rank categories by recorded merchandise value (ties share
-- a rank). A multi-category order counts once in each category it bought from.
-- category_key remains Portuguese; the display label falls back to that key or
-- 'Uncategorized' if the product has no category. All three item amounts reconcile.
SELECT sales_rank, category_key, category_label, order_count, item_count,
       merchandise_value, freight_value, order_item_total
FROM public.v_m5_category_sales
ORDER BY sales_rank, category_key NULLS LAST;

-- Q2. Compare sellers with recorded sales. item_count is the number of lines sold;
-- distinct_product_count measures assortment. Geography comes from sellers.
SELECT sales_rank, seller_id, seller_state, seller_city, order_count, item_count,
       distinct_product_count, merchandise_value, freight_value, order_item_total
FROM public.v_m5_seller_sales
ORDER BY sales_rank, seller_id;

-- Q3. Customer lifetime value is recorded payment summed by persistent buyer ID.
-- The shared order view LEFT JOINs separate item/payment aggregates to orders.
-- Counts cover orders with absent children; AOV includes every order in its denominator.
SELECT customer_unique_id, order_count, is_repeat_buyer, orders_without_items, orders_without_payments,
       merchandise_value, freight_value, order_item_total, payment_value,
       avg_payment_per_order, first_purchase_at, last_purchase_at
FROM public.v_m5_customer_value
ORDER BY payment_value DESC, customer_unique_id;

-- Q4. Group by purchase month using one financial row per order. Distinct buyers
-- are counted within each month. Empty months appear as zero; LAG compares adjacent
-- calendar months. Percent change is NULL when the prior month is absent or zero.
SELECT month_start, is_boundary_month, order_count, active_buyer_count, order_item_total, payment_value,
       order_count_mom_pct, order_item_total_mom_pct
FROM public.v_m5_monthly_trends
ORDER BY month_start;

-- Q5. Each delivered order contributes to the denominator for each metric.
-- Only eligible pairs contribute a duration/rate. Inspect missing and reversed
-- pairs separately; an invalid handoff does not invalidate a valid end-to-end pair.
SELECT metric_name, metric_unit, delivered_order_count, valid_count, missing_count,
       negative_count, excluded_count, mean_duration, on_time_count, on_time_rate_pct
FROM public.v_m5_delivery_performance
ORDER BY metric_name;

-- Q6a. Stars 1–5. Each (review_id, order_id) association has one vote across all
-- orders; the denominator is the number of review associations.
SELECT review_score, review_count, review_pct
FROM public.v_m5_review_distribution
ORDER BY review_score;

-- Q6b. Restrict to reviewed orders with valid delivery classification. A delivery
-- during the promised date is on time. Each review on an eligible order contributes
-- once; reviewed_order_count exposes differences between order and review counts.
SELECT delivery_group, review_count, reviewed_order_count, avg_review_score
FROM public.v_m5_reviews_by_delivery
ORDER BY delivery_group;
