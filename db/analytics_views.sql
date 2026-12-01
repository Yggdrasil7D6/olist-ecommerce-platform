-- M5 analytics API. PostgreSQL; install after the M1 schema. DDL is atomic.
BEGIN;

-- Shared grain for Q3/Q4: one row for every order, including orders with no
-- items or no payments. Aggregate each independent many-side before joining.
CREATE OR REPLACE VIEW public.v_m5_order_amounts AS
WITH items AS (
    SELECT order_id, count(*) AS item_count, sum(price) AS merchandise_value,
           sum(freight_value) AS freight_value, sum(price + freight_value) AS order_item_total
    FROM public.order_items
    GROUP BY order_id
), payments AS (
    SELECT order_id, count(*) AS payment_count, sum(payment_value) AS payment_value
    FROM public.order_payments
    GROUP BY order_id
)
SELECT o.order_id, o.customer_id, o.order_purchase_timestamp,
       coalesce(i.item_count, 0) AS item_count, coalesce(p.payment_count, 0) AS payment_count,
       coalesce(i.merchandise_value, 0) AS merchandise_value,
       coalesce(i.freight_value, 0) AS freight_value,
       coalesce(i.order_item_total, 0) AS order_item_total,
       coalesce(p.payment_value, 0) AS payment_value
FROM public.orders AS o
LEFT JOIN items AS i ON i.order_id = o.order_id
LEFT JOIN payments AS p ON p.order_id = o.order_id;

-- Q1. Retain both untranslated keys and the separate NULL-category bucket.
CREATE OR REPLACE VIEW public.v_m5_category_sales AS
WITH sales AS (
    SELECT p.product_category_name AS category_key,
           coalesce(t.product_category_name_english, p.product_category_name, 'Uncategorized') AS category_label,
           count(DISTINCT i.order_id) AS order_count, count(*) AS item_count,
           sum(i.price) AS merchandise_value, sum(i.freight_value) AS freight_value,
           sum(i.price + i.freight_value) AS order_item_total
    FROM public.order_items AS i
    JOIN public.products AS p ON p.product_id = i.product_id
    LEFT JOIN public.category_translation AS t USING (product_category_name)
    GROUP BY p.product_category_name, t.product_category_name_english
)
SELECT sales.*, rank() OVER (ORDER BY merchandise_value DESC) AS sales_rank
FROM sales;

-- Q2. Aggregate lines before attaching seller attributes; ties share a rank.
CREATE OR REPLACE VIEW public.v_m5_seller_sales AS
WITH sales AS (
    SELECT seller_id, count(DISTINCT order_id) AS order_count, count(*) AS item_count,
           count(DISTINCT product_id) AS distinct_product_count, sum(price) AS merchandise_value,
           sum(freight_value) AS freight_value, sum(price + freight_value) AS order_item_total
    FROM public.order_items
    GROUP BY seller_id
)
SELECT s.seller_id, s.seller_state, s.seller_city, a.order_count, a.item_count,
       a.distinct_product_count, a.merchandise_value, a.freight_value, a.order_item_total,
       rank() OVER (ORDER BY a.merchandise_value DESC) AS sales_rank
FROM sales AS a JOIN public.sellers AS s USING (seller_id);

-- Q3. Recorded spending uses payments. Include all orders in the AOV denominator.
CREATE OR REPLACE VIEW public.v_m5_customer_value AS
SELECT c.customer_unique_id, count(*) AS order_count, count(*) >= 2 AS is_repeat_buyer,
       count(*) FILTER (WHERE a.item_count = 0) AS orders_without_items,
       count(*) FILTER (WHERE a.payment_count = 0) AS orders_without_payments,
       sum(a.merchandise_value) AS merchandise_value, sum(a.freight_value) AS freight_value,
       sum(a.order_item_total) AS order_item_total, sum(a.payment_value) AS payment_value,
       round(avg(a.payment_value), 2) AS avg_payment_per_order,
       min(a.order_purchase_timestamp) AS first_purchase_at,
       max(a.order_purchase_timestamp) AS last_purchase_at
FROM public.v_m5_order_amounts AS a JOIN public.customers AS c USING (customer_id)
GROUP BY c.customer_unique_id;

-- Q4. Build a calendar for true month-to-month comparisons, including empty months.
CREATE OR REPLACE VIEW public.v_m5_monthly_trends AS
WITH monthly AS (
    SELECT date_trunc('month', a.order_purchase_timestamp) AS month_start,
           count(*) AS order_count, count(DISTINCT c.customer_unique_id) AS active_buyer_count,
           sum(a.order_item_total) AS order_item_total, sum(a.payment_value) AS payment_value
    FROM public.v_m5_order_amounts AS a JOIN public.customers AS c USING (customer_id)
    GROUP BY 1
), bounds AS (
    SELECT min(month_start) AS first_month, max(month_start) AS last_month FROM monthly
), calendar AS (
    SELECT m.month_start, m.month_start IN (b.first_month, b.last_month) AS is_boundary_month,
           coalesce(a.order_count, 0) AS order_count, coalesce(a.active_buyer_count, 0) AS active_buyer_count,
           coalesce(a.order_item_total, 0) AS order_item_total, coalesce(a.payment_value, 0) AS payment_value
    FROM bounds AS b CROSS JOIN LATERAL
         generate_series(b.first_month, b.last_month, interval '1 month') AS m(month_start)
    LEFT JOIN monthly AS a USING (month_start)
), previous AS (
    SELECT calendar.*, lag(order_count) OVER w AS prev_order_count,
           lag(order_item_total) OVER w AS prev_order_item_total
    FROM calendar WINDOW w AS (ORDER BY month_start)
)
SELECT month_start::date AS month_start, is_boundary_month, order_count, active_buyer_count,
       order_item_total, payment_value,
       round(100.0 * (order_count - prev_order_count) / nullif(prev_order_count, 0), 2) AS order_count_mom_pct,
       round(100.0 * (order_item_total - prev_order_item_total) / nullif(prev_order_item_total, 0), 2)
           AS order_item_total_mom_pct
FROM previous;

-- Q5. One observation per delivered order per metric. Exclusions apply only
-- to the timestamps needed by that metric. Punctuality uses the promised calendar day.
CREATE OR REPLACE VIEW public.v_m5_delivery_observations AS
WITH pairs AS (
    SELECT o.order_id, o.order_estimated_delivery_date AS estimate, p.*
    FROM public.orders AS o
    CROSS JOIN LATERAL (VALUES
        ('purchase_to_approval',  'hours',    o.order_purchase_timestamp,     o.order_approved_at),
        ('approval_to_carrier',   'days',     o.order_approved_at,            o.order_delivered_carrier_date),
        ('carrier_to_customer',   'days',     o.order_delivered_carrier_date, o.order_delivered_customer_date),
        ('purchase_to_customer',  'days',     o.order_purchase_timestamp,     o.order_delivered_customer_date),
        ('on_time_delivery',      'fraction', o.order_purchase_timestamp,     o.order_delivered_customer_date)
    ) AS p(metric_name, metric_unit, start_at, end_at)
    WHERE o.order_status = 'delivered'
), classified AS (
    SELECT pairs.*,
           CASE WHEN start_at IS NULL OR end_at IS NULL OR (metric_name = 'on_time_delivery' AND estimate IS NULL)
                    THEN 'missing'
                WHEN end_at < start_at OR (metric_name = 'on_time_delivery' AND estimate::date < start_at::date)
                    THEN 'negative' END AS exclusion_reason
    FROM pairs
)
SELECT order_id, metric_name, metric_unit, exclusion_reason,
       CASE WHEN exclusion_reason IS NULL THEN
           CASE metric_unit WHEN 'fraction' THEN (end_at::date <= estimate::date)::integer::numeric
                            WHEN 'hours' THEN extract(epoch FROM end_at - start_at) / 3600
                            ELSE extract(epoch FROM end_at - start_at) / 86400 END
       END AS metric_value
FROM classified;

CREATE OR REPLACE VIEW public.v_m5_delivery_performance AS
SELECT metric_name, metric_unit, count(*) AS delivered_order_count,
       count(metric_value) AS valid_count, count(*) FILTER (WHERE exclusion_reason = 'missing') AS missing_count,
       count(*) FILTER (WHERE exclusion_reason = 'negative') AS negative_count,
       count(*) - count(metric_value) AS excluded_count,
       CASE WHEN metric_unit <> 'fraction' THEN avg(metric_value) END AS mean_duration,
       CASE WHEN metric_unit = 'fraction' THEN count(*) FILTER (WHERE metric_value = 1) END AS on_time_count,
       CASE WHEN metric_unit = 'fraction' THEN 100 * avg(metric_value) END AS on_time_rate_pct
FROM public.v_m5_delivery_observations
GROUP BY metric_name, metric_unit;

-- Q6. M1 enforces UNIQUE (review_id, order_id). COUNT(*) is exact at that grain.
CREATE OR REPLACE VIEW public.v_m5_review_distribution AS
WITH scores AS (
    SELECT review_score, count(*) AS n FROM public.order_reviews GROUP BY review_score
), bins AS (
    SELECT s.review_score, coalesce(n, 0) AS review_count
    FROM generate_series(1, 5) AS s(review_score) LEFT JOIN scores USING (review_score)
)
SELECT review_score, review_count, 100.0 * review_count / nullif(sum(review_count) OVER (), 0) AS review_pct
FROM bins;

CREATE OR REPLACE VIEW public.v_m5_reviews_by_delivery AS
WITH rated AS (
    SELECT d.metric_value = 1 AS is_on_time, count(*) AS review_count,
           count(DISTINCT r.order_id) AS reviewed_order_count, avg(r.review_score) AS avg_review_score
    FROM public.v_m5_delivery_observations AS d JOIN public.order_reviews AS r USING (order_id)
    WHERE d.metric_name = 'on_time_delivery' AND d.exclusion_reason IS NULL
    GROUP BY 1
)
SELECT g.delivery_group, coalesce(r.review_count, 0) AS review_count,
       coalesce(r.reviewed_order_count, 0) AS reviewed_order_count, r.avg_review_score
FROM (VALUES (true, 'on_time'), (false, 'late')) AS g(is_on_time, delivery_group)
LEFT JOIN rated AS r USING (is_on_time);

COMMIT;
