"""M6 independent write acceptance against the pinned integrated app and real DBs.

M3 owns test_write_transactions.py. This module targets its remaining acceptance
gaps: literal SQL payloads, strict JSON types, lock-wait visibility, mixed writers
and a complete-data copy. Environment patching does not mock database behavior.
The functional-only run excludes the previously authored payload case; use the
explicit selection documented in docs/member6/test_plan.md.
"""
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from decimal import Decimal
import json
from pathlib import Path
from threading import Barrier
from urllib.parse import quote

import psycopg2
import pytest
from fastapi.testclient import TestClient
from psycopg2 import sql

from test_api_db import (api_db, api_json, api_rows, api_state, database_factory,
                         db, m4_app)


def review(**changes):
    return {"order_id": "o1", "review_id": "m6-new", "review_score": 4,
            "review_creation_date": "2018-01-10T12:00:00", **changes}


def payment(**changes):
    return {"payment_type": "voucher", "payment_installments": 0,
            "payment_value": "2.50", **changes}


def business_state(conn):
    """Identity gaps are legal; compare rows rather than sequence allocation."""
    result = api_state(conn)
    result.pop("sequences")
    return result


@pytest.fixture
def write_client(api_db, m4_app, monkeypatch):
    monkeypatch.setenv("PGAPPNAME", "m6_write_acceptance_" + uuid.uuid4().hex)
    with TestClient(m4_app, raise_server_exceptions=False) as client:
        yield client


def test_sql_payloads_are_saved_as_literal_values(write_client, api_db):
    payload = "m6'; DROP TABLE public.orders CASCADE; --"
    with api_db.cursor() as cur:
        cur.execute("INSERT INTO orders (order_id,customer_id,order_status,order_purchase_timestamp) "
                    "VALUES (%s,%s,%s,%s)", (payload, "c1", "created", "2018-01-01"))
    api_db.commit()
    malicious_review = review(order_id=payload, review_id=payload,
                              review_comment_title=payload, review_comment_message=payload)
    response = write_client.post("/reviews", json=malicious_review)
    assert response.status_code == 201, response.text
    saved = response.json()
    assert saved["review_row_id"] > 0
    assert all(saved[key] == value for key, value in malicious_review.items())
    path = "/orders/" + quote(payload, safe="")
    response = write_client.post(path + "/payments", json=payment(payment_type=payload))
    assert response.status_code == 201, response.text
    assert response.json()["payment_type"] == payload
    assert response.json()["payment_sequential"] == 1
    detail = write_client.get(path)
    assert detail.status_code == 200
    assert detail.json()["reviews"][0]["review_id"] == payload
    assert detail.json()["payments"][0]["payment_type"] == payload
    assert api_rows(api_db, "SELECT count(*) AS n FROM orders") == [{"n": 4}]
    unknown = "' OR '1'='1"
    before = business_state(api_db)
    assert write_client.post("/reviews", json=review(order_id=unknown)).status_code == 404
    assert write_client.post("/orders/" + quote(unknown, safe="") + "/payments",
                             json=payment()).status_code == 404
    assert business_state(api_db) == before


@pytest.mark.parametrize("url,body", [
    ("/reviews", review(review_score=True)),
    ("/reviews", review(review_score="4")),
    ("/reviews", review(review_score=4.0)),
    ("/orders/o1/payments", payment(payment_installments=True)),
    ("/orders/o1/payments", payment(payment_installments="1")),
    ("/orders/o1/payments", payment(payment_installments=1.0)),
    ("/reviews", review(review_id="r\x00")),
    ("/reviews", review(order_id="o1\x00")),
    ("/reviews", review(review_comment_title="title\x00")),
    ("/orders/o1/payments", payment(payment_type="voucher\x00")),
    ("/orders/o1%00/payments", payment()),
    ("/reviews", review(review_answer_timestamp="2018-01-10T12:00:00+08:00")),
    ("/orders/o1/payments", {"payment_type": "voucher", "payment_installments": 0}),
])
def test_additional_validation_preserves_existing_rows(write_client, api_db, url, body):
    before = api_state(api_db)
    response = write_client.post(url, json=body)
    assert response.status_code == 422, response.text
    assert isinstance(response.json()["detail"], list)
    assert api_state(api_db) == before


def test_identical_payments_append_and_null_review_fields_round_trip(write_client, api_db):
    before = api_rows(api_db, "SELECT payment_sequential,payment_value FROM order_payments ORDER BY 1")
    for sequence in (3, 4):
        response = write_client.post("/orders/o1/payments", json=payment())
        assert response.status_code == 201, response.text
        assert response.json() == {"order_id": "o1", "payment_sequential": sequence,
                                   **payment()}
    response = write_client.post("/reviews", json=review(review_comment_title="",
        review_comment_message="", review_answer_timestamp=None))
    assert response.status_code == 201
    assert response.json()["review_comment_title"] == ""
    assert response.json()["review_comment_message"] == ""
    assert response.json()["review_answer_timestamp"] is None
    rows = api_rows(api_db, "SELECT payment_sequential,payment_value FROM order_payments ORDER BY 1")
    assert rows == before + [{"payment_sequential": n, "payment_value": Decimal("2.50")} for n in (3, 4)]


def test_order_lock_wait_uses_fresh_snapshot_and_closes_connection(write_client, api_db):
    with closing(psycopg2.connect(dbname=api_db.info.dbname, connect_timeout=5,
                                  application_name="m6_external_lock")) as blocker:
        with blocker.cursor() as cur, ThreadPoolExecutor(max_workers=1) as pool:
            try:
                cur.execute("SELECT order_id FROM orders WHERE order_id=%s FOR UPDATE", ("o1",))
                blocker_pid = blocker.get_backend_pid()
                request = pool.submit(write_client.post, "/orders/o1/payments", json=payment())
                deadline = time.monotonic() + 10
                blocked = []
                while time.monotonic() < deadline:
                    # Refresh PostgreSQL's observer statistics snapshot each poll.
                    # The observation connection remains in one transaction.
                    with api_db.cursor() as observer:
                        observer.execute("SELECT pg_stat_clear_snapshot()")
                    blocked = api_rows(api_db, "SELECT pid FROM pg_stat_activity "
                        "WHERE datname=%s AND %s=ANY(pg_blocking_pids(pid))",
                        (api_db.info.dbname, blocker_pid))
                    if blocked or request.done():
                        break
                    time.sleep(0.02)
                assert blocked, "No actual API order-lock wait was observed"
                assert not request.done(), "API returned before the held order lock was released"
                cur.execute("INSERT INTO order_payments VALUES (%s,%s,%s,%s,%s)",
                            ("o1", 9, "voucher", 0, "1.00"))
                blocker.commit()
                response = request.result(timeout=10)
                assert response.status_code == 201, response.text
                assert response.json()["payment_sequential"] == 10
            finally:
                blocker.rollback()
    assert api_rows(api_db, "SELECT payment_sequential FROM order_payments ORDER BY 1") == [
        {"payment_sequential": n} for n in (1, 2, 9, 10)]
    with api_db.cursor() as observer:
        observer.execute("SELECT pg_stat_clear_snapshot()")
    assert api_rows(api_db, "SELECT count(*) AS n FROM pg_stat_activity WHERE datname=%s "
                    "AND application_name=%s", (api_db.info.dbname, os.environ["PGAPPNAME"])) == [{"n": 0}]


def test_mixed_concurrent_writers_remain_consistent(write_client, api_db):
    barrier = Barrier(8)

    def send(index):
        barrier.wait(timeout=10)
        if index < 4:
            return "payment", write_client.post("/orders/o1/payments", json=payment())
        return "review", write_client.post("/reviews", json=review())

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(send, range(8)))
    payments = [response for kind, response in results if kind == "payment"]
    reviews = [response for kind, response in results if kind == "review"]
    assert [r.status_code for r in payments] == [201] * 4
    assert sorted(r.json()["payment_sequential"] for r in payments) == [3, 4, 5, 6]
    assert sorted(r.status_code for r in reviews) == [201, 409, 409, 409]
    assert api_rows(api_db, "SELECT count(*) AS n FROM order_reviews WHERE review_id=%s", ("m6-new",)) == [{"n": 1}]
    detail = write_client.get("/orders/o1")
    assert detail.status_code == 200
    assert len(detail.json()["payments"]) == 6
    analytics = write_client.get("/analytics")
    assert analytics.status_code == 200
    assert Decimal(analytics.json()["headline"]["payment_value"]) == Decimal("51.00")
    assert analytics.json()["headline"]["order_count"] == 3


@pytest.fixture
def full_copy(m4_app, monkeypatch):
    """Clone the pristine source, then drop only the successfully created owned copy."""
    name = "olist_m6_full_" + uuid.uuid4().hex
    source = os.environ.get("OLIST_M6_FULL_SOURCE", "olist_m5_bench")
    created = False
    with closing(psycopg2.connect(dbname=os.environ.get("OLIST_TEST_ADMIN_DB", "postgres"),
                                  connect_timeout=5)) as admin:
        admin.autocommit = True
        try:
            with admin.cursor() as cur:
                cur.execute(sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(
                    sql.Identifier(name), sql.Identifier(source)))
            created = True
            monkeypatch.setenv("PGDATABASE", name)
            with closing(psycopg2.connect(dbname=name, connect_timeout=5)) as conn:
                conn.autocommit = True
                with TestClient(m4_app, raise_server_exceptions=False) as client:
                    yield conn, client
        finally:
            if created:
                with admin.cursor() as cur:
                    cur.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def test_full_snapshot_write_read_and_analytics(full_copy, tmp_path):
    conn, client = full_copy
    buyer = api_rows(conn, "SELECT customer_unique_id FROM v_m5_customer_value "
                     "ORDER BY payment_value DESC,customer_unique_id LIMIT 1")[0]["customer_unique_id"]
    order = api_rows(conn, "SELECT o.order_id,o.order_purchase_timestamp FROM orders o "
                     "JOIN customers c USING(customer_id) WHERE c.customer_unique_id=%s "
                     "ORDER BY o.order_id LIMIT 1", (buyer,))[0]
    order_id = order["order_id"]
    detail_response = client.get("/orders/" + order_id)
    analytics_response = client.get("/analytics", params={"top": 25})
    assert detail_response.status_code == analytics_response.status_code == 200
    before, analytics_before = detail_response.json(), analytics_response.json()
    review_id = "m6-full-" + uuid.uuid4().hex
    body = review(order_id=order_id, review_id=review_id)
    response = client.post("/reviews", json=body)
    assert response.status_code == 201, response.text
    saved_review = response.json()
    assert saved_review["review_row_id"] > 0
    response = client.post("/orders/" + order_id + "/payments", json=payment(payment_value="12.34"))
    assert response.status_code == 201, response.text
    saved_payment = response.json()
    assert response.json()["payment_sequential"] == max((p["payment_sequential"] for p in before["payments"]), default=0) + 1
    detail_response = client.get("/orders/" + order_id)
    analytics_response = client.get("/analytics", params={"top": 25})
    assert detail_response.status_code == analytics_response.status_code == 200
    after, analytics_after = detail_response.json(), analytics_response.json()
    assert after["order_status"] == before["order_status"]
    assert after["items"] == before["items"]
    assert after["payments"][:-1] == before["payments"]
    assert len(after["reviews"]) == len(before["reviews"]) + 1
    assert any(r["review_id"] == review_id for r in after["reviews"])
    assert analytics_after["headline"]["order_count"] == analytics_before["headline"]["order_count"] == 99441
    assert Decimal(analytics_after["headline"]["payment_value"]) == Decimal(analytics_before["headline"]["payment_value"]) + Decimal("12.34")
    for key in ("categories", "sellers", "delivery"):
        assert analytics_after[key] == analytics_before[key]
    old_buyers = {b["customer_unique_id"]: b for b in analytics_before["buyers"]}
    new_buyers = {b["customer_unique_id"]: b for b in analytics_after["buyers"]}
    assert old_buyers.keys() == new_buyers.keys()
    assert Decimal(new_buyers[buyer]["payment_value"]) == Decimal(old_buyers[buyer]["payment_value"]) + Decimal("12.34")
    assert api_rows(conn, "SELECT payment_value FROM v_m5_customer_value WHERE customer_unique_id=%s", (buyer,))[0]["payment_value"] == Decimal(new_buyers[buyer]["payment_value"])
    for key in old_buyers:
        if key != buyer:
            assert new_buyers[key] == old_buyers[key]
    month = order["order_purchase_timestamp"].date().replace(day=1).isoformat()
    for old, new in zip(analytics_before["monthly"], analytics_after["monthly"], strict=True):
        expected = dict(old)
        if old["month_start"] == month:
            expected["payment_value"] = str(Decimal(old["payment_value"]) + Decimal("12.34"))
        assert new == expected
    counts = {r["review_score"]: r["review_count"] for r in analytics_before["reviews"]}
    counts[4] += 1
    assert {r["review_score"]: r["review_count"] for r in analytics_after["reviews"]} == counts
    assert analytics_after["reviews"] == api_json(api_rows(conn, "SELECT review_score,review_count,review_pct "
                                                          "FROM v_m5_review_distribution ORDER BY review_score"))
    assert client.post("/reviews", json=body).status_code == 409
    assert client.post("/orders/" + order_id + "/payments", json=payment(payment_value="-0.01")).status_code == 422
    assert client.post("/reviews", json=review(order_id="m6-absent")).status_code == 404
    assert client.get("/orders/" + order_id).json() == after
    assert client.get("/analytics", params={"top": 25}).json() == analytics_after
    evidence = Path(os.environ.get("OLIST_M6_EVIDENCE_DIR", str(tmp_path)))
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "full-copy-http.json").write_text(json.dumps(dict(
        temporary_database=conn.info.dbname, order_id=order_id, buyer=buyer,
        before_detail=before, before_analytics=analytics_before,
        created_review=saved_review, created_payment=saved_payment,
        after_detail=after, after_analytics=analytics_after,
        rejected_requests={"duplicate_review": 409, "negative_payment": 422, "missing_order": 404}),
        indent=2) + "\n", encoding="utf-8")
