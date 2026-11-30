"""Compare a pristine import with its CSV source, including the multiplicity of duplicate rows."""
import argparse
import csv
import getpass
import os
import sys
from contextlib import closing
from pathlib import Path

import psycopg2
from psycopg2 import sql

from import_olist import columns, public
from olist_layout import STATUSES, TABLES, check_header


def compare(conn, directory):
    with (directory / TABLES["products"].filename).open(encoding="utf-8-sig", newline="") as file:
        categories = {row["product_category_name"] for row in csv.DictReader(file)} - {""}
    differences = {}
    conn.set_session(isolation_level="REPEATABLE READ")
    with conn, conn.cursor() as cur:
        cur.execute("SET LOCAL DateStyle TO 'ISO, YMD'")
        for name, table in TABLES.items():
            path = directory / table.filename
            check_header(path, table.csv_columns)
            fields = columns([f.target for f in table.fields])
            cur.execute(sql.SQL("CREATE TEMP TABLE m2_expected ON COMMIT DROP AS "
                                "SELECT {} FROM {} WITH NO DATA").format(fields, public(name)))
            query = sql.SQL("COPY pg_temp.m2_expected ({0}) FROM STDIN "
                            "WITH (FORMAT CSV, HEADER TRUE, NULL '', FORCE_NULL ({0}))").format(fields)
            with path.open(encoding="utf-8-sig", newline="") as file:
                cur.copy_expert(query.as_string(cur), file)
            if name == "category_translation":
                cur.execute("""
                    INSERT INTO pg_temp.m2_expected (product_category_name)
                    SELECT category FROM unnest(%s::text[]) AS t(category)
                    EXCEPT SELECT product_category_name FROM pg_temp.m2_expected
                """, (sorted(categories),))
            expected = sql.SQL("SELECT {} FROM pg_temp.m2_expected").format(fields)
            actual = sql.SQL("SELECT {} FROM {}").format(fields, public(name))
            diff = sql.SQL("SELECT count(*) FROM ({} EXCEPT ALL {}) AS remaining")
            cur.execute(diff.format(expected, actual))
            missing = cur.fetchone()[0]
            cur.execute(diff.format(actual, expected))
            extra = cur.fetchone()[0]
            print(f"{name:22s} missing={missing}  extra={extra}", flush=True)
            differences[name] = (missing, extra)
            cur.execute("DROP TABLE pg_temp.m2_expected")
        cur.execute("SELECT order_status FROM public.order_statuses")
        statuses = {r[0] for r in cur}
        differences["order_statuses"] = (len(STATUSES - statuses), len(statuses - STATUSES))
        print(f"{'order_statuses':22s} missing={len(STATUSES - statuses)}  extra={len(statuses - STATUSES)}")
    return differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default=os.getenv("PGDATABASE"))
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--prompt-password", action="store_true")
    args = parser.parse_args()
    if not args.database:
        parser.error("Set --database or PGDATABASE.")
    options = {"dbname": args.database, "connect_timeout": 10, "application_name": "olist_m2_verify"}
    if args.prompt_password:
        options["password"] = getpass.getpass("PostgreSQL password: ")
    with closing(psycopg2.connect(**options)) as conn:
        conn.set_client_encoding("UTF8")
        differences = compare(conn, args.data_dir)
    return int(any(missing or extra for missing, extra in differences.values()))


if __name__ == "__main__":
    sys.exit(main())
