# Browser acceptance results and reproduction runbook

Review date: 2026-12-06 (Asia/Shanghai).
Source: integrated snapshot `0aa7dd8b5eec206633ca5c1d23341ba1374a5559`.
Browser run completed on 2026-12-06 after the Node installation. All 15 normal
functional scenarios below passed on this pinned integration snapshot. This is
not final merged-version acceptance and is not an additional pytest run.

## Evidence paths and teammate access

Paths beginning with local-results/ identify ignored local evidence, not files
available through a Git clone. Machine values such as /usr/local/bin/node,
/tmp and the local PGUSER describe the measured environment, not requirements
for teammates. No personal home-directory absolute path is required by this
document. A separate handoff ZIP provides reports, test sources, selected
logs/XML, browser response records and all 15 screenshots with an English index
and SHA-256 manifest; it is not added to Git. See
[submission_checklist.md](submission_checklist.md) for its layout and use.

## What was actually checked

- Remote main resolved to `44ad078b3fa7b4a2ca5b226c3858a7b6bb6e3875`, a data-report
  revision. M3/M4 are not integrated into main. PR #3 remains open at b012cc4;
  the M3 branch remains at 0aa7dd8. Final merged-version acceptance is PENDING.
- The existing integrated snapshot contains the backend, frontend source and
  package lock. It retains the M4 NUL validators and M3 write router.
- At initial preparation, node/npm were unavailable and browser-control
  connections timed out. No browser success was claimed at that time. The user
  subsequently installed Node; the resumed session independently verified
  Node.js v24.23.0, npm 11.21.3, arm64 and /usr/local/bin/node.
- Locked frontend versions are Vite 7.3.8, React/React DOM 19.3.1 and React plugin
  5.2.0. The lockfile's Vite engine is `^20.19.0 || >=22.12.0`.
- Locked dependencies installed successfully using npm ci, after a sandbox DNS
  failure was retried with network permission. No TLS checks were disabled.
  npm run build passed: Vite transformed 31 modules and completed in 288 ms.
  The package manifest, lockfile and business source were not changed.
- The native browser-control connection still timed out. A separate local
  Playwright 1.65.2 tool drove the installed Google Chrome 158.0.8127.108 in
  headless mode, with Chromium sandbox enabled. No downloaded browser, mocked
  response, replacement DB result or SSL-verification bypass was used.
- Real Vite and backend.main:app processes served the actual pages on loopback
  ports 5173 and 8000. The browser recorded 15 screenshots, HTTP responses,
  a trace and no uncaught page errors. Both processes were stopped afterward.
- Writes used only the newly created full-data copy
  olist_m6_browser_e5b1ad2e481840e4b550a76c2ef55810. That exact owned copy was
  removed afterward. Protected table counts, view/constraint definitions, all
  olist_test rows and database names matched their pre-session snapshots.
  This comparison is not claimed to be a new byte-by-byte CSV validation.

## Reproduction prerequisites and safe startup

1. Verify `node -v` and `npm -v`; the tested values are recorded above. No
   additional Node installation is required on this machine.
2. Before a future run, create a new UUID-named `olist_m6_browser_*` copy of
   olist_m5_bench and record ownership, successful creation and baseline state in
   a new session manifest. The completed run's copy no longer exists. No source
   CSV download/import is needed. Never reuse a protected DB for browser writes.
3. Set PGDATABASE to that owned copy, never olist_test or olist_m5_bench. Use the
   existing isolated Python environment, not a package downgrade in .venv.
4. Verify free loopback ports. Actual completed-run URLs were 127.0.0.1:8000 for
   backend and 127.0.0.1:5173 for Vite; they are now stopped.
   If ports differ, record and use the actual URLs consistently.
5. Keep source code unchanged. In the ignored snapshot frontend directory, npm ci
   installs the locked dependencies; do not rewrite package.json or the lockfile.
   Keep TLS verification enabled. Record any installation/startup failure.
   This installation already succeeded in the existing ignored snapshot.

After the owned DB has actually been prepared, backend terminal template:

The path-pointer files in this template exist only on the original test machine.
On another machine, obtain the official exact-commit archive linked in
test_plan.md, extract it into your own source directory and set M6_SOURCE to
that directory and M6_API_ENV to your own compatible Python environment. Use
your own PG* connection settings. Do not copy path values from an evidence log
or assume that extracting the evidence ZIP creates the application/database.

```sh
M6_SOURCE=$(cat local-results/member6/stage4/source-path.txt)
M6_API_ENV=$(cat local-results/member6/stage3/backend-environment-path.txt)
export PGHOST=/tmp PGPORT=5432 PGUSER=wyx
export PGDATABASE=REPLACE_WITH_THE_RECORDED_OWNED_BROWSER_COPY
"$M6_API_ENV/bin/python" -m uvicorn backend.main:app --app-dir "$M6_SOURCE" --host 127.0.0.1 --port 8000
```

The placeholder must be replaced by the newly created copy's exact name; do not
replace it with a protected source DB. In a second terminal:

```sh
M6_SOURCE=$(cat local-results/member6/stage4/source-path.txt)
cd "$M6_SOURCE/frontend"
npm ci
export OLIST_API_TARGET=http://127.0.0.1:8000
npm run dev -- --port 5173
```

The saved session.json contains the exact commands used in the completed run.
These templates are for a future owned session, not a currently running service.
First verify the isolated database; GET /health checks liveness only.
The macOS PGUSER and socket above describe this machine, not required values on
other machines; configure the local PG* values as described in test_plan.md.

## Source-confirmed UI boundary

`frontend/src/main.jsx` provides order lookup/detail, products and Analytics
navigation. Order details render existing items, payments and reviews, but there
is no comment/payment creation form. `frontend/src/api.js` supplies getJson only;
there is no POST helper. Do not invent a frontend submit button or develop one
within M6's scope. Use the backend's actual Swagger UI for browser-based POST
checks, then refresh the reading pages. Whether that meets the course's desired
end-to-end demo must be confirmed with the group/rubric.

## Actual browser matrix and repeatable manual actions

Use the fresh copied baseline. If its initial state differs from the expected
baseline, stop and investigate rather than edit the source data to match.
Each filename below is an existing screenshot in the evidence directory listed
at the end. Actions were executed by a real Chrome browser; the same controls
can be used for a future manual run on a fresh copy.

| ID | Exact operator action | Actual observation | Result / screenshot |
| --- | --- | --- | --- |
| B01 | Open http://127.0.0.1:5173/products | Product table loaded 20 rows | PASS; 01-products.png |
| B02 | Enter Keyword `bed bath`; choose Category `bed bath table`; enter Min. price 50, Max. price 100; click Apply filters | 20 visible rows matched cama_mesa_banho and inclusive 50-100 bounds | PASS; 02-filters.png |
| B03 | Click Next, then Previous | Offset 20 had distinct IDs; offset 0 restored the original IDs; Previous disabled on page 1 | PASS; 03-pagination.png |
| B04 | Set minimum 100 and maximum 50; click Apply filters | Visible `Minimum price must be less than or equal to maximum price.` | PASS; 04-invalid-range.png |
| B05 | Click Reset; search m6-no-product-20261206 | `No products match these filters.` | PASS; 05-empty-products.png |
| B06 | Open http://127.0.0.1:5173/; enter Buyer ID `0aadc1d26d1c8b88a52c39a533ccea93`; click Find orders; select ca0400dec2c292340c373e63b1c2c597 | Two orders; selected order had four items, two payments, one review, delivered status | PASS; 06-order-before.png |
| B07 | Search buyer m6-no-buyer-20261206 | `No orders found for this buyer.` | PASS; 07-empty-orders.png |
| B08 | Open http://127.0.0.1:5173/analytics | 99,441 orders, BRL 16,008,872.12; charts and five score bins loaded | PASS; 08-analytics-before.png |
| B09 | Change Measure to Recorded payments; select Nov 2017; use Sellers and Buyers tabs | Selected month/measure and rankings updated with corresponding API data | PASS; 09-analytics-controls.png |
| B10 | In /docs execute the review request below | HTTP 201; generated review_row_id 99225, score 4 and saved fields | PASS; 10-review-created.png |
| B11 | Execute exactly the same review again | HTTP 409: `Review already exists for this order.` | PASS; 11-review-duplicate.png |
| B12 | In /docs execute the payment request below | HTTP 201, generated sequence 3, amount 12.34 | PASS; 12-payment-created.png |
| B13 | Change only payment_value to -0.01 and execute | HTTP 422 with payment_value greater_than_equal validation; no added payment | PASS; 13-negative-payment.png |
| B14 | Reload Orders, search the same buyer and reselect the same order | Four items, three payments, two reviews; delivered status preserved | PASS; 14-order-after.png |
| B15 | Reload Analytics | 99,441 orders unchanged; BRL 16,008,884.46; 99,225 reviews, score-4 count +1; category/seller/delivery results unchanged | PASS; 15-analytics-after.png |

### Actual Swagger controls and request bodies

Open http://127.0.0.1:8000/docs only after startup confirmation. Expand
POST /reviews, click **Try it out**, replace the request body, then **Execute**:

```json
{
  "order_id": "ca0400dec2c292340c373e63b1c2c597",
  "review_id": "m6-browser-e5b1ad2e481840e4b550a76c2ef55810",
  "review_score": 4,
  "review_creation_date": "2018-07-04T10:00:00",
  "review_comment_title": "M6 browser check",
  "review_comment_message": "Normal functional acceptance on a disposable copy."
}
```

For B11 repeat this exact body. If the ID was already used in the current copy,
record that and use a fresh ID for a new scenario; do not delete existing rows.
Expand POST /orders/{order_id}/payments, click **Try it out**, enter the same
order ID in the path field and execute:

```json
{"payment_type":"voucher","payment_installments":0,"payment_value":"12.34"}
```

For B13 use -0.01 only after the successful request has been recorded. Do not
retry a successful payment merely to take another screenshot: repeated valid
payment requests legitimately create additional records. Stop if the state no
longer matches the expected one-payment delta; report the actual state.

## Evidence and cleanup

The completed evidence directory is:

```text
local-results/member6/stage5/browser/e5b1ad2e481840e4b550a76c2ef55810/
```

It contains session.json (commands, source, URLs and copy), browser-version.json,
browser-results.json (15 passes and an empty page_errors list), all 15 PNGs,
browser-trace.zip, real server/browser logs, before/after order and Analytics
JSON, database-before.json, database-after.json and cleanup.json. The local
entrypoint file is local-results/member6/stage5/latest-browser-run.txt.
The actual local orchestration files are stage5/browser_session.py and
stage5/browser_checks.cjs; they are evidence tools, not application changes.

The 15 browser scenarios are reported separately from the historical 135 pytest
passes. The five deselected security tests remain PENDING; none was run here.
No new functional defect was reproduced in this scope. Absence of business
write forms is an explicit interface limitation, not a completed frontend feature.
Cross-browser/mobile/accessibility and final merged-version acceptance were not
performed. Initial connection/install blockers are retained in the evidence.

For any future run, stop the two server processes after verification. Close connections, remove
only the exact database successfully created by this session, and compare the
protected original DBs to their initial state. Keep logs and screenshots. Never
bulk-drop by prefix or delete an existing unknown DB. If verification is handed
to the user, the session remains open until the operator records cleanup.
The completed run has cleanup.json confirming owned_database_removed,
servers_stopped and protected_state_unchanged are all true. The old URLs are
not currently serving this test session; future recording should use saved
screenshots, or arrange a separate explicitly isolated demonstration session.
