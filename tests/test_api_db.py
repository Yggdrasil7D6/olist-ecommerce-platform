"""M6 database integration tests; HTTP coverage awaits the real application.

Every case owns a fresh database. No test connects to olist_test as its target.
Connection errors and missing CREATEDB privileges fail rather than silently skip.
"""
import getpass
import os
import uuid
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

import psycopg2
import pytest
from psycopg2 import errors, sql

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = (ROOT / "db/schema.sql").read_text(encoding="utf-8")
TABLES = {
    "order_statuses", "category_translation", "customers", "sellers", "products",
    "orders", "order_items", "order_payments", "order_reviews", "geolocation",
}
STATUSES = {"created", "approved", "invoiced", "processing", "shipped",
            "delivered", "unavailable", "canceled"}


@pytest.fixture
def database_factory():
    """Create and remove only databases successfully created by this invocation."""
    options = dict(host=os.getenv("PGHOST", "/tmp"),
                   port=os.getenv("PGPORT", "5432"),
                   user=os.getenv("PGUSER", getpass.getuser()),
                   connect_timeout=5, application_name="olist_member6_tests")

    @contextmanager
    def create(initialize=True):
        name = "olist_m6_test_" + uuid.uuid4().hex
        admin = psycopg2.connect(dbname=os.getenv("OLIST_M6_ADMIN_DB", "postgres"), **options)
        admin.autocommit = True
        created = False
        conn = None
        try:
            with admin.cursor() as cur:
                cur.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0 ENCODING 'UTF8'")
                            .format(sql.Identifier(name)))
            created = True
            conn = psycopg2.connect(dbname=name, **options)
            conn.autocommit = True
            if initialize:
                with conn.cursor() as cur:
                    cur.execute(SCHEMA)  # The original file owns BEGIN and COMMIT.
            conn.autocommit = False
            yield conn
        finally:
            if conn is not None:
                conn.close()
            try:
                if created:
                    with admin.cursor() as cur:
                        cur.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
            finally:
                admin.close()

    return create


@pytest.fixture
def db(database_factory):
    with database_factory() as conn:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO customers VALUES (%s,%s,%s,%s,%s)",
                        ("c1", "buyer1", "01001", "Sao Paulo", "SP"))
            cur.execute("INSERT INTO sellers VALUES (%s,%s,%s,%s)",
                        ("s1", "01001", "Sao Paulo", "SP"))
            cur.execute("INSERT INTO category_translation VALUES (%s,%s)", ("livros", "books"))
            cur.execute("INSERT INTO products (product_id,product_category_name) VALUES (%s,%s)",
                        ("p1", "livros"))
            cur.executemany("INSERT INTO orders (order_id,customer_id,order_status,"
                            "order_purchase_timestamp) VALUES (%s,%s,%s,%s)",
                            [(order, "c1", "created", "2018-01-01") for order in ("o1", "o2")])
            cur.execute("INSERT INTO order_items VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        ("o1", 1, "p1", "s1", "2018-01-02", "10.00", "2.00"))
            cur.execute("INSERT INTO order_payments VALUES (%s,%s,%s,%s,%s)",
                        ("o1", 1, "voucher", 1, "5.00"))
            cur.execute("INSERT INTO order_reviews "
                        "(review_id,order_id,review_score,review_creation_date) VALUES (%s,%s,%s,%s)",
                        ("r1", "o1", 5, "2018-01-03"))
        conn.commit()
        try:
            yield conn
        finally:
            conn.rollback()


@contextmanager
def rejected(conn, exception, code, constraint):
    """Check the exact server rejection and recover the transaction with a savepoint."""
    with conn.cursor() as cur:
        cur.execute("SAVEPOINT expected_rejection")
        try:
            with pytest.raises(exception) as caught:
                yield cur
            assert caught.value.pgcode == code
            assert caught.value.diag.constraint_name == constraint
        finally:
            cur.execute("ROLLBACK TO SAVEPOINT expected_rejection")
            cur.execute("RELEASE SAVEPOINT expected_rejection")


@pytest.mark.parametrize("table,column,key_column,key,constraint", [
    ("products", "product_category_name", "product_id", "p1", "products_product_category_name_fkey"),
    ("orders", "customer_id", "order_id", "o1", "orders_customer_id_fkey"),
    ("orders", "order_status", "order_id", "o1", "orders_order_status_fkey"),
    ("order_items", "order_id", "order_id", "o1", "order_items_order_id_fkey"),
    ("order_items", "product_id", "order_id", "o1", "order_items_product_id_fkey"),
    ("order_items", "seller_id", "order_id", "o1", "order_items_seller_id_fkey"),
    ("order_payments", "order_id", "order_id", "o1", "order_payments_order_id_fkey"),
    ("order_reviews", "order_id", "order_id", "o1", "order_reviews_order_id_fkey"),
], ids=lambda value: str(value))
def test_foreign_keys(db, table, column, key_column, key, constraint):
    """All eight references reject a missing parent and preserve the original row."""
    query = sql.SQL("UPDATE public.{} SET {}=%s WHERE {}=%s").format(
        sql.Identifier(table), sql.Identifier(column), sql.Identifier(key_column))
    select = sql.SQL("SELECT {} FROM public.{} WHERE {}=%s").format(
        sql.Identifier(column), sql.Identifier(table), sql.Identifier(key_column))
    with db.cursor() as cur:
        cur.execute(select, (key,))
        before = cur.fetchall()
    assert len(before) == 1
    with rejected(db, errors.ForeignKeyViolation, "23503", constraint) as cur:
        cur.execute(query, ("missing-parent", key))
    with db.cursor() as cur:
        cur.execute(select, (key,))
        assert cur.fetchall() == before


def test_order_items_composite_primary_key(db):
    """Only the full key must be unique; either component can repeat separately."""
    with db.cursor() as cur:
        cur.executemany("INSERT INTO order_items VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        [("o1", 2, "p1", "s1", "2018-01-02", 10, 2),
                         ("o2", 1, "p1", "s1", "2018-01-02", 10, 2)])
    with rejected(db, errors.UniqueViolation, "23505", "order_items_pkey") as cur:
        cur.execute("INSERT INTO order_items VALUES (%s,%s,%s,%s,%s,%s,%s)",
                    ("o1", 1, "p1", "s1", "2018-01-02", 99, 0))
    with db.cursor() as cur:
        cur.execute("SELECT order_id,order_item_id,price FROM order_items ORDER BY 1,2")
        assert cur.fetchall() == [("o1", 1, Decimal("10.00")),
                                  ("o1", 2, Decimal("10.00")), ("o2", 1, Decimal("10.00"))]


@pytest.mark.parametrize("amount", [Decimal("-0.01"), Decimal("-1.00")])
@pytest.mark.parametrize("operation", ["insert", "update"])
def test_negative_payment_rejected(db, amount, operation):
    """Reject negative inserts/updates without rejecting a valid zero payment."""
    with rejected(db, errors.CheckViolation, "23514", "order_payments_payment_value_check") as cur:
        if operation == "insert":
            cur.execute("INSERT INTO order_payments VALUES (%s,%s,%s,%s,%s)",
                        ("o1", 2, "voucher", 1, amount))
        else:
            cur.execute("UPDATE order_payments SET payment_value=%s WHERE order_id=%s",
                        (amount, "o1"))
    with db.cursor() as cur:
        cur.execute("INSERT INTO order_payments VALUES (%s,%s,%s,%s,%s)",
                    ("o1", 2, "voucher", 1, Decimal("0.00")))
        cur.execute("SELECT payment_sequential,payment_value FROM order_payments ORDER BY 1")
        assert cur.fetchall() == [(1, Decimal("5.00")), (2, Decimal("0.00"))]


def test_duplicate_review_rejected(db):
    """Enforce the schema's pair rule, including the two valid boundary cases."""
    insert = ("INSERT INTO order_reviews (review_id,order_id,review_score,review_creation_date) "
              "VALUES (%s,%s,%s,%s)")
    with rejected(db, errors.UniqueViolation, "23505", "uq_review_order") as cur:
        cur.execute(insert, ("r1", "o1", 4, "2018-01-03"))
    with db.cursor() as cur:
        cur.executemany(insert, [("r1", "o2", 4, "2018-01-03"),
                                 ("r2", "o1", 3, "2018-01-03")])
        cur.execute("SELECT review_id,order_id,review_score FROM order_reviews ORDER BY 1,2")
        assert cur.fetchall() == [("r1", "o1", 5), ("r1", "o2", 4), ("r2", "o1", 3)]


def test_transaction_rollback_preserves_data(db):
    """A late payment failure rolls back the earlier valid order insert as well."""
    with pytest.raises(errors.CheckViolation) as caught:
        with db:
            with db.cursor() as cur:
                cur.execute("INSERT INTO orders (order_id,customer_id,order_status,"
                            "order_purchase_timestamp) VALUES (%s,%s,%s,%s)",
                            ("rollback-order", "c1", "created", "2018-01-01"))
                cur.execute("INSERT INTO order_payments VALUES (%s,%s,%s,%s,%s)",
                            ("rollback-order", 1, "voucher", 1, "-1.00"))
    assert caught.value.pgcode == "23514"
    assert caught.value.diag.constraint_name == "order_payments_payment_value_check"
    with db.cursor() as cur:
        cur.execute("SELECT order_id FROM orders ORDER BY order_id")
        assert cur.fetchall() == [("o1",), ("o2",)]
        cur.execute("SELECT order_id,payment_value FROM order_payments")
        assert cur.fetchall() == [("o1", Decimal("5.00"))]


def test_parameterized_sql_treats_payload_as_data(db):
    """Driver-level binding evidence only; this is not an HTTP security test."""
    payloads = ["' OR '1'='1", "o1'; DROP TABLE orders; --", "o1' UNION SELECT NULL --"]
    with db.cursor() as cur:
        for payload in payloads:
            cur.execute("SELECT order_id FROM orders WHERE order_id=%s", (payload,))
            assert cur.fetchall() == []
        cur.execute("SELECT order_id FROM orders WHERE order_id=%s", ("o1",))
        assert cur.fetchall() == [("o1",)]
        cur.execute("SELECT count(*) FROM orders")
        assert cur.fetchone() == (2,)


def schema_snapshot(conn):
    """Capture stable catalog definitions without database-specific OIDs."""
    queries = [
        "SELECT table_name,column_name,data_type,is_nullable,column_default,is_identity,"
        "character_maximum_length,numeric_precision,numeric_precision_radix,numeric_scale,"
        "datetime_precision,udt_schema,udt_name,identity_generation,is_generated,"
        "generation_expression,collation_name "
        "FROM information_schema.columns WHERE table_schema='public' ORDER BY 1,ordinal_position",
        "SELECT conrelid::regclass::text,conname,contype,pg_get_constraintdef(oid) "
        "FROM pg_constraint WHERE connamespace='public'::regnamespace ORDER BY 1,2",
        "SELECT tablename,indexname,indexdef FROM pg_indexes WHERE schemaname='public' ORDER BY 1,2",
    ]
    with conn.cursor() as cur:
        result = []
        for query in queries:
            cur.execute(query)
            result.append(cur.fetchall())
        return result


def test_empty_database_rebuild(database_factory):
    """Apply the original DDL independently to two empty databases and compare."""
    snapshots = []
    for _ in range(2):
        with database_factory(initialize=False) as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")
                assert cur.fetchall() == []
                cur.execute(SCHEMA)
                cur.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'")
                assert {row[0] for row in cur.fetchall()} == TABLES
                cur.execute("SELECT order_status FROM order_statuses")
                assert {row[0] for row in cur.fetchall()} == STATUSES
                for table in sorted(TABLES - {"order_statuses"}):
                    cur.execute(sql.SQL("SELECT count(*) FROM public.{}").format(sql.Identifier(table)))
                    assert cur.fetchone() == (0,)
            snapshot = schema_snapshot(conn)
            columns = {(row[0], row[1]): row for row in snapshot[0]}
            for table, column in [("customers", "customer_state"),
                                  ("sellers", "seller_state"),
                                  ("geolocation", "geolocation_state")]:
                assert columns[table, column][6] == 2
            for table, column in [("order_items", "price"),
                                  ("order_items", "freight_value"),
                                  ("order_payments", "payment_value")]:
                assert columns[table, column][7:10] == (12, 10, 2)
            assert columns["orders", "order_purchase_timestamp"][10] == 6
            for table, column in [("order_reviews", "review_row_id"),
                                  ("geolocation", "geolocation_id")]:
                assert columns[table, column][5] == "YES"
                assert columns[table, column][13] == "ALWAYS"
            assert sum(row[2] == "f" for row in snapshot[1]) == 8
            assert sum(row[2] == "p" for row in snapshot[1]) == 10
            assert len(snapshot[2]) == 18
            snapshots.append(snapshot)
    assert snapshots[0] == snapshots[1]


def test_original_schema_checks(database_factory):
    """Execute M1's unchanged constraint checks and verify their final rollback."""
    with database_factory() as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute((ROOT / "db/schema_tests.sql").read_text(encoding="utf-8"))
            assert sum("NOTICE:  PASS " in notice for notice in conn.notices) == 7
            for table in sorted(TABLES - {"order_statuses"}):
                cur.execute(sql.SQL("SELECT count(*) FROM public.{}").format(sql.Identifier(table)))
                assert cur.fetchone() == (0,)
            cur.execute("SELECT count(*) FROM order_statuses")
            assert cur.fetchone() == (8,)


# Stage 2: real M4 application + real disposable PostgreSQL databases.
# Environment overrides select the DB; no cursor, SQL result or route is mocked.
@pytest.fixture(scope="session")
def m4_app():
    import importlib
    import sys

    source = Path(os.environ.get("OLIST_M4_ROOT", str(ROOT))).resolve()
    if not (source / "backend/main.py").is_file():
        if "OLIST_M4_ROOT" in os.environ:
            pytest.fail("OLIST_M4_ROOT does not contain backend/main.py")
        pytest.skip("M4 backend is not merged; set OLIST_M4_ROOT to its reviewed checkout")
    sys.path.insert(0, str(source))
    try:
        module = importlib.import_module("backend.main")
        assert Path(module.__file__).resolve() == source / "backend/main.py"
        yield module.app
    finally:
        sys.path.remove(str(source))


@pytest.fixture
def api_db(db, monkeypatch):
    """Seed edge cases without ever using the M5 full-data snapshot."""
    db.autocommit = True
    with db.cursor() as cur:
        cur.execute((ROOT / "db/analytics_views.sql").read_text(encoding="utf-8"))
    db.autocommit = False
    with db.cursor() as cur:
        cur.execute("INSERT INTO customers VALUES (%s,%s,%s,%s,%s)",
                    ("c2", "buyer1", "01001", "Sao Paulo", "SP"))
        cur.execute("UPDATE orders SET customer_id=%s WHERE order_id=%s", ("c2", "o2"))
        cur.execute("INSERT INTO customers VALUES (%s,%s,%s,%s,%s)",
                    ("c3", "buyer2", "01001", "Other City", "SP"))
        cur.execute("INSERT INTO orders (order_id,customer_id,order_status,order_purchase_timestamp) "
                    "VALUES (%s,%s,%s,%s)", ("o3", "c3", "created", "2018-03-01"))
        cur.execute("UPDATE orders SET order_status=%s,order_approved_at=%s,"
                    "order_delivered_carrier_date=%s,order_delivered_customer_date=%s,"
                    "order_estimated_delivery_date=%s WHERE order_id=%s",
                    ("delivered", "2018-01-02", "2018-01-03", "2018-01-05", "2018-01-06", "o1"))
        cur.execute("INSERT INTO category_translation VALUES (%s,%s)", ("sem_traducao", None))
        cur.executemany("INSERT INTO products (product_id,product_category_name) VALUES (%s,%s)",
                        [("p2", "livros"), ("p3", None), ("p4", "sem_traducao")])
        cur.executemany("INSERT INTO order_items VALUES (%s,%s,%s,%s,%s,%s,%s)",
                        [("o1", 2, "p1", "s1", "2018-01-02", "8.00", "1.00"),
                         ("o1", 3, "p4", "s1", "2018-01-02", "20.00", "0.00"),
                         ("o3", 1, "p3", "s1", "2018-03-02", "0.00", "0.00")])
        cur.execute("INSERT INTO order_payments VALUES (%s,%s,%s,%s,%s)",
                    ("o1", 2, "credit_card", 2, "36.00"))
        cur.execute("INSERT INTO order_reviews "
                    "(review_id,order_id,review_score,review_creation_date,review_comment_message) "
                    "VALUES (%s,%s,%s,%s,%s)", ("r2", "o1", 3, "2018-01-04", "O'Brien: good"))
    db.commit()
    # These changes affect environment configuration only, not DB implementations.
    monkeypatch.setenv("PGDATABASE", db.info.dbname)
    monkeypatch.setenv("PGHOST", db.info.host)
    monkeypatch.setenv("PGPORT", str(db.info.port))
    monkeypatch.setenv("PGUSER", db.info.user)
    yield db


def api_rows(conn, statement, args=None):
    from psycopg2.extras import RealDictCursor

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(statement, args)
        return [dict(row) for row in cur.fetchall()]


def api_json(value):
    """Normalize DB values to the documented JSON date and decimal formats."""
    from datetime import date, datetime

    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, list):
        return [api_json(item) for item in value]
    if isinstance(value, dict):
        return {key: api_json(item) for key, item in value.items()}
    return value


def api_state(conn):
    """Compare every seeded row and sequence, not only row counts."""
    state = {}
    for table in sorted(TABLES):
        rows = api_rows(conn, sql.SQL("SELECT * FROM public.{}").format(sql.Identifier(table)))
        state[table] = sorted(rows, key=repr)
    state["sequences"] = api_rows(conn, "SELECT sequencename,last_value FROM pg_sequences "
                                  "WHERE schemaname='public' ORDER BY sequencename")
    return state


@pytest.fixture
def api_client(api_db, m4_app):
    from fastapi.testclient import TestClient

    before = api_state(api_db)
    try:
        with TestClient(m4_app, raise_server_exceptions=False) as client:
            yield client
    finally:
        api_db.rollback()
        assert api_state(api_db) == before, "Read API changed rows or sequences"


class TestM4ReadAPI:
    """Read-only HTTP contract and security checks for the actual M4 app."""

    def test_health_and_openapi(self, api_client):
        response = api_client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        response = api_client.get("/openapi.json")
        assert response.status_code == 200
        paths = response.json()["paths"]
        # The integrated contract adds two POST routes; preserve all read-route checks.
        write_paths = {"/reviews", "/orders/{order_id}/payments"}
        assert set(paths) == {"/health", "/products", "/products/categories", "/orders",
                              "/orders/{order_id}", "/analytics"} | write_paths
        assert all(set(paths[path]) == {"post"} for path in write_paths)
        paths = {path: methods for path, methods in paths.items() if path not in write_paths}
        assert set(paths) == {"/health", "/products", "/products/categories", "/orders",
                              "/orders/{order_id}", "/analytics"}
        assert all(set(route) == {"get"} for route in paths.values())
        assert "sort" not in {p["name"] for p in paths["/products"]["get"]["parameters"]}

    @pytest.mark.parametrize("params,expected", [
        ({}, ["p1", "p2", "p3", "p4"]),
        ({"category": "livros"}, ["p1", "p2"]),
        ({"category": ""}, ["p3"]),
        ({"category": "missing"}, []),
        ({"keyword": " BOOK "}, ["p1", "p2"]),
        ({"keyword": "P4"}, ["p4"]),
        ({"keyword": "%"}, []),
        ({"min_price": "8.00", "max_price": "8.00"}, ["p1"]),
        ({"min_price": "0", "max_price": "0"}, ["p3"]),
        ({"category": "livros", "keyword": "books", "max_price": "10"}, ["p1"]),
    ])
    def test_product_filters(self, api_client, params, expected):
        response = api_client.get("/products", params=params)
        assert response.status_code == 200, response.text
        body = response.json()
        assert [p["product_id"] for p in body["products"]] == expected
        prices = {"p1": "8.00", "p2": None, "p3": "0.00", "p4": "20.00"}
        assert all(p["historical_min_price"] == prices[p["product_id"]] for p in body["products"])
        assert (body["limit"], body["offset"], body["has_more"]) == (20, 0, False)

    def test_categories(self, api_client, api_db):
        response = api_client.get("/products/categories")
        assert response.status_code == 200
        expected = api_rows(api_db, """
            SELECT DISTINCT p.product_category_name,
              replace(coalesce(t.product_category_name_english,p.product_category_name,'Uncategorized'),
                      '_',' ') AS category_label
            FROM products p LEFT JOIN category_translation t USING(product_category_name)
            ORDER BY category_label,product_category_name NULLS LAST
        """)
        assert response.json() == expected
        assert len(expected) == 3

    @pytest.mark.parametrize("limit,offset,expected,has_more", [
        (1, 0, ["p1"], True), (2, 2, ["p3", "p4"], False),
        (100, 0, ["p1", "p2", "p3", "p4"], False), (1, 2147483647, [], False),
    ])
    def test_product_pagination(self, api_client, limit, offset, expected, has_more):
        response = api_client.get("/products", params={"limit": limit, "offset": offset})
        assert response.status_code == 200
        body = response.json()
        assert [p["product_id"] for p in body["products"]] == expected
        assert (body["limit"], body["offset"], body["has_more"]) == (limit, offset, has_more)

    @pytest.mark.parametrize("path,params", [
        ("/products", {"limit": 0}), ("/products", {"limit": 101}),
        ("/products", {"offset": -1}), ("/products", {"offset": 2147483648}),
        ("/products", {"limit": "abc"}), ("/products", {"min_price": "-0.01"}),
        ("/products", {"min_price": "1.001"}), ("/products", {"min_price": "NaN"}),
        ("/products", {"min_price": "Infinity"}),
        ("/products", {"min_price": "10", "max_price": "9"}),
        ("/products", {"keyword": "x" * 129}), ("/products", {"category": "x" * 129}),
        ("/orders", {}), ("/orders", {"customer_unique_id": "   "}),
        ("/orders", {"customer_unique_id": "x" * 129}),
        ("/orders", {"customer_unique_id": "buyer1", "limit": 101}),
        ("/orders", {"customer_unique_id": "buyer1", "offset": -1}),
        ("/orders/" + "x" * 129, {}),
        ("/analytics", {"top": 0}), ("/analytics", {"top": 26}),
        ("/analytics", {"top": "1;DROP TABLE orders"}),
    ])
    def test_invalid_parameters(self, api_client, path, params):
        response = api_client.get(path, params=params)
        assert response.status_code == 422, response.text
        assert "detail" in response.json()
        assert "Traceback" not in response.text

    def test_customer_order_history(self, api_client, api_db):
        expected = api_json(api_rows(api_db, """
            SELECT o.order_id,o.order_status,o.order_purchase_timestamp
            FROM orders o JOIN customers c USING(customer_id)
            WHERE c.customer_unique_id=%s ORDER BY o.order_purchase_timestamp DESC,o.order_id
        """, ("buyer1",)))
        assert len(expected) == 2
        response = api_client.get("/orders", params={"customer_unique_id": " buyer1 ", "limit": 1})
        assert response.status_code == 200
        assert response.json() == {"orders": expected[:1], "limit": 1, "offset": 0, "has_more": True}
        response = api_client.get("/orders", params={"customer_unique_id": "buyer1", "limit": 1, "offset": 1})
        assert response.status_code == 200
        assert response.json() == {"orders": expected[1:], "limit": 1, "offset": 1, "has_more": False}

    def test_missing_buyer_and_order(self, api_client):
        response = api_client.get("/orders", params={"customer_unique_id": "missing"})
        assert response.status_code == 200
        assert response.json() == {"orders": [], "limit": 20, "offset": 0, "has_more": False}
        response = api_client.get("/orders/missing")
        assert response.status_code == 404
        assert response.json() == {"detail": "Order not found."}

    @pytest.mark.parametrize("order_id", ["o1", "o2", "o3"])
    def test_order_details(self, api_client, api_db, order_id):
        response = api_client.get("/orders/" + order_id)
        assert response.status_code == 200, response.text
        body = response.json()
        expected = api_rows(api_db, """
            SELECT o.*,c.customer_unique_id,c.customer_city,c.customer_state
            FROM orders o JOIN customers c USING(customer_id) WHERE order_id=%s
        """, (order_id,))[0]
        expected.pop("customer_id")
        expected["items"] = api_rows(api_db, """
            SELECT i.order_item_id,i.product_id,i.seller_id,i.shipping_limit_date,i.price,i.freight_value,
                   coalesce(t.product_category_name_english,p.product_category_name,'Uncategorized') AS category_label
            FROM order_items i JOIN products p USING(product_id)
            LEFT JOIN category_translation t USING(product_category_name)
            WHERE i.order_id=%s ORDER BY i.order_item_id
        """, (order_id,))
        expected["payments"] = api_rows(api_db, "SELECT payment_sequential,payment_type,payment_installments,"
                                       "payment_value FROM order_payments WHERE order_id=%s ORDER BY payment_sequential",
                                       (order_id,))
        expected["reviews"] = api_rows(api_db, "SELECT review_id,review_score,review_comment_title,"
                                      "review_comment_message,review_creation_date,review_answer_timestamp "
                                      "FROM order_reviews WHERE order_id=%s ORDER BY review_creation_date,review_row_id",
                                      (order_id,))
        assert body == api_json(expected)
        if order_id == "o1":
            assert (len(body["items"]), len(body["payments"]), len(body["reviews"])) == (3, 2, 2)
            assert sum(Decimal(p["payment_value"]) for p in body["payments"]) == Decimal("41.00")
        if order_id == "o2":
            assert body["items"] == body["payments"] == body["reviews"] == []

    @pytest.mark.parametrize("top", [1, 25])
    def test_analytics_matches_views(self, api_client, api_db, top):
        response = api_client.get("/analytics", params={"top": top})
        assert response.status_code == 200, response.text
        body = response.json()
        # Independent projections from the documented M5 view contract, not M4 query constants.
        queries = {
            "categories": "SELECT sales_rank,category_key,category_label,order_count,merchandise_value "
                          "FROM v_m5_category_sales ORDER BY sales_rank,category_key NULLS LAST LIMIT %s",
            "sellers": "SELECT sales_rank,seller_id,seller_city,seller_state,order_count,merchandise_value "
                       "FROM v_m5_seller_sales ORDER BY sales_rank,seller_id LIMIT %s",
            "buyers": "SELECT customer_unique_id,order_count,payment_value FROM v_m5_customer_value "
                      "ORDER BY payment_value DESC,customer_unique_id LIMIT %s",
            "monthly": "SELECT month_start,is_boundary_month,order_count,order_item_total,payment_value "
                       "FROM v_m5_monthly_trends ORDER BY month_start",
            "delivery": "SELECT metric_name,metric_unit,delivered_order_count,valid_count,missing_count,"
                        "negative_count,excluded_count,mean_duration,on_time_count,on_time_rate_pct "
                        "FROM v_m5_delivery_performance ORDER BY metric_name",
            "reviews": "SELECT review_score,review_count,review_pct FROM v_m5_review_distribution ORDER BY review_score",
            "reviews_by_delivery": "SELECT delivery_group,review_count,avg_review_score "
                                   "FROM v_m5_reviews_by_delivery ORDER BY delivery_group",
        }
        expected = {name: api_rows(api_db, query, (top,) if name in {"categories", "sellers", "buyers"} else None)
                    for name, query in queries.items()}
        headline = api_rows(api_db, "SELECT count(*) AS order_count,"
                            "(SELECT sum(payment_value) FROM order_payments) AS payment_value FROM orders")[0]
        assert headline == {"order_count": 3, "payment_value": Decimal("41.00")}
        expected["headline"] = headline
        assert body == api_json(expected)

    @pytest.mark.parametrize("payload", ["' OR '1'='1", "x'; DROP TABLE orders; --", "x' UNION SELECT NULL --"])
    def test_injection_payloads(self, api_client, payload):
        from urllib.parse import quote

        for field in ("category", "keyword"):
            response = api_client.get("/products", params={field: payload})
            assert response.status_code == 200
            assert response.json()["products"] == []
        response = api_client.get("/orders", params={"customer_unique_id": payload})
        assert response.status_code == 200
        assert response.json()["orders"] == []
        response = api_client.get("/orders/" + quote(payload, safe=""))
        assert response.status_code == 404
        assert response.json() == {"detail": "Order not found."}

    def test_database_connection_failure(self, api_client, monkeypatch):
        monkeypatch.setenv("PGDATABASE", "olist_m6_absent_" + uuid.uuid4().hex)
        for path, params in [("/products", {}), ("/products/categories", {}),
                             ("/orders", {"customer_unique_id": "buyer1"}),
                             ("/orders/o1", {}), ("/analytics", {})]:
            response = api_client.get(path, params=params)
            assert response.status_code == 503
            assert response.json() == {"detail": "The database is temporarily unavailable."}
            assert "psycopg2" not in response.text

    def test_missing_analytics_view(self, api_client, api_db):
        # Only this test's disposable database is changed; restore before fixture checks.
        with api_db.cursor() as cur:
            cur.execute("ALTER VIEW v_m5_category_sales RENAME TO m6_hidden_category_sales")
        api_db.commit()
        try:
            response = api_client.get("/analytics")
            assert response.status_code == 503
            assert response.json() == {"detail": "Set up the analytics views with db/analytics_views.sql."}
        finally:
            with api_db.cursor() as cur:
                cur.execute("ALTER VIEW m6_hidden_category_sales RENAME TO v_m5_category_sales")
            api_db.commit()

    def test_read_cursor_enforces_readonly(self, api_client, api_db):
        from backend.database import read_cursor

        with read_cursor() as cur:
            cur.execute("SHOW transaction_read_only")
            assert cur.fetchone()["transaction_read_only"] == "on"
            cur.execute("SHOW transaction_isolation")
            assert cur.fetchone()["transaction_isolation"] == "repeatable read"
        with pytest.raises(errors.ReadOnlySqlTransaction):
            with read_cursor() as cur:
                cur.execute("UPDATE orders SET order_status=%s WHERE order_id=%s", ("canceled", "o1"))
        assert api_rows(api_db, "SELECT order_status FROM orders WHERE order_id='o1'") == [{"order_status": "delivered"}]

    @pytest.mark.parametrize("path", ["/products", "/orders/o1", "/analytics"])
    def test_unsupported_write_methods(self, api_client, path):
        response = api_client.post(path, json={"payment_value": "-1"})
        assert response.status_code == 405

    @pytest.mark.parametrize("path,params", [
        ("/products", {"keyword": "\x00"}),
        ("/products", {"category": "\x00"}),
        ("/orders", {"customer_unique_id": "\x00"}),
    ])
    def test_nul_input_rejected(self, api_client, path, params):
        """Safety requirement: invalid PostgreSQL text must produce a client error."""
        response = api_client.get(path, params=params)
        assert response.status_code == 422, response.text

    def test_order_id_nul_input_rejected(self, api_client):
        """Reject a NUL-bearing path ID before PostgreSQL value adaptation."""
        response = api_client.get("/orders/o1%00")
        assert response.status_code == 422, response.text
        assert any(error["loc"] == ["path", "order_id"]
                   and error["type"] == "string_pattern_mismatch"
                   for error in response.json()["detail"])
