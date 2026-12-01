"""Gate 2 integration tests for the unmodified Olist v2 snapshot in olist_m5_bench."""
import os
from decimal import Decimal
from pathlib import Path

import psycopg2
import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def db():
    name = os.environ.get("PGDATABASE", "olist_m5_bench")
    if name != "olist_m5_bench":
        pytest.fail("Set PGDATABASE=olist_m5_bench for the full-snapshot M5 tests.")
    conn = psycopg2.connect(dbname=name, host=os.environ.get("PGHOST", "/tmp"),
                            connect_timeout=5, application_name="m5_correctness")
    conn.set_session(readonly=True, isolation_level="REPEATABLE READ")
    try:
        with conn.cursor() as cur:
            yield cur
    finally:
        conn.close()


def rows(db, sql, args=None):
    db.execute(sql, args)
    return db.fetchall()


def one(db, sql, args=None):
    (row,) = rows(db, sql, args)
    return row


def test_order_and_buyer_identity(db):
    assert one(db, """SELECT count(*), count(DISTINCT o.customer_id),
                     count(DISTINCT c.customer_unique_id)
                     FROM orders o JOIN customers c USING (customer_id)""") == (99441, 99441, 96096)
    assert one(db, """SELECT count(*), count(*) FILTER (WHERE is_repeat_buyer), sum(order_count)
                     FROM v_m5_customer_value""") == (96096, 2997, 99441)
    # Independently join payments to orders with no items in this baseline.
    assert one(db, """
        WITH by_order AS (
            SELECT o.order_id, c.customer_unique_id, o.order_purchase_timestamp,
                   coalesce(sum(p.payment_value), 0) AS paid
            FROM orders o JOIN customers c USING (customer_id)
            LEFT JOIN order_payments p USING (order_id)
            GROUP BY o.order_id, c.customer_unique_id
        ), baseline AS (
            SELECT customer_unique_id, count(*) n, sum(paid) paid, round(avg(paid), 2) aov,
                   min(order_purchase_timestamp) first_at, max(order_purchase_timestamp) last_at
            FROM by_order GROUP BY customer_unique_id
        )
        SELECT count(*) FROM baseline b FULL JOIN v_m5_customer_value v USING (customer_unique_id)
        WHERE b.n IS NULL OR v.order_count IS NULL OR
              (b.n, b.n >= 2, b.paid, b.aov, b.first_at, b.last_at) IS DISTINCT FROM
              (v.order_count, v.is_repeat_buyer, v.payment_value, v.avg_payment_per_order,
               v.first_purchase_at, v.last_purchase_at)
    """) == (0,)


def test_missing_children_and_split_payments(db):
    assert one(db, """SELECT count(*), count(DISTINCT order_id),
                     count(*) FILTER (WHERE item_count = 0),
                     count(*) FILTER (WHERE payment_count = 0),
                     count(*) FILTER (WHERE payment_count > 1)
                     FROM v_m5_order_amounts""") == (99441, 99441, 775, 1, 2961)
    assert one(db, """SELECT count(*) FROM (
                       SELECT order_id, count(*) FROM order_payments GROUP BY order_id
                       HAVING count(*) > 1) AS split""") == (2961,)
    assert one(db, """SELECT sum(orders_without_items), sum(orders_without_payments)
                     FROM v_m5_customer_value""") == (775, 1)


def test_amounts_and_fanout(db):
    line_baseline = one(db, """SELECT sum(price), sum(freight_value), sum(price + freight_value)
                              FROM order_items""")
    payment_baseline = one(db, "SELECT sum(payment_value) FROM order_payments")[0]
    for view in ("v_m5_order_amounts", "v_m5_customer_value", "v_m5_category_sales", "v_m5_seller_sales"):
        assert one(db, f"SELECT sum(merchandise_value), sum(freight_value), sum(order_item_total) FROM {view}") == line_baseline
    for view in ("v_m5_order_amounts", "v_m5_customer_value", "v_m5_monthly_trends"):
        assert one(db, f"SELECT sum(order_item_total), sum(payment_value) FROM {view}") == (line_baseline[2], payment_baseline)
    # Exact inner-join multiplicities on the same matched orders; no raw child-to-child join.
    true_items, multiplied_items, true_pay, multiplied_pay = one(db, """
        SELECT sum(order_item_total), sum(order_item_total * payment_count),
               sum(payment_value), sum(payment_value * item_count)
        FROM v_m5_order_amounts WHERE item_count > 0 AND payment_count > 0
    """)
    assert multiplied_items > true_items and multiplied_pay > true_pay


def test_categories_and_ranking(db):
    assert one(db, """SELECT count(*) FILTER (WHERE p.product_category_name IS NULL),
                     count(*) FILTER (WHERE p.product_category_name IS NOT NULL AND t.product_category_name_english IS NULL),
                     count(DISTINCT p.product_category_name) FILTER (WHERE t.product_category_name_english IS NULL)
                     FROM products p LEFT JOIN category_translation t USING (product_category_name)""") == (610, 13, 2)
    # Group independently by the source category, preserving its NULL key.
    expected = rows(db, """
        SELECT p.product_category_name, count(DISTINCT i.order_id), count(*), sum(i.price),
               sum(i.freight_value), sum(i.price + i.freight_value)
        FROM order_items i JOIN products p USING (product_id) GROUP BY 1 ORDER BY 1 NULLS LAST
    """)
    assert rows(db, """SELECT category_key, order_count, item_count, merchandise_value,
                      freight_value, order_item_total FROM v_m5_category_sales ORDER BY 1 NULLS LAST""") == expected
    labels = dict(rows(db, """SELECT category_key, category_label FROM v_m5_category_sales
                             WHERE category_key IS NULL OR category_key IN
                             ('pc_gamer', 'portateis_cozinha_e_preparadores_de_alimentos')"""))
    assert labels == {None: "Uncategorized", "pc_gamer": "pc_gamer",
                      "portateis_cozinha_e_preparadores_de_alimentos": "portateis_cozinha_e_preparadores_de_alimentos"}
    for view in ("v_m5_category_sales", "v_m5_seller_sales"):
        assert one(db, f"""SELECT count(*) FROM (SELECT sales_rank,
                        rank() OVER (ORDER BY merchandise_value DESC) expected FROM {view}) r
                        WHERE sales_rank <> expected""") == (0,)


def test_seller_grain(db):
    assert rows(db, """SELECT seller_id, seller_state, seller_city, order_count, item_count,
                      distinct_product_count, merchandise_value, freight_value, order_item_total
                      FROM v_m5_seller_sales ORDER BY seller_id""") == rows(db, """
        SELECT s.seller_id, s.seller_state, s.seller_city, count(DISTINCT i.order_id), count(*),
               count(DISTINCT i.product_id), sum(i.price), sum(i.freight_value), sum(i.price + i.freight_value)
        FROM sellers s JOIN order_items i USING (seller_id) GROUP BY s.seller_id ORDER BY s.seller_id
    """)


def test_calendar_and_mom(db):
    counts = {month: (n, b) for month, n, b in rows(db, """
        SELECT date_trunc('month', o.order_purchase_timestamp)::date, count(*), count(DISTINCT c.customer_unique_id)
        FROM orders o JOIN customers c USING (customer_id) GROUP BY 1
    """)}
    item_totals = dict(rows(db, """SELECT date_trunc('month', o.order_purchase_timestamp)::date,
                                  sum(i.price + i.freight_value) FROM orders o JOIN order_items i USING (order_id)
                                  GROUP BY 1"""))
    pay_totals = dict(rows(db, """SELECT date_trunc('month', o.order_purchase_timestamp)::date,
                                 sum(p.payment_value) FROM orders o JOIN order_payments p USING (order_id)
                                 GROUP BY 1"""))
    months = rows(db, """SELECT month_start, is_boundary_month, order_count, active_buyer_count,
                        order_item_total, payment_value, order_count_mom_pct, order_item_total_mom_pct
                        FROM v_m5_monthly_trends ORDER BY month_start""")
    assert (months[0][0], months[-1][0]) == (min(counts), max(counts))
    prev_month = prev_n = prev_total = None
    for month, boundary, n, buyers, total, pay, order_mom, amount_mom in months:
        assert boundary == (month in (min(counts), max(counts)))
        assert (n, buyers, total, pay) == (*counts.get(month, (0, 0)), item_totals.get(month, 0), pay_totals.get(month, 0))
        if prev_month is not None:
            assert (month.year - prev_month.year) * 12 + month.month - prev_month.month == 1
        for x, prev, pct in [(n, prev_n, order_mom), (total, prev_total, amount_mom)]:
            if prev:
                assert abs(pct - 100 * (Decimal(x) - prev) / prev) <= Decimal("0.005")
            else:
                assert pct is None
        prev_month, prev_n, prev_total = month, n, total


def test_source_time_anomalies(db):
    assert one(db, """SELECT count(*) FILTER (WHERE order_approved_at IS NULL),
        count(*) FILTER (WHERE order_delivered_carrier_date IS NULL),
        count(*) FILTER (WHERE order_delivered_customer_date IS NULL),
        count(*) FILTER (WHERE order_delivered_carrier_date < order_approved_at),
        count(*) FILTER (WHERE order_delivered_customer_date < order_delivered_carrier_date)
        FROM orders""") == (160, 1783, 2965, 1359, 23)


@pytest.mark.parametrize("metric,start,end,seconds", [
    ("purchase_to_approval", "order_purchase_timestamp", "order_approved_at", 3600),
    ("approval_to_carrier", "order_approved_at", "order_delivered_carrier_date", 86400),
    ("carrier_to_customer", "order_delivered_carrier_date", "order_delivered_customer_date", 86400),
    ("purchase_to_customer", "order_purchase_timestamp", "order_delivered_customer_date", 86400),
])
def test_delivered_pairs(db, metric, start, end, seconds):
    expected = one(db, f"""SELECT count(*), count(*) FILTER (WHERE {end} >= {start}),
        count(*) FILTER (WHERE {start} IS NULL OR {end} IS NULL), count(*) FILTER (WHERE {end} < {start}),
        avg(extract(epoch FROM {end} - {start}) / {seconds}) FILTER (WHERE {end} >= {start})
        FROM orders WHERE order_status = 'delivered'""")
    n, valid, missing, negative, excluded, avg, pct = one(db, """
        SELECT delivered_order_count, valid_count, missing_count, negative_count, excluded_count,
               mean_duration, on_time_rate_pct FROM v_m5_delivery_performance WHERE metric_name = %s
    """, (metric,))
    assert (n, valid, missing, negative, avg) == expected
    assert n == 96478 and n == valid + excluded and excluded == missing + negative and pct is None


def test_punctuality_denominator(db):
    n, valid, missing, negative, excluded, on_time, rate = one(db, """
        SELECT delivered_order_count, valid_count, missing_count, negative_count, excluded_count,
               on_time_count, on_time_rate_pct FROM v_m5_delivery_performance WHERE metric_name = 'on_time_delivery'
    """)
    expected = one(db, """
        WITH dates AS (
            SELECT order_purchase_timestamp p, order_delivered_customer_date d, order_estimated_delivery_date e
            FROM orders WHERE order_status = 'delivered'
        ) SELECT count(*), count(*) FILTER (WHERE d >= p AND e::date >= p::date),
            count(*) FILTER (WHERE p IS NULL OR d IS NULL OR e IS NULL),
            count(*) FILTER (WHERE p IS NOT NULL AND d IS NOT NULL AND e IS NOT NULL AND (d < p OR e::date < p::date)),
            count(*) FILTER (WHERE d >= p AND e::date >= p::date AND d::date <= e::date)
        FROM dates
    """)
    assert (n, valid, missing, negative, on_time) == expected
    assert n == valid + excluded and excluded == missing + negative
    assert abs(rate - 100 * Decimal(on_time) / valid) < Decimal("0.00000001")


def test_review_grain_and_delivery_groups(db):
    assert one(db, """SELECT count(*), count(DISTINCT review_id), count(DISTINCT (review_id, order_id))
                     FROM order_reviews""") == (99224, 98410, 99224)
    assert one(db, """SELECT count(*) FROM (SELECT review_id FROM order_reviews GROUP BY review_id
                     HAVING count(DISTINCT order_id) > 1) r""") == (789,)
    by_score = rows(db, """SELECT review_score, count(DISTINCT (review_id, order_id))
                          FROM order_reviews GROUP BY 1 ORDER BY 1""")
    dist = rows(db, "SELECT review_score, review_count, review_pct FROM v_m5_review_distribution ORDER BY 1")
    assert [(s, n) for s, n, _ in dist] == by_score
    assert [s for s, _, _ in dist] == list(range(1, 6))
    for _, n, pct in dist:
        assert abs(pct - Decimal(100 * n) / 99224) < Decimal("0.00000001")
    assert rows(db, """SELECT delivery_group, review_count, reviewed_order_count, avg_review_score
                      FROM v_m5_reviews_by_delivery ORDER BY 1""") == rows(db, """
        SELECT CASE WHEN o.order_delivered_customer_date::date <= o.order_estimated_delivery_date::date
                    THEN 'on_time' ELSE 'late' END, count(DISTINCT (r.review_id, r.order_id)),
               count(DISTINCT r.order_id), avg(r.review_score)
        FROM order_reviews r JOIN orders o USING (order_id)
        WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date >= o.order_purchase_timestamp
          AND o.order_estimated_delivery_date::date >= o.order_purchase_timestamp::date
        GROUP BY 1 ORDER BY 1
    """)


def test_report_queries_execute(db):
    db.execute((ROOT / "db" / "analytics_queries.sql").read_text(encoding="utf-8"))
    assert {row[0] for row in db.fetchall()} == {"on_time", "late"}
