"""Real PostgreSQL tests for the importer. Each test class owns a newly generated database."""
import csv
import getpass
import os
import sys
import tempfile
import unittest
import uuid
from pathlib import Path

import psycopg2
from psycopg2 import sql

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from import_olist import import_data
from olist_layout import TABLES

WHEN = "2018-01-01 12:34:56"
MESSAGE = 'Ótimo, "chegou"\r\nem São Paulo.'
FIXTURE = {
    "category_translation": [["livros", "books"]],
    "customers": [["c1", "buyer", "01001", "São Paulo", "SP"]],
    "sellers": [["s1", "01001", "São Paulo", "SP"]],
    "products": [["p1", "sem_traducao", "", "", "", "", "", "", ""]],
    "orders": [["o1", "c1", "delivered", WHEN, "", "", "", ""]],
    "order_items": [["o1", "1", "p1", "s1", WHEN, "10.25", "1.00"]],
    "order_payments": [["o1", "1", "voucher", "1", "0.00"]],
    "order_reviews": [["r1", "o1", "5", "", MESSAGE, WHEN, ""]],
    "geolocation": [["01001", "-23.55", "-46.63", "São Paulo", "SP"]] * 2,
}


def write_table(directory, name, rows):
    table = TABLES[name]
    with (directory / table.filename).open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, quoting=csv.QUOTE_ALL)
        writer.writerow(table.csv_columns)
        writer.writerows(rows)


@unittest.skipUnless(os.getenv("OLIST_TEST_ADMIN_DB"), "Set OLIST_TEST_ADMIN_DB to a maintenance database")
class ImportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.name = "olist_m2_test_" + uuid.uuid4().hex
        options = {"password": getpass.getpass("PostgreSQL password: ")} if os.getenv("OLIST_TEST_PROMPT") == "1" else {}
        cls.admin = psycopg2.connect(dbname=os.environ["OLIST_TEST_ADMIN_DB"], **options)
        cls.addClassCleanup(cls.admin.close)
        cls.admin.autocommit = True
        with cls.admin.cursor() as cur:
            cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(cls.name)))
        cls.addClassCleanup(cls.drop_own_database)
        cls.conn = psycopg2.connect(dbname=cls.name, **options)
        cls.addClassCleanup(cls.conn.close)
        cls.conn.set_client_encoding("UTF8")
        cls.conn.autocommit = True  # M1's DDL includes its own BEGIN and COMMIT.
        with cls.conn.cursor() as cur:
            cur.execute((ROOT / "db/schema.sql").read_text(encoding="utf-8"))
        cls.conn.autocommit = False

    @classmethod
    def drop_own_database(cls):
        with cls.admin.cursor() as cur:
            cur.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(cls.name)))

    def test_rollback_retry_and_preservation(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            for name, rows in FIXTURE.items():
                write_table(directory, name, rows)
            with self.assertRaisesRegex(ValueError, "Missing category translations"):
                import_data(self.conn, directory, False)
            for name, bad_rows, expected in (
                ("order_reviews", FIXTURE["order_reviews"] * 2, "duplicate key"),
                ("order_payments", [["no-order", "1", "voucher", "1", "0"]], "order_payments_order_id_fkey"),
                ("order_payments", [["o1", "1", "voucher", "1", "-1"]], "payment_value_check"),
                ("order_items", [["o1", "1", "p1", "s1", WHEN, "1.234", "0"]], "fraction of a cent"),
                ("geolocation", [["01001", "-23.55", "-46.63", "", "SP"]], "required field empty"),
            ):
                with self.subTest(table=name, error=expected):
                    write_table(directory, name, bad_rows)
                    with self.assertRaisesRegex(ValueError, expected):
                        import_data(self.conn, directory, True)
                    with self.conn, self.conn.cursor() as cur:
                        cur.execute("SELECT (SELECT count(*) FROM public.orders), "
                                    "(SELECT count(*) FROM public.category_translation)")
                        self.assertEqual(cur.fetchone(), (0, 0))
                    write_table(directory, name, FIXTURE[name])
            receipt = import_data(self.conn, directory, True)
            self.assertEqual(receipt["untranslated_category_product_counts"], {"sem_traducao": 1})
            self.assertEqual(list(receipt["foreign_key_orphan_rows"].values()), [0] * 8)
            with self.assertRaisesRegex(ValueError, "already contains data"):
                import_data(self.conn, directory, True)
            with self.conn, self.conn.cursor() as cur:
                cur.execute("SELECT review_comment_message, review_comment_title FROM public.order_reviews")
                self.assertEqual(cur.fetchone(), (MESSAGE, None))
                cur.execute("SELECT zip_code_prefix, count(*) FROM public.geolocation GROUP BY 1")
                self.assertEqual(cur.fetchone(), ("01001", 2))


if __name__ == "__main__":
    unittest.main()
