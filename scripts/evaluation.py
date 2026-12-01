"""Run the M5 PostgreSQL experiment; --plot-only rebuilds figures without a database."""
import argparse
import csv
import hashlib
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import uuid
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import psycopg2
from psycopg2 import sql

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/member5"
RESULTS = DOCS / "results"
FIGURES = DOCS / "figures"
LOCAL = ROOT / "local-results"
DB = "olist_m5_bench"
GROUPS = ("E0", "E1", "E2")
QUERIES = ("B1", "B2", "B3", "B4", "B5a", "B5b")
WARMUPS, MEASUREMENTS = 3, 20
EXTRA = "idx_orders_purchase_timestamp"
RANGES = {"B5a": ("2017-10-01", "2018-01-01"), "B5b": ("2017-11-24", "2017-12-01")}

B1 = """
SELECT o.order_id, o.order_purchase_timestamp, p.order_payment_value,
       sum(p.order_payment_value) OVER () AS buyer_payment_value
FROM public.customers c JOIN public.orders o USING (customer_id)
CROSS JOIN LATERAL (
    SELECT coalesce(sum(op.payment_value), 0) AS order_payment_value
    FROM public.order_payments op WHERE op.order_id = o.order_id
) p
WHERE c.customer_unique_id = %s
ORDER BY o.order_purchase_timestamp, o.order_id
"""
B2 = """
SELECT p.product_category_name, coalesce(t.product_category_name_english, p.product_category_name) AS label,
       count(DISTINCT i.order_id) AS order_count, count(*) AS item_count,
       sum(i.price) AS merchandise_value, sum(i.freight_value) AS freight_value,
       sum(i.price + i.freight_value) AS order_item_total
FROM public.products p JOIN public.order_items i USING (product_id)
LEFT JOIN public.category_translation t USING (product_category_name)
WHERE p.product_category_name = %s
GROUP BY p.product_category_name, t.product_category_name_english
"""
B3 = """
SELECT s.seller_id, s.seller_state, s.seller_city,
       count(DISTINCT i.order_id) AS order_count, count(*) AS item_count,
       count(DISTINCT i.product_id) AS distinct_products, sum(i.price) AS merchandise_value,
       sum(i.freight_value) AS freight_value, sum(i.price + i.freight_value) AS order_item_total
FROM public.sellers s JOIN public.order_items i USING (seller_id)
WHERE s.seller_id = %s
GROUP BY s.seller_id
"""
B4 = """
SELECT category_key, category_label, order_count, item_count, merchandise_value,
       freight_value, order_item_total, sales_rank
FROM public.v_m5_category_sales
ORDER BY sales_rank, category_key NULLS LAST
"""
B5 = """
SELECT date_trunc('month', order_purchase_timestamp) AS month_start, count(*) AS order_count,
       avg(extract(epoch FROM order_delivered_customer_date - order_purchase_timestamp) / 86400)
           FILTER (WHERE order_status = 'delivered' AND order_delivered_customer_date >= order_purchase_timestamp)
           AS mean_fulfilment_days
FROM public.orders
WHERE order_purchase_timestamp >= %s::timestamp AND order_purchase_timestamp < %s::timestamp
GROUP BY 1 ORDER BY 1
"""
TEMPLATES = dict(zip(QUERIES, (B1, B2, B3, B4, B5, B5)))

CATALOG = """
SELECT i.relname, t.relname, i.oid::bigint, pg_get_indexdef(i.oid),
       EXISTS (SELECT FROM pg_constraint c WHERE c.conindid = i.oid AND c.contype IN ('p','u','x')),
       x.indisvalid AND x.indisready
FROM pg_index x JOIN pg_class i ON i.oid=x.indexrelid JOIN pg_class t ON t.oid=x.indrelid
WHERE t.relnamespace='public'::regnamespace AND t.relkind IN ('r','p')
ORDER BY i.relname
"""
STORAGE = """
SELECT relname, pg_indexes_size(oid) FROM pg_class
WHERE relnamespace='public'::regnamespace AND relkind IN ('r','p') ORDER BY relname
"""


def fetch(cur, query, args=None):
    cur.execute(query, args)
    return cur.fetchall()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def expected_indexes():
    ddl = (ROOT / "db/schema.sql").read_text()
    pattern = r"^CREATE INDEX (\w+) ON (\w+)\(([\w ,]+)\);$"
    entries = re.findall(pattern, ddl, re.M)
    if len(entries) != 7:
        raise RuntimeError("The M1 index inventory changed. Review db/schema.sql.")
    return {name: f"CREATE INDEX {name} ON public.{table} USING btree ({cols})"
            for name, table, cols in entries}


def check_inventory(cur, expected):
    catalog = fetch(cur, CATALOG)
    secondaries = {name: definition for name, _, _, definition, constraint, _ in catalog if not constraint}
    if secondaries != expected or not all(row[-1] for row in catalog):
        raise RuntimeError(f"Unexpected or invalid index inventory: {secondaries}")
    if sum(row[4] for row in catalog) != 11:
        raise RuntimeError("Expected the ten primary-key indexes and the review unique index.")
    return catalog


def plans_in(node):
    yield node
    for child in node.get("Plans", []):
        yield from plans_in(child)


def access_path(root):
    nodes = []
    for n in plans_in(root):
        kind = n["Node Type"]
        if "Scan" in kind or "Join" in kind or kind == "Nested Loop":
            nodes.append(" ".join(filter(None, [kind, n.get("Relation Name"), n.get("Index Name")])))
    return " | ".join(nodes)


def workload(cur):
    buyer = fetch(cur, """SELECT customer_unique_id FROM public.customers JOIN public.orders USING (customer_id)
                        GROUP BY customer_unique_id HAVING count(*)=2 ORDER BY customer_unique_id COLLATE "C"
                        LIMIT 1""")[0][0]
    seller = fetch(cur, """SELECT seller_id FROM public.order_items GROUP BY seller_id HAVING count(*)=12
                         ORDER BY seller_id COLLATE "C" LIMIT 1""")[0][0]
    args = {"B1": (buyer,), "B2": ("instrumentos_musicais",), "B3": (seller,), "B4": (), **RANGES}
    return {key: cur.mogrify(TEMPLATES[key], args[key]).decode("utf-8").strip() for key in QUERIES}


def collect_business(cur):
    queries = {
        "categories": "SELECT * FROM public.v_m5_category_sales ORDER BY sales_rank, category_key NULLS LAST LIMIT 10",
        "months": "SELECT * FROM public.v_m5_monthly_trends ORDER BY month_start",
        "reviews": "SELECT * FROM public.v_m5_review_distribution ORDER BY review_score",
        "rating_by_delivery": "SELECT * FROM public.v_m5_reviews_by_delivery ORDER BY delivery_group",
        "delivery": """SELECT d.*, q.median_duration FROM public.v_m5_delivery_performance d
            LEFT JOIN (SELECT metric_name, percentile_cont(0.5) WITHIN GROUP (ORDER BY metric_value::float8) AS median_duration
              FROM public.v_m5_delivery_observations WHERE metric_unit <> 'fraction' AND exclusion_reason IS NULL
              GROUP BY metric_name) q USING (metric_name) ORDER BY d.metric_name""",
        "customers": """SELECT count(*) AS buyers, sum(order_count) AS orders,
            count(*) FILTER (WHERE is_repeat_buyer) AS repeat_buyers, sum(merchandise_value) AS merchandise_value,
            sum(freight_value) AS freight_value, sum(order_item_total) AS order_item_total, sum(payment_value) AS payment_value,
            sum(orders_without_items) AS orders_without_items, sum(orders_without_payments) AS orders_without_payments
            FROM public.v_m5_customer_value""",
        "fanout": """SELECT count(*) AS matched_orders, sum(order_item_total) AS correct_items,
            sum(order_item_total * payment_count) AS multiplied_items, sum(payment_value) AS correct_payments,
            sum(payment_value * item_count) AS multiplied_payments FROM public.v_m5_order_amounts
            WHERE item_count > 0 AND payment_count > 0""",
        "selectivity": """SELECT count(*) AS all_orders,
            count(*) FILTER (WHERE order_purchase_timestamp >= '2017-10-01' AND order_purchase_timestamp < '2018-01-01') AS q4_orders,
            count(*) FILTER (WHERE order_purchase_timestamp >= '2017-11-24' AND order_purchase_timestamp < '2017-12-01') AS week_orders,
            (SELECT count(*) FROM public.products WHERE product_category_name='instrumentos_musicais') AS category_products,
            (SELECT count(*) FROM public.products) AS all_products,
            (SELECT count(*) FROM public.order_items) AS all_items FROM public.orders""",
    }
    result = {}
    for name, query in queries.items():
        data = fetch(cur, query)
        fields = [d.name for d in cur.description]
        result[name] = [dict(zip(fields, row)) for row in data]
    return result


def machine():
    info = {"os": platform.platform(), "architecture": platform.machine(), "python": platform.python_version(),
            "psycopg2": psycopg2.__version__}
    if sys.platform == "darwin":
        hardware = json.loads(subprocess.check_output(["system_profiler", "SPHardwareDataType", "-json"]))
        hardware = hardware["SPHardwareDataType"][0]
        info.update(chip=hardware.get("chip_type"), cores=hardware.get("number_processors"),
                    memory=hardware.get("physical_memory"), macos=platform.mac_ver()[0])
    return info


def measure_query(cur, group, label, query, raw, records):
    plans = []
    for i in range(WARMUPS + MEASUREMENTS):
        result = fetch(cur, "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query)[0][0]
        plan = result[0]
        root = plan["Plan"]
        phase, iteration = ("warmup", i + 1) if i < WARMUPS else ("measured", i - WARMUPS + 1)
        plans.append({"phase": phase, "iteration": iteration, "explain": result})
        records.append(dict(group=group, query=label, phase=phase, iteration=iteration,
                            planning_ms=plan["Planning Time"], execution_ms=plan["Execution Time"],
                            shared_hit=root["Shared Hit Blocks"], shared_read=root["Shared Read Blocks"],
                            touched_blocks=root["Shared Hit Blocks"] + root["Shared Read Blocks"],
                            temp_read=root.get("Temp Read Blocks", 0), temp_written=root.get("Temp Written Blocks", 0),
                            root_node=root["Node Type"], access_path=access_path(root)))
    write_json(raw / f"{group}_{label}.json", {"sql": query, "runs": plans})
    # This untimed result check occurs AFTER all 23 calls of the workload.
    rows = fetch(cur, query)
    digest = hashlib.sha256(json.dumps(rows, default=str, ensure_ascii=False).encode()).hexdigest()
    return {"row_count": len(rows), "sha256": digest}


def write_representative_plans(archive, destination):
    """Publish one observed plan per cell, using execution time and then iteration."""
    destination.mkdir()
    for group in GROUPS:
        for query in QUERIES:
            filename = f"{group}_{query}.json"
            bundle = json.loads((archive / filename).read_text(encoding="utf-8"))
            measured = [run for run in bundle["runs"] if run["phase"] == "measured"]
            if len(measured) != MEASUREMENTS:
                raise ValueError(f"{filename} contains {len(measured)} measured plans")

            # Decimal preserves ties at the precision printed by PostgreSQL.
            timings = [(Decimal(str(run["explain"][0]["Execution Time"])), run) for run in measured]
            median = statistics.median(time for time, _ in timings)
            _, selected = min(timings, key=lambda pair: (abs(pair[0] - median), pair[1]["iteration"]))
            write_json(destination / filename, {"group": group, "query": query, "sql": bundle["sql"],
                                                "median_execution_ms": float(median), **selected})


def summarize(records, storage):
    groups = []
    baselines = {}
    for group in GROUPS:
        for key in QUERIES:
            runs = [r for r in records if (r["group"], r["query"], r["phase"]) == (group, key, "measured")]
            assert len(runs) == MEASUREMENTS
            row = dict(group=group, query=key, n=len(runs))
            for field in ("planning_ms", "execution_ms"):
                values = [r[field] for r in runs]
                q1, med, q3 = statistics.quantiles(values, n=4, method="inclusive")
                row.update({f"{field}_{suffix}": value for suffix, value in
                            [("median", med), ("q1", q1), ("q3", q3), ("iqr", q3-q1), ("mean", statistics.mean(values))]})
            for field in ("shared_hit", "shared_read", "touched_blocks", "temp_read", "temp_written"):
                row[field + "_median"] = statistics.median(r[field] for r in runs)
            paths = Counter(r["access_path"] for r in runs)
            row["access_path"], row["path_runs"] = paths.most_common(1)[0]
            row["path_variants"] = len(paths)
            row["root_node"] = Counter(r["root_node"] for r in runs).most_common(1)[0][0]
            row["index_bytes"] = storage[group]["total_bytes"]
            if group == "E0":
                baselines[key] = row
            row["speedup"] = baselines[key]["execution_ms_median"] / row["execution_ms_median"]
            row["block_change_pct"] = 100 * (row["touched_blocks_median"] / baselines[key]["touched_blocks_median"] - 1)
            groups.append(row)
    return groups


def measure():
    if os.environ.get("PGDATABASE", DB) != DB:
        raise ValueError("Use PGDATABASE=olist_m5_bench.")
    LOCAL.mkdir(exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix="gate3-results-", dir=LOCAL))
    meta = {"run_id": str(uuid.uuid4()), "started_utc": datetime.now(timezone.utc).isoformat(),
            "hardware": machine(), "warmups": WARMUPS, "measurements": MEASUREMENTS,
            "index_groups": {}, "result_checks": {}, "git_base": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()}
    conn = psycopg2.connect(dbname=DB, host="/tmp", port=5432, application_name="m5_benchmark", connect_timeout=5)
    try:
        with conn.cursor() as cur:
            if fetch(cur, "SELECT current_database(), inet_server_addr() IS NULL")[0] != (DB, True):
                raise RuntimeError("A local olist_m5_bench connection is required.")
            if not fetch(cur, "SELECT pg_try_advisory_lock(5003, 5)")[0][0]:
                raise RuntimeError("Another M5 benchmark is running.")
            m1 = expected_indexes()
            before = check_inventory(cur, m1)
            meta["server_version"] = fetch(cur, "SHOW server_version")[0][0]
            settings = ("shared_buffers", "work_mem", "effective_cache_size", "random_page_cost",
                        "seq_page_cost", "enable_seqscan", "block_size", "jit", "track_io_timing",
                        "max_parallel_workers_per_gather", "effective_io_concurrency", "default_statistics_target")
            meta["pg_settings"] = {k: fetch(cur, "SHOW " + k)[0][0] for k in settings}
            if meta["pg_settings"]["enable_seqscan"] != "on":
                raise RuntimeError("Sequential scans must be enabled on entry.")
            conn.commit()
            archive = LOCAL / "m5_raw_plans" / meta["run_id"]
            archive.mkdir(parents=True)
            records = []
            try:
                # All index DDL is transactional. A disconnect or interruption restores
                # the original E1 objects, including their OIDs, without rebuilding them.
                tables = sorted({r[1] for r in before})
                cur.execute(sql.SQL("LOCK TABLE {} IN SHARE MODE NOWAIT").format(sql.SQL(", ").join(
                    sql.Identifier("public", t) for t in tables)))
                queries = workload(cur)
                business = collect_business(cur)
                write_json(stage / "business_metrics.json", business)
                meta["sql"] = queries
                for group in GROUPS:
                    if group == "E0":
                        cur.execute("SAVEPOINT original_e1")
                        for index in m1:
                            cur.execute(sql.SQL("DROP INDEX {}").format(sql.Identifier("public", index)))
                        expected = {}
                    elif group == "E1":
                        cur.execute("ROLLBACK TO SAVEPOINT original_e1")
                        expected = m1
                    else:
                        cur.execute("CREATE INDEX idx_orders_purchase_timestamp ON public.orders (order_purchase_timestamp)")
                        expected = {**m1, EXTRA: f"CREATE INDEX {EXTRA} ON public.orders USING btree (order_purchase_timestamp)"}
                    inventory = check_inventory(cur, expected)
                    cur.execute("ANALYZE")
                    sizes = dict(fetch(cur, STORAGE))
                    meta["index_groups"][group] = {"total_bytes": sum(sizes.values()), "by_table": sizes,
                                                   "catalog": inventory}
                    meta["result_checks"][group] = {}
                    for key, query in queries.items():
                        print(f"{group} {key}: {WARMUPS} warmups + {MEASUREMENTS} measurements", flush=True)
                        checked = measure_query(cur, group, key, query, archive, records)
                        meta["result_checks"][group][key] = checked
                        if checked != meta["result_checks"]["E0"][key]:
                            raise RuntimeError(f"Different result rows for {group} {key}")
            finally:
                conn.rollback()
                restored = check_inventory(cur, m1)
                if restored != before:
                    raise RuntimeError("Original E1 OIDs/definitions were not restored.")
                cur.execute("ANALYZE")
                conn.commit()
                print("Restored E1; original catalog OIDs and definitions verified. ANALYZE completed.", flush=True)
            meta["restored_catalog"] = restored
            write_csv(archive / "runs.csv", records)
            write_representative_plans(archive, stage / "plans")
            write_csv(stage / "benchmark_summary.csv", summarize(records, meta["index_groups"]))
            env = dict(os.environ, PGHOST="/tmp", PGPORT="5432", PGDATABASE=DB)
            test = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q",
                                   "tests/test_analytics.py"], cwd=ROOT, env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            print(test.stdout, flush=True)
            if test.returncode:
                raise RuntimeError("Post-restoration pytest failed; see console and staging directory.")
            meta["post_restore_pytest"] = test.stdout.strip()
            meta["finished_utc"] = datetime.now(timezone.utc).isoformat()
            write_json(stage / "environment.json", meta)
            # Publish completed evidence only. Retain a previous run locally on rerun.
            if RESULTS.exists():
                prior = LOCAL / ("gate3-prior-" + meta["run_id"])
                RESULTS.rename(prior)
                try:
                    stage.rename(RESULTS)
                except OSError:
                    prior.rename(RESULTS)
                    raise
            else:
                stage.rename(RESULTS)
    finally:
        conn.close()
    print(f"Results: {RESULTS}", flush=True)


def figures():
    """Draw six figures from the saved inputs. No live queries or remeasurement."""
    import math
    from datetime import date
    from matplotlib import dates as mdates, ticker
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    import numpy as np

    FIGURES.mkdir(parents=True, exist_ok=True)
    biz = json.loads((RESULTS / "business_metrics.json").read_text())
    with (RESULTS / "benchmark_summary.csv").open() as handle:
        bench = {(r["group"], r["query"]): r for r in csv.DictReader(handle)}
    ink, teal, amber = "#243753", "#08756C", "#B65424"
    colors = [ink, teal, amber]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.labelcolor": ink,
                         "axes.titlesize": 12, "axes.titleweight": "bold", "text.color": ink,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
                         "axes.edgecolor": "#A6B2BF", "grid.color": "#DFE5EA", "grid.linewidth": 0.6,
                         "legend.frameon": False, "savefig.facecolor": "white"})

    def finish(fig, name):
        fig.savefig(FIGURES / name, dpi=300, bbox_inches="tight", pad_inches=0.18)
        plt.close(fig)

    cat = list(reversed(biz["categories"]))
    fig, ax = plt.subplots(figsize=(9, 5.4), layout="constrained")
    values = [float(r["merchandise_value"]) / 1000 for r in cat]
    bars = ax.barh(range(len(cat)), values, color=[ink] * (len(cat)-1) + [teal], height=.66)
    category_names = {"health_beauty": "Health and beauty", "watches_gifts": "Watches and gifts",
                      "bed_bath_table": "Bed, bath and table", "sports_leisure": "Sports and leisure",
                      "computers_accessories": "Computers and accessories", "furniture_decor": "Furniture and décor"}
    ax.set_yticks(range(len(cat)), [category_names.get(r["category_label"], r["category_label"].replace("_", " ").capitalize())
                                    for r in cat])
    ax.bar_label(bars, labels=[f"{v:,.1f}" for v in values], padding=5, fontsize=9)
    ax.set(xlabel="Merchandise value (BRL thousands)", xlim=(0, max(values)*1.18))
    ax.set_title("Top 10 product categories by merchandise value", loc="left", pad=14)
    ax.grid(axis="x")
    finish(fig, "fig1_sales_ranking.png")

    months = biz["months"]
    x = [date.fromisoformat(r["month_start"]) for r in months]
    counts = [int(r["order_count"]) for r in months]
    amounts = [float(r["order_item_total"]) / 1e6 for r in months]
    fig, ax = plt.subplots(figsize=(10, 4.8), layout="constrained")
    right = ax.twinx()
    right.spines["right"].set_visible(True)
    from datetime import timedelta
    for dt, r in zip(x, months):
        if r["is_boundary_month"]:
            ax.axvspan(dt-timedelta(days=9), dt+timedelta(days=9), color="#D9E0E8", alpha=.85)
    orders_line, = ax.plot(x, counts, color=ink, marker="o", ms=3.5, label=f"Orders (peak {max(counts):,})")
    value_line, = right.plot(x, amounts, color=teal, ls="--", marker="s", ms=3,
                             label=f"Item total (peak BRL {max(amounts):.2f}m)")
    ax.set_ylabel("Orders placed", color=ink)
    right.set_ylabel("Order item total (BRL millions)", color=teal)
    ax.set_ylim(0, max(counts)*1.15)
    right.set_ylim(0, max(amounts)*1.17)
    ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=4))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.grid(axis="y")
    fig.suptitle("Monthly orders and order item total", x=.5, fontsize=15, fontweight="bold")
    ax.legend(handles=[orders_line, value_line, Patch(color="#D9E0E8",
              label=f"Partial months: {x[0]:%b %Y}, {x[-1]:%b %Y}")], loc="lower center",
              bbox_to_anchor=(.5, 1.00), ncols=3, fontsize=9)
    finish(fig, "fig2_monthly_trends.png")

    fig, (ax, bx) = plt.subplots(1, 2, figsize=(9.8, 4.2), layout="constrained",
                                 gridspec_kw={"width_ratios": [1.35, 1]})
    dist = biz["reviews"]
    v = [float(r["review_pct"]) for r in dist]
    bars = ax.bar([r["review_score"] for r in dist], v, width=.67, color=ink)
    ax.bar_label(bars, labels=[f"{n:.1f}%" for n in v], padding=4)
    ax.set(xlabel="Review score (stars)", ylabel="Share of reviews (%)", ylim=(0, max(v)*1.19), xticks=range(1, 6))
    ax.set_title(f"All {sum(r['review_count'] for r in dist):,} reviews", loc="left")
    groups = {r["delivery_group"]: r for r in biz["rating_by_delivery"]}
    order = ["on_time", "late"]
    bars = bx.bar(range(2), [float(groups[k]["avg_review_score"]) for k in order], width=.52, color=[teal, amber])
    bx.bar_label(bars, fmt="%.2f", padding=4)
    bx.set_xticks(range(2), [f"{n}\n({groups[k]['review_count']:,} reviews)" for n, k in zip(["On time", "Late"], order)])
    bx.set(ylabel="Mean review score (stars)", ylim=(0, 5.1), yticks=range(6))
    bx.set_title("Reviewed deliveries", loc="left")
    for axis in (ax, bx):
        axis.grid(axis="y")
    finish(fig, "fig3_review_distribution.png")

    titles = ["Buyer history", "Category sales", "Seller sales", "All categories", "2017 Q4", "Black Friday week"]
    fig, axes = plt.subplots(2, 3, figsize=(12.4, 7.1), layout="constrained")
    fig.suptitle("Execution time (ms)  ·  Median and interquartile range", fontsize=15, fontweight="bold")
    for ax, q, name in zip(axes.flat, QUERIES, titles):
        data = [bench[g, q] for g in GROUPS]
        mid = np.array([float(r["execution_ms_median"]) for r in data])
        low = np.array([float(r["execution_ms_q1"]) for r in data])
        high = np.array([float(r["execution_ms_q3"]) for r in data])
        log_scale = max(high) / min(low) >= 15
        if log_scale:
            lower, upper = math.log10(min(low)), math.log10(max(high))
            span = upper - lower
            bottom, top = 10 ** (lower-.16*span), 10 ** (upper+.27*span)
            ax.set_yscale("log")
            ax.set_ylim(bottom, top)
            ax.yaxis.set_major_locator(ticker.LogLocator(base=10, numticks=6))
            ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, _: f"{v:.3g}"))
            ax.yaxis.set_minor_formatter(ticker.NullFormatter())
        else:
            span = max(max(high)-min(low), max(high)*.06)
            ax.set_ylim(max(0, min(low)-.45*span), max(high)+.6*span)
            ax.yaxis.set_major_locator(ticker.MaxNLocator(nbins=5))
        for pos, (m, l, h, color) in enumerate(zip(mid, low, high, colors)):
            ax.errorbar(pos, m, yerr=[[m-l], [h-m]], fmt="o", color=color, lw=2, capsize=6, ms=6)
            ax.annotate(f"{m:.3g}", (pos, h), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=9)
        ax.set(xticks=range(3), xticklabels=GROUPS, xlim=(-.46, 2.46))
        ax.set_title(f"{q}  ·  {name}" + ("  (log)" if log_scale else ""), loc="left")
        ax.grid(axis="y")
    finish(fig, "fig4_index_benchmark.png")

    metrics = {r["metric_name"]: r for r in biz["delivery"]}
    stages = ["purchase_to_approval", "approval_to_carrier", "carrier_to_customer", "purchase_to_customer"]
    stage_labels = ["Purchase to approval", "Approval to carrier", "Carrier to customer", "Purchase to customer"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.3, 4.9), layout="constrained",
                                 gridspec_kw={"width_ratios": [1.85, 1]})
    for offset, field, col, label in [(-.17, "mean_duration", ink, "Mean"), (.17, "median_duration", teal, "Median")]:
        vals = [float(metrics[k][field]) / (24 if metrics[k]["metric_unit"] == "hours" else 1) for k in stages]
        bars = ax.barh(np.arange(4)+offset, vals, height=.29, color=col, label=label)
        ax.bar_label(bars, fmt="%.2f", padding=4, fontsize=9)
    ax.set_yticks(range(4), stage_labels)
    ax.invert_yaxis()
    ax.set_xlim(0, ax.get_xlim()[1]*1.17)
    ax.set_xlabel("Elapsed time (days)")
    ax.grid(axis="x")
    ax.legend(loc="lower center", bbox_to_anchor=(.5, -.25), ncols=2)
    ax.set_title("Duration of valid intervals", loc="left")
    ot = metrics["on_time_delivery"]
    rate = float(ot["on_time_rate_pct"])
    bx.barh(0, rate, height=.25, color=teal)
    bx.barh(0, 100-rate, left=rate, height=.25, color="#E3E8EC")
    bx.set(xlim=(0, 100), ylim=(-.75, .75), yticks=[], xlabel="On-time share (%)", xticks=[0, 25, 50, 75, 100])
    bx.text(.5,.72,f"{rate:.2f}%",transform=bx.transAxes, ha="center", fontsize=21, color=teal)
    bx.text(.5,.24,f"{ot['on_time_count']:,} / {ot['valid_count']:,}\nclassifiable deliveries",transform=bx.transAxes,
            ha="center", fontsize=10)
    bx.set_title("Delivered by promised day", loc="left")
    finish(fig, "fig5_delivery_duration.png")

    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11.5, 6.2), layout="constrained", sharey=True)
    for j, g in enumerate(("E1", "E2")):
        yy = np.arange(len(QUERIES)) + (j-.5)*.35
        speed = [float(bench[g,q]["speedup"]) for q in QUERIES]
        reduction = [-float(bench[g,q]["block_change_pct"]) for q in QUERIES]
        for axis, vals, fmt in [(ax, speed, lambda v:f"{v:.2f}×" if v<10 else f"{v:.1f}×"),
                                (bx, reduction, lambda v:f"{0 if abs(v) < .05 else v:.1f}%")]:
            axis.scatter(vals, yy, s=35, marker=["o","D"][j], color=colors[j+1], zorder=3)
            for y, value in zip(yy, vals):
                axis.annotate(fmt(value), (value, y), xytext=(5,0), textcoords="offset points", va="center", fontsize=8)
    ax.set_xscale("log")
    ax.axvline(1, color="#97A4B1", lw=1)
    bx.axvline(0, color="#97A4B1", lw=1)
    speeds = [float(r["speedup"]) for r in bench.values()]
    ax.set_xlim(min(speeds)*.7, max(speeds)*max(2.5,(max(speeds)/min(speeds))**.17))
    changes = [-float(r["block_change_pct"]) for r in bench.values()]
    span = max(max(changes)-min(changes), 2)
    bx.set_xlim(min(changes)-span*.08, max(changes)+span*.25)
    ax.set_yticks(range(len(QUERIES)), [f"{q}   {n}" for q, n in zip(QUERIES, titles)])
    ax.set_ylim(len(QUERIES)-.53, -.57)
    ax.set_xlabel("Execution speedup vs E0 (×, logarithmic)")
    bx.set_xlabel("Reduction in shared hit + read blocks vs E0 (%)")
    ax.set_title("Warm execution time", loc="left")
    bx.set_title("Logical buffer accesses", loc="left")
    for axis in (ax,bx):
        axis.grid(axis="x")
        for y in np.arange(.5, len(QUERIES)-.5):
            axis.axhline(y, color="#E9EDF1", lw=.7)
    fig.legend(handles=[Line2D([0],[0], ls="", marker=m, color=c, label=g) for m,c,g in
                        zip(["o","D"], colors[1:], ["E1 · M1 indexes","E2 · M1 + purchase time"])],
               loc="outside lower center", ncols=2)
    finish(fig, "fig6_query_speedup.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--measure-only", action="store_true")
    mode.add_argument("--plot-only", action="store_true")
    args = parser.parse_args()
    if not args.plot_only:
        measure()
    if not args.measure_only:
        figures()


if __name__ == "__main__":
    main()
