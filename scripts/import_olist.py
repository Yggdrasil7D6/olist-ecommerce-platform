"""Import the nine Olist CSVs into empty tables created by db/schema.sql."""
import argparse
import getpass
import json
import os
import sys
from contextlib import closing
from pathlib import Path

import psycopg2
from psycopg2 import sql

from olist_layout import TABLES, check_header


def columns(names):
    return sql.SQL(", ").join(map(sql.Identifier, names))


def public(table):
    return sql.Identifier("public", table)


def scalar(cur, query):
    cur.execute(query)
    return cur.fetchone()[0]


def load_one(cur, table, path, keep_untranslated):
    """Stage original fields as text. csv_record numbers logical records, including multiline reviews."""
    names = [field.target for field in table.fields]
    definitions = sql.SQL(", ").join(sql.SQL("{} text").format(sql.Identifier(n)) for n in names)
    cur.execute(sql.SQL("CREATE TEMP TABLE m2_incoming "
                        "(csv_record bigint GENERATED ALWAYS AS IDENTITY, {}) ON COMMIT DROP")
                .format(definitions))
    copy = sql.SQL("COPY pg_temp.m2_incoming ({0}) FROM STDIN "
                   "WITH (FORMAT CSV, HEADER TRUE, NULL '', FORCE_NULL ({0}))").format(columns(names))
    with path.open(encoding="utf-8-sig", newline="") as file:
        cur.copy_expert(copy.as_string(cur), file)
    input_count = scalar(cur, "SELECT count(*) FROM pg_temp.m2_incoming")
    # Report the source record before a failed promotion rolls the transaction back.
    checks = [sql.SQL("{} IS NULL").format(sql.Identifier(f.target)) for f in table.fields if f.required]
    cur.execute(sql.SQL("SELECT csv_record FROM pg_temp.m2_incoming WHERE {} ORDER BY csv_record LIMIT 1")
                .format(sql.SQL(" OR ").join(checks)))
    bad = cur.fetchone()
    if bad:
        raise ValueError(f"{path.name}: required field empty in data record {bad[0]}.")
    key = [f.target for f in sorted(table.fields, key=lambda x: x.key_position) if f.key_position]
    if key:
        cur.execute(sql.SQL("SELECT {0}, min(csv_record), max(csv_record) FROM pg_temp.m2_incoming "
                            "GROUP BY {0} HAVING count(*) > 1 LIMIT 1").format(columns(key)))
        bad = cur.fetchone()
        if bad:
            raise ValueError(f"{path.name}: duplicate key {bad[:-2]} in data records {bad[-2]} and {bad[-1]}.")
    missing = {}
    if table.name == "products":
        cur.execute("""
            SELECT s.product_category_name, count(*) FROM pg_temp.m2_incoming AS s
            LEFT JOIN public.category_translation AS t USING (product_category_name)
            WHERE s.product_category_name IS NOT NULL AND t.product_category_name IS NULL
            GROUP BY s.product_category_name ORDER BY s.product_category_name
        """)
        missing = dict(cur.fetchall())
        if missing and not keep_untranslated:
            raise ValueError(f"Missing category translations (category: product count): {missing}. "
                             "Use --keep-untranslated to retain these names with NULL English labels.")
        cur.executemany("INSERT INTO public.category_translation "
                        "(product_category_name, product_category_name_english) VALUES (%s, NULL)",
                        [(name,) for name in missing])
    values = []
    for field in table.fields:
        column = sql.Identifier(field.target)
        if field.pg_type.startswith("numeric"):
            # Reject fractions of a cent before the numeric(12,2) column could round them.
            cur.execute(sql.SQL("SELECT csv_record FROM pg_temp.m2_incoming "
                                "WHERE {0}::numeric <> trunc({0}::numeric, 2) LIMIT 1").format(column))
            bad = cur.fetchone()
            if bad:
                raise ValueError(f"{path.name}: fraction of a cent in {field.source}, data record {bad[0]}.")
            expression = sql.SQL("{}::numeric").format(column)
        elif field.pg_type in ("integer", "smallint", "double precision", "timestamp"):
            expression = sql.SQL("{}::{}").format(column, sql.SQL(field.pg_type))
        else:
            # Assign text directly so PostgreSQL checks varchar length on insertion.
            expression = column
        values.append(expression)
    cur.execute(sql.SQL("INSERT INTO {} ({}) SELECT {} FROM pg_temp.m2_incoming")
                .format(public(table.name), columns(names), sql.SQL(", ").join(values)))
    if cur.rowcount != input_count:
        raise ValueError(f"{path.name}: staged {input_count} records but inserted {cur.rowcount}.")
    cur.execute("DROP TABLE pg_temp.m2_incoming")
    return input_count, missing


def import_data(conn, directory, keep_untranslated):
    for table in TABLES.values():
        check_header(directory / table.filename, table.csv_columns)
    counts, additions, fk_checks = {}, {}, {}
    with conn, conn.cursor() as cur:
        cur.execute("SET LOCAL DateStyle TO 'ISO, YMD'")
        cur.execute("SET LOCAL search_path TO pg_catalog, pg_temp, public")
        # Competing imports and application writes must see the same empty starting state.
        targets = [public(t) for t in [*TABLES, "order_statuses"]]
        cur.execute(sql.SQL("LOCK TABLE {} IN SHARE ROW EXCLUSIVE MODE").format(sql.SQL(", ").join(targets)))
        for name in TABLES:
            if scalar(cur, sql.SQL("SELECT EXISTS(SELECT 1 FROM {})").format(public(name))):
                raise ValueError(f"public.{name} already contains data. Choose a fresh database.")
        for name, table in TABLES.items():
            try:
                count, missing = load_one(cur, table, directory / table.filename, keep_untranslated)
            except psycopg2.Error as exc:
                raise ValueError(f"{table.filename}: {exc.pgerror or exc}") from exc
            counts[name] = count
            additions.update(missing)
            print(f"Staged and inserted {count:>9,}  {name}", flush=True)
        stored = {name: scalar(cur, sql.SQL("SELECT count(*) FROM {}").format(public(name))) for name in TABLES}
        for name, count in counts.items():
            expected = count + (len(additions) if name == "category_translation" else 0)
            if stored[name] != expected:
                raise ValueError(f"{name}: expected {expected} rows, found {stored[name]}.")
        stored["order_statuses"] = scalar(cur, "SELECT count(*) FROM public.order_statuses")
        for name, table in TABLES.items():
            for field in table.fields:
                if not field.reference:
                    continue
                parent, key = field.reference.split(".")
                label = f"{name}.{field.target} -> {field.reference}"
                query = sql.SQL("SELECT count(*) FROM {0} c LEFT JOIN {1} p ON c.{2}=p.{3} "
                                "WHERE c.{2} IS NOT NULL AND p.{3} IS NULL")
                fk_checks[label] = scalar(cur, query.format(public(name), public(parent),
                                                            sql.Identifier(field.target), sql.Identifier(key)))
                if fk_checks[label]:
                    raise ValueError(f"{label}: {fk_checks[label]} unmatched references.")
        version = scalar(cur, "SHOW server_version")
    return dict(postgresql=version, source_rows=counts, database_rows=stored,
                untranslated_category_product_counts=additions, foreign_key_orphan_rows=fk_checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True, help="Directory containing the 9 CSV files")
    parser.add_argument("--database", default=os.getenv("PGDATABASE"), help="Database name (or set PGDATABASE)")
    parser.add_argument("--prompt-password", action="store_true", help="Prompt for the PostgreSQL password")
    parser.add_argument("--keep-untranslated", action="store_true",
                        help="Add reference rows for missing category names, leaving English NULL")
    parser.add_argument("--receipt", type=Path, help="Write source/target counts and FK results as JSON after commit")
    args = parser.parse_args()
    if not args.database:
        parser.error("Set --database or PGDATABASE.")
    options = {"dbname": args.database, "application_name": "olist_m2_import", "connect_timeout": 10}
    if args.prompt_password:
        options["password"] = getpass.getpass("PostgreSQL password: ")
    try:
        with closing(psycopg2.connect(**options)) as conn:
            conn.set_client_encoding("UTF8")
            receipt = import_data(conn, args.data_dir, args.keep_untranslated)
    except (OSError, ValueError, psycopg2.Error) as exc:
        print(f"Import stopped before commit: {exc}", file=sys.stderr)
        return 1
    print(f"COMMIT. {sum(receipt['source_rows'].values()):,} CSV records. "
          f"{len(receipt['foreign_key_orphan_rows'])} FK checks passed.")
    print("Additional category rows with NULL English labels:",
          receipt["untranslated_category_product_counts"])
    if args.receipt:
        try:
            args.receipt.parent.mkdir(parents=True, exist_ok=True)
            args.receipt.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"Database committed. Receipt could not be saved: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
