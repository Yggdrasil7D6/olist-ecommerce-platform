"""Profile Olist CSV records and optionally export a repeatable order-linked sample."""
import argparse
import csv
import os
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

import pandas as pd

from olist_layout import DICTIONARY, STATUSES, TABLES, check_header


def read_data(directory):
    data = {}
    for name, table in TABLES.items():
        path = directory / table.filename
        check_header(path, table.csv_columns)
        data[name] = pd.read_csv(path, dtype=str, keep_default_na=False,
                                 encoding="utf-8-sig", skip_blank_lines=False)
    return data


def linked_tables(data, orders):
    sample = {"orders": orders}
    ids = sample["orders"]["order_id"]
    for name in ("order_items", "order_payments", "order_reviews"):
        sample[name] = data[name][data[name]["order_id"].isin(ids)]
    for name, column, parent in (("customers", "customer_id", "orders"),
                                 ("products", "product_id", "order_items"),
                                 ("sellers", "seller_id", "order_items"),
                                 ("category_translation", "product_category_name", "products")):
        sample[name] = data[name][data[name][column].isin(sample[parent][column])]
    return sample


def write_sample(data, order_count, row_count, destination):
    if destination.exists():
        raise ValueError(f"Sample folder already exists. Choose a new folder: {destination}")
    orders = data["orders"].sort_values("order_id")
    geo = data["geolocation"]
    if row_count is not None:
        if not 1 <= row_count <= sum(map(len, data.values())):
            raise ValueError("The requested number of CSV records is outside the source size.")
        # Keep about a tenth of the pilot for geography. Order families stay intact.
        budget = row_count - min(row_count // 10, len(geo))
        low, high = 0, min(len(orders), budget)
        while low < high:
            middle = (low + high + 1) // 2
            if sum(map(len, linked_tables(data, orders.head(middle)).values())) <= budget:
                low = middle
            else:
                high = middle - 1
        order_count = low
    if not 1 <= order_count <= len(orders):
        raise ValueError("Choose a size large enough to include at least one complete order family.")
    sample = linked_tables(data, orders.head(order_count))
    zips = set(sample["customers"]["customer_zip_code_prefix"]) | set(sample["sellers"]["seller_zip_code_prefix"])
    matching = geo["geolocation_zip_code_prefix"].isin(zips)
    geography = geo[matching]
    if row_count is not None:
        remaining = row_count - sum(map(len, sample.values()))
        if remaining > len(geo):
            raise ValueError("The order-linked rows and geographic observations cannot fill this exact budget.")
        if remaining > len(geography):
            geography = pd.concat([geography, geo[~matching].head(remaining - len(geography))])
        geography = geography.head(remaining)
    sample["geolocation"] = geography
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".olist-sample-") as staging:
        temp = Path(staging) / 'tables'
        temp.mkdir()
        for name, table in TABLES.items():
            sample[name].to_csv(temp / table.filename, index=False, encoding="utf-8",
                                quoting=csv.QUOTE_ALL, lineterminator="\n")
        temp.rename(destination)
    return len(sample['orders']), sum(map(len, sample.values()))


def md_table(headings, rows):
    def line(values):
        return "| " + " | ".join(str(v).replace("|", r"\|") for v in values) + " |"
    return [line(headings), line(["---"] * len(headings)), *(line(row) for row in rows), ""]


def total(mask):
    return f"{int(mask.sum()):,}"


def finite_amount(raw):
    try:
        value = Decimal(raw)
    except InvalidOperation:
        return None
    return value if value.is_finite() else None


def report_link(file, report):
    try:
        return Path(os.path.relpath(file, report.resolve().parent)).as_posix().replace(' ', '%20')
    except ValueError:  # Windows paths on different drives.
        return file.as_uri()


def make_report(data, report):
    orders, customers, reviews = (data[n] for n in ("orders", "customers", "order_reviews"))
    items, pay, products, geo = (data[n] for n in ("order_items", "order_payments", "products", "geolocation"))
    lines = ["# Olist data quality report", "",
             "Olist published these anonymised Brazilian marketplace records on Kaggle. "
             "This profile counts logical CSV records after decoding UTF-8. An empty field counts as missing. "
             "Quoted newlines in reviews belong to the same record. "
             "[Olist dataset, version 2](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce/versions/2) · "
             "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).", "",
             f"The nine input files contain **{sum(map(len, data.values())):,} records**. "
             "The reference run on the full dataset records PostgreSQL row counts and eight post-load "
             f"reference checks in [the full import receipt]({report_link(DICTIONARY.with_name('import_receipt.json'), report)}).", "",
             "## Source files and row identities", "",
             "Duplicate excess counts every occurrence after the first. The review source key maps to a UNIQUE pair. "
             "PostgreSQL generates the physical review and geolocation row IDs.", ""]
    size_rows, null_rows, dates, date_rows = [], [], {}, []
    for name, frame in data.items():
        table = TABLES[name]
        key = table.key
        size_rows.append([name, f"{len(frame):,}", len(frame.columns),
                          ", ".join(key) or "One raw observation", total(frame.duplicated(key)) if key else "n/a",
                          total(frame.duplicated())])
        for f in table.fields:
            series = frame[f.source]
            blank = series.eq("")
            if blank.any():
                null_rows.append([name, f.source, total(blank), f"{blank.mean():.2%}", "yes" if f.required else "no"])
            if f.pg_type == "timestamp":
                parsed = pd.to_datetime(series.mask(blank), format="%Y-%m-%d %H:%M:%S", errors="coerce")
                pattern_ok = series.str.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")
                invalid = ~blank & (~pattern_ok | parsed.isna())
                date_rows.append([f.source, total(~blank), total(invalid)])
                dates[f.source] = parsed
    lines += md_table(["Table", "CSV rows", "Fields", "Source key", "Key duplicates", "Full-row duplicates"], size_rows)
    lines += [f"The [data dictionary]({report_link(DICTIONARY, report)}) lists every CSV field, its PostgreSQL mapping, "
              "nullability, keys and units, plus the database-generated fields.", "",
              "## Missing fields and date formats", "",
              "All fields with at least one empty value appear below. Every other CSV field had zero empty values.", ""]
    lines += md_table(["Table", "Field", "Empty records", "Share of table", "Required by schema"], null_rows)
    lines += ["Timestamps use YYYY-MM-DD HH:MM:SS, with no source time-zone offset.", ""]
    lines += md_table(["Timestamp", "Nonempty", "Invalid nonempty"], date_rows)
    bought = dates["order_purchase_timestamp"]
    lines += [f"Purchases span **{bought.min()}** through **{bought.max()}**. "
              "A missing milestone remains NULL. The following comparisons use only pairs with both timestamps.", ""]
    sequence = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
                "order_delivered_customer_date"]
    lines += md_table(["Start", "End", "Comparable orders", "End before start"],
                      [(a, b, total(dates[a].notna() & dates[b].notna()), total(dates[b] < dates[a]))
                       for a, b in zip(sequence, sequence[1:])])
    lines += ["The delivery dashboard should state its valid-pair denominator and report exclusions for each interval.", "",
              "## Reference coverage before import", ""]
    ref_rows = []
    for name, table in TABLES.items():
        for field in table.fields:
            if not field.reference:
                continue
            parent, target = field.reference.split(".")
            parents = STATUSES if parent == "order_statuses" else data[parent][target]
            series = data[name][field.source]
            orphan = series.ne("") & ~series.isin(parents)
            ref_rows.append([f"{name}.{field.source}", field.reference, total(orphan), series[orphan].nunique()])
    lines += md_table(["Source field", "Reference", "Unmatched nonempty rows", "Distinct unmatched keys"], ref_rows)
    categories = products["product_category_name"]
    gap = categories.ne("") & ~categories.isin(data["category_translation"]["product_category_name"])
    lines += ["Each category below has products and lacks a published English translation. The reviewed import "
              "option copies its Portuguese key into the lookup with a NULL English label. The product rows keep "
              "their original category. Empty source categories remain NULL.", ""]
    lines += md_table(["Untranslated source key", "Affected products"],
                      sorted(categories[gap].value_counts().items()))
    identities = customers[["customer_id", "customer_unique_id"]].drop_duplicates()
    ambiguous = identities.duplicated("customer_id", keep=False)
    known = identities[~ambiguous & identities["customer_unique_id"].ne("") & identities["customer_id"].ne("")]
    joined = orders.merge(known, on="customer_id", how="left",
                          validate="many_to_one")
    buyer_orders = joined.groupby("customer_unique_id")["order_id"].nunique()
    pairs = reviews[["review_id", "order_id"]].drop_duplicates()
    review_orders = pairs.groupby("review_id").size()
    amounts = pay["payment_value"].map(finite_amount)
    value = amounts.dropna()
    lines += ["## Customer, review and payment keys", "",
              f"- {customers['customer_id'].nunique():,} distinct customer records link orders to "
              f"{len(buyer_orders):,} identifiable buyers with orders. "
              f"{total(buyer_orders.gt(1))} buyers placed at least two orders. "
              f"Orders with an unresolved or ambiguous buyer mapping: {total(joined['customer_unique_id'].isna())}. "
              "Use customer_unique_id for repeat purchases.",
              f"- {len(reviews):,} review rows carry {reviews['review_id'].nunique():,} distinct review IDs. "
              f"{total(review_orders.gt(1))} IDs occur across multiple orders, representing "
              f"{total(reviews.duplicated(['review_id']))} rows in excess of one per ID. "
              f"The (review_id, order_id) pair has {total(reviews.duplicated(['review_id','order_id']))} duplicates.",
              f"- Payment values contain {total(value.lt(0))} negatives and {total(value.eq(0))} zeros. "
              f"Nonempty amounts that are invalid or nonfinite: {total(amounts.isna() & pay['payment_value'].ne(''))}. "
              f"{total(pay.groupby('order_id').size().gt(1))} orders have multiple payment rows. "
              "Payment sequence identifies the component within an order. Instalments describe that component.",
              f"- Among all orders, {total(~orders['order_id'].isin(items['order_id']))} lack items, "
              f"{total(~orders['order_id'].isin(pay['order_id']))} lack payments and "
              f"{total(~orders['order_id'].isin(reviews['order_id']))} lack reviews. "
              "Aggregate each child table per order before combining payment, item and review measures.", "",
              "## Order statuses", ""]
    lines += md_table(["Order status", "Orders"], [(k, f"{v:,}") for k, v in orders["order_status"].value_counts().items()])
    lines += ["## Geographic observations", "",
              f"The import retains all {len(geo):,} geolocation observations across "
              f"{geo['geolocation_zip_code_prefix'].nunique():,} postal prefixes, including "
              f"{total(geo.duplicated())} excess exact duplicate records. The identity column distinguishes stored rows. "
              "For address-level analysis, aggregate geography to one row per prefix before joining.", ""]
    zip_rows = []
    for name, col in (("customers","customer_zip_code_prefix"), ("sellers","seller_zip_code_prefix"),
                      ("geolocation","geolocation_zip_code_prefix")):
        vals = data[name][col]
        absent = ~vals.isin(geo["geolocation_zip_code_prefix"])
        zip_rows.append([name, total(~vals.str.fullmatch(r"[0-9]{5}")), total(vals.str.startswith("0")),
                         total(absent), vals[absent].nunique()])
    lines += md_table(["Table", "Invalid five-digit strings", "Leading-zero rows", "Rows absent from geo",
                       "Distinct absent prefixes"], zip_rows)
    lines += ["The geographic prefix is a lookup aid. The observed coverage and repeated coordinates make a raw "
              "address-to-geolocation foreign key unsuitable.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", required=True, type=Path)
    parser.add_argument("--report", type=Path, help="Write the Markdown profile to this file")
    sizes = parser.add_mutually_exclusive_group()
    sizes.add_argument("--sample-orders", type=int, help="Select this many orders with all matching geography")
    sizes.add_argument("--sample-rows", type=int, help="Exact total CSV records for a small pilot")
    parser.add_argument("--sample-dir", type=Path, help="New directory for the nine sample CSVs")
    args = parser.parse_args()
    sampling = args.sample_orders is not None or args.sample_rows is not None
    if sampling != (args.sample_dir is not None):
        parser.error("Use --sample-dir with either --sample-rows or --sample-orders.")
    if not args.report and not args.sample_dir:
        parser.error("Specify --report or request a sample.")
    data = read_data(args.data_dir)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(make_report(data, args.report), encoding="utf-8")
        print(f"Profile written to {args.report}")
    if args.sample_dir:
        orders, rows = write_sample(data, args.sample_orders, args.sample_rows, args.sample_dir)
        print(f"Exported {rows:,} CSV records including {orders:,} orders to {args.sample_dir}")


if __name__ == "__main__":
    main()
