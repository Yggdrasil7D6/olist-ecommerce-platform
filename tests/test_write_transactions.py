"""Exercise the integrated M3/M4 app against a fresh PostgreSQL database."""
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from decimal import Decimal
from pathlib import Path
from threading import Barrier

import psycopg2
import pytest
from fastapi.testclient import TestClient
from psycopg2 import sql

from backend.main import app


ROOT = Path(__file__).resolve().parents[1]
REVIEW = {
    "order_id": "order-a",
    "review_id": "review-a",
    "review_score": 4,
    "review_creation_date": "2018-07-04T13:15:00",
}
PAYMENT = {"payment_type": "voucher", "payment_installments": 0, "payment_value": "12.30"}
PAYMENTS_URL = "/orders/order-a/payments"


@pytest.fixture(scope="module")
def database():
    maintenance = os.environ.get("OLIST_TEST_ADMIN_DB")
    if not maintenance:
        pytest.skip("Set OLIST_TEST_ADMIN_DB to a maintenance database and use a role with CREATEDB.")
    name = "olist_m3_test_" + uuid.uuid4().hex
    with closing(psycopg2.connect(dbname=maintenance)) as admin:
        admin.autocommit = True
        with admin.cursor() as cur:
            cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            with closing(psycopg2.connect(dbname=name)) as conn:
                conn.autocommit = True
                with conn.cursor() as cur:
                    for path in ("db/schema.sql", "db/analytics_views.sql"):
                        cur.execute((ROOT / path).read_text(encoding="utf-8"))
                    cur.execute("""
                        INSERT INTO customers VALUES ('customer', 'buyer', '01001', 'São Paulo', 'SP');
                        INSERT INTO orders (order_id, customer_id, order_status, order_purchase_timestamp)
                        VALUES ('order-a', 'customer', 'delivered', '2018-07-01'),
                               ('order-b', 'customer', 'processing', '2018-07-02');
                    """)
                yield name, conn
        finally:
            with admin.cursor() as cur:
                cur.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


@pytest.fixture
def db(database, monkeypatch):
    name, conn = database
    monkeypatch.setenv("PGDATABASE", name)
    with conn.cursor() as cur:
        cur.execute("TRUNCATE public.order_payments, public.order_reviews")
        yield cur


@pytest.fixture
def client(db):
    # Surface the HTTP response a caller actually receives, including on failed COMMIT.
    with TestClient(app, raise_server_exceptions=False) as http:
        yield http


def test_committed_writes_visible_in_order_and_analytics(client):
    message = "It's here — in good condition.\nThank you!"
    review = dict(REVIEW, review_comment_title="Delivery", review_comment_message=message)
    response = client.post("/reviews", json=review)
    assert response.status_code == 201, response.text
    saved = response.json()
    assert saved["review_id"] == review["review_id"]
    assert saved["order_id"] == review["order_id"]
    assert saved["review_row_id"] > 0

    response = client.post(PAYMENTS_URL, json=PAYMENT)
    assert response.status_code == 201, response.text
    saved = response.json()
    assert (saved["order_id"], saved["payment_sequential"]) == ("order-a", 1)

    response = client.get("/orders/order-a")
    assert response.status_code == 200, response.text
    detail = response.json()
    assert detail["order_status"] == "delivered"
    [stored_review] = detail["reviews"]
    assert stored_review == {
        **{k: v for k, v in review.items() if k != "order_id"},
        "review_answer_timestamp": None,
    }
    [stored_payment] = detail["payments"]
    assert stored_payment["payment_type"] == "voucher"
    assert stored_payment["payment_installments"] == 0
    assert Decimal(stored_payment["payment_value"]) == Decimal("12.30")

    response = client.get("/analytics")
    assert response.status_code == 200, response.text
    totals = response.json()
    assert totals["headline"]["order_count"] == 2
    assert Decimal(totals["headline"]["payment_value"]) == Decimal("12.30")
    assert {row["review_score"]: row["review_count"] for row in totals["reviews"]} == {
        1: 0, 2: 0, 3: 0, 4: 1, 5: 0,
    }


def test_duplicate_means_the_same_review_and_order(client, db):
    assert client.post("/reviews", json=REVIEW).status_code == 201
    assert client.post("/reviews", json=dict(REVIEW, review_score=1)).status_code == 409
    assert client.post("/reviews", json=dict(REVIEW, review_id="review-b")).status_code == 201
    assert client.post("/reviews", json=dict(REVIEW, order_id="order-b")).status_code == 201
    db.execute("SELECT order_id, review_id, review_score FROM order_reviews ORDER BY 1, 2")
    assert db.fetchall() == [
        ("order-a", "review-a", 4), ("order-a", "review-b", 4), ("order-b", "review-a", 4),
    ]


def test_review_answer_time_round_trips_when_supplied(client):
    timestamp = "2018-07-04T16:20:01.123456"
    response = client.post("/reviews", json=dict(REVIEW, review_answer_timestamp=timestamp))
    assert response.status_code == 201, response.text
    assert response.json()["review_answer_timestamp"] == timestamp
    detail = client.get("/orders/order-a")
    assert detail.status_code == 200, detail.text
    assert detail.json()["reviews"][0]["review_answer_timestamp"] == timestamp


@pytest.mark.parametrize(("url", "body", "status"), [
    ("/reviews", dict(REVIEW, order_id="unknown"), 404),
    ("/orders/unknown/payments", PAYMENT, 404),
    ("/reviews", dict(REVIEW, review_id=" "), 422),
    ("/reviews", dict(REVIEW, review_score=0), 422),
    ("/reviews", dict(REVIEW, review_score=6), 422),
    ("/reviews", {k: v for k, v in REVIEW.items() if k != "review_creation_date"}, 422),
    ("/reviews", dict(REVIEW, review_creation_date="invalid"), 422),
    ("/reviews", dict(REVIEW, review_creation_date="2018-07-04T13:15:00Z"), 422),
    ("/reviews", dict(REVIEW, review_comment_message="a\x00b"), 422),
    ("/reviews", dict(REVIEW, review_row_id=12), 422),
    (PAYMENTS_URL, dict(PAYMENT, payment_value="-0.01"), 422),
    (PAYMENTS_URL, dict(PAYMENT, payment_value="1.234"), 422),
    (PAYMENTS_URL, dict(PAYMENT, payment_value="10000000000.00"), 422),
    (PAYMENTS_URL, dict(PAYMENT, payment_value="NaN"), 422),
    (PAYMENTS_URL, dict(PAYMENT, payment_installments=-1), 422),
    (PAYMENTS_URL, dict(PAYMENT, payment_installments=2147483648), 422),
    (PAYMENTS_URL, dict(PAYMENT, payment_type=" "), 422),
    (PAYMENTS_URL, dict(PAYMENT, payment_sequential=7), 422),
])
def test_rejected_requests_leave_both_tables_empty(client, db, url, body, status):
    response = client.post(url, json=body)
    assert response.status_code == status, response.text
    db.execute("SELECT (SELECT count(*) FROM order_reviews), (SELECT count(*) FROM order_payments)")
    assert db.fetchone() == (0, 0)


def test_payment_boundaries_and_independent_order_sequences(client):
    for url, amount, seq in [
        (PAYMENTS_URL, "0.00", 1),
        (PAYMENTS_URL, "9999999999.99", 2),
        ("/orders/order-b/payments", "0.00", 1),
    ]:
        response = client.post(url, json=dict(PAYMENT, payment_value=amount))
        assert response.status_code == 201, response.text
        result = response.json()
        assert result["payment_sequential"] == seq
        assert Decimal(result["payment_value"]) == Decimal(amount)


@pytest.mark.parametrize(("amount", "status"), [
    ("12.34", 201), ("9999999999.9900001", 422), ("-1e-400", 422),
])
def test_json_numeric_amount_preserves_input_precision(client, db, amount, status):
    # Send the JSON token as typed by the client, without Python float rounding.
    data = '{"payment_type":"voucher","payment_installments":1,"payment_value":' + amount + '}'
    response = client.post(PAYMENTS_URL, content=data, headers={"Content-Type": "application/json"})
    assert response.status_code == status, response.text
    db.execute("SELECT payment_value FROM order_payments")
    assert db.fetchall() == ([(Decimal(amount),)] if status == 201 else [])


def test_exhausted_payment_sequence_preserves_prior_row(client, db):
    db.execute("INSERT INTO order_payments VALUES ('order-a', 2147483647, 'voucher', 0, 5.00)")
    response = client.post(PAYMENTS_URL, json=PAYMENT)
    assert response.status_code == 409, response.text
    db.execute("SELECT payment_sequential, payment_value FROM order_payments")
    assert db.fetchall() == [(2147483647, Decimal("5.00"))]


@pytest.mark.parametrize(("url", "body"), [("/reviews", REVIEW), (PAYMENTS_URL, PAYMENT)])
def test_database_unavailable_returns_503(client, monkeypatch, url, body):
    missing_database = "olist_m3_missing_" + uuid.uuid4().hex
    monkeypatch.setenv("PGDATABASE", missing_database)
    response = client.post(url, json=body)
    assert response.status_code == 503, response.text
    assert missing_database not in response.text


@pytest.mark.parametrize(("table", "url", "body"), [
    ("order_reviews", "/reviews", REVIEW),
    ("order_payments", PAYMENTS_URL, PAYMENT),
])
def test_deferred_failure_rolls_back_and_same_request_can_succeed(client, db, table, url, body):
    # The INSERT and RETURNING succeed. PostgreSQL rejects the transaction only at COMMIT.
    db.execute("""
        CREATE FUNCTION m3_reject_commit() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'm3_commit_test_marker';
        END;
        $$
    """)
    db.execute(sql.SQL("""
        CREATE CONSTRAINT TRIGGER m3_fail_at_commit AFTER INSERT ON {}
        DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION m3_reject_commit()
    """).format(sql.Identifier(table)))
    try:
        response = client.post(url, json=body)
        assert response.status_code == 500, response.text
        assert "m3_commit_test_marker" not in response.text
        db.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table)))
        assert db.fetchone() == (0,)
    finally:
        db.execute(sql.SQL("DROP TRIGGER m3_fail_at_commit ON {}").format(sql.Identifier(table)))
        db.execute("DROP FUNCTION m3_reject_commit()")

    response = client.post(url, json=body)
    assert response.status_code == 201, response.text
    db.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(table)))
    assert db.fetchone() == (1,)


def post_concurrently(client, url, body, count=4):
    barrier = Barrier(count)

    def submit(_):
        barrier.wait(timeout=10)
        return client.post(url, json=body)

    with ThreadPoolExecutor(max_workers=count) as pool:
        return list(pool.map(submit, range(count)))


def test_simultaneous_duplicate_reviews_have_one_winner(client, db):
    responses = post_concurrently(client, "/reviews", REVIEW)
    assert sorted(r.status_code for r in responses) == [201, 409, 409, 409]
    db.execute("SELECT review_id, order_id FROM order_reviews")
    assert db.fetchall() == [("review-a", "order-a")]


def test_simultaneous_payments_append_after_existing_maximum(client, db):
    db.execute("""
        INSERT INTO order_payments VALUES ('order-a', 3, 'voucher', 0, 5.00)
    """)
    responses = post_concurrently(client, PAYMENTS_URL, PAYMENT)
    assert [r.status_code for r in responses] == [201] * 4
    assert sorted(r.json()["payment_sequential"] for r in responses) == [4, 5, 6, 7]
    db.execute("SELECT payment_sequential, payment_value FROM order_payments ORDER BY payment_sequential")
    assert db.fetchall() == [(3, Decimal("5.00"))] + [(seq, Decimal("12.30")) for seq in range(4, 8)]
