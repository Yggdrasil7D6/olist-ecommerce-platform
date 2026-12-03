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
