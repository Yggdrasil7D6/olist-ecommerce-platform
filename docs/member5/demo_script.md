# Member 5 video · 85 seconds

This segment fits within the team's 8–10 minute recording. Use one language for the narration. The English and Mandarin columns cover the same actions. Start from the repository root and enlarge the terminal font before recording.

## Prepare off camera

~~~sh
export PATH="/Applications/Postgres.app/Contents/Versions/latest/bin:$PATH"
export PGHOST=/tmp PGPORT=5432 PGDATABASE=olist_m5_bench
m5sql() { psql -Xw -v ON_ERROR_STOP=1 -P pager=off -c "$1"; }
bench() {
  .venv/bin/python - <<'PY'
import csv
from pathlib import Path
rows = list(csv.DictReader(Path("docs/member5/results/benchmark_summary.csv").open()))
print("Query     E0 ms     E1 ms     E2 ms    E0/E2")
for key in ("B1", "B2", "B3", "B4", "B5a", "B5b"):
    group = {r["group"]: r for r in rows if r["query"] == key}
    med = [float(group[g]["execution_ms_median"]) for g in ("E0", "E1", "E2")]
    print(f"{key:<5} {med[0]:9.4f} {med[1]:9.4f} {med[2]:9.4f} {float(group['E2']['speedup']):7.2f}x")
PY
}
rangeplan() {
  .venv/bin/python - <<'PY'
import json
from pathlib import Path
def walk(node):
    yield node
    for child in node.get("Plans", []):
        yield from walk(child)
for q in ("B5a", "B5b"):
    for e in ("E1", "E2"):
        path = Path(f"docs/member5/results/plans/{e}_{q}.json")
        root = json.loads(path.read_text())["explain"][0]["Plan"]
        scan = next(n for n in walk(root) if n.get("Relation Name") == "orders")
        print(q, e, scan["Node Type"], int(scan["Actual Rows"]), "rows,",
              root["Shared Hit Blocks"] + root["Shared Read Blocks"], "shared blocks")
PY
}
~~~

## On-camera commands and narration

Run each block at the start of its time window. The two Python helpers read saved measurements. The SQL commands read the current restored database.

| Time | Action | English narration | 中文口播 |
|---|---|---|---|
| 0–15 s | 1 · Buyer and order counts | “Our snapshot contains 99,441 orders from 96,096 buyers. We link orders through the customer record, then group by the persistent buyer ID. That gives 2,997 repeat buyers.” | “这里有 99,441 单、96,096 位独立买家。订单先关联客户记录，再按持续有效的买家 ID 汇总，所以能找出 2,997 位复购买家。” |
| 15–32 s | 2 · Join multiplicity | “Some orders have several items and several payments. On the same matched orders, a direct join would inflate item totals by 4.56 percent and payments by 28.16 percent. Our views aggregate each side by order first.” | “同一批订单里，商品和支付都可能有多行。直接连接会把含运费的商品金额多算 4.56%，支付金额多算 28.16%。我们的视图先分别汇总到订单粒度。” |
| 32–49 s | 3 · Measured medians | “Each number is a median of twenty warm executions. The existing indexes cut buyer-history time from 4.66 milliseconds to 0.011. The full category ranking still scans every item and gains little.” | “每个数字来自二十次正式测量。现有索引把买家历史查询从 4.66 毫秒降到 0.011 毫秒。全类目排名仍然需要扫描所有商品行，收益很小。” |
| 49–73 s | 4 · Open the two actual range plans | “The same query covers either the quarter or Black Friday week. Both use the new timestamp index. The quarter still touches nearly every heap page. The week matches only 3.46 percent of orders and runs 2.75 times faster than with the existing indexes.” | “同一条 SQL，分别查整个季度和黑五周。两个区间都用上了时间索引，但季度仍需访问几乎所有数据页。黑五周只匹配 3.46% 的订单，相比原有索引配置快 2.75 倍。” |
| 73–85 s | 5 · Confirm restoration | “We restored the seven original secondary indexes and all fourteen analytics tests passed. The saved plans and figures are available with the report.” | “实验后已恢复七个原有二级索引，十四项分析测试全部通过。报告附有原始执行计划和图表。” |

**1 · Buyers**

~~~sh
m5sql "SELECT sum(order_count) AS orders, count(*) AS buyers, count(*) FILTER (WHERE is_repeat_buyer) AS repeat_buyers FROM v_m5_customer_value"
~~~

**2 · Matched orders and inflation percentages**

~~~sh
m5sql "SELECT count(*) AS matched_orders, round(100*(sum(order_item_total*payment_count)/sum(order_item_total)-1),2) AS item_over_pct, round(100*(sum(payment_value*item_count)/sum(payment_value)-1),2) AS payment_over_pct FROM v_m5_order_amounts WHERE item_count>0 AND payment_count>0"
~~~

**3 · Benchmarks**

~~~sh
bench
~~~

**4 · Range plans**

~~~sh
rangeplan
~~~

**5 · Current index state and saved post-restoration test result**

~~~sh
m5sql "SELECT count(*) AS secondary_indexes, count(*) FILTER (WHERE indexname='idx_orders_purchase_timestamp') AS experiment_indexes FROM pg_indexes WHERE schemaname='public' AND indexname LIKE 'idx_%'"
.venv/bin/python -c 'import json; print(json.load(open("docs/member5/results/environment.json"))["post_restore_pytest"].splitlines()[-1])'
~~~

The final screen should show seven M1 secondary indexes, zero experiment indexes and the saved passing test result. The full measurement procedure is recorded in [the experiment protocol](experiment_protocol.md).
