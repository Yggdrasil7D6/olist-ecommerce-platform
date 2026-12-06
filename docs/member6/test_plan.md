# Member 6 test plan

## Stage 5 continuation (2026-12-06)

Browser acceptance on the unchanged pinned M3 snapshot has now completed:
15 normal functional scenarios passed using a new full-data DB copy, actual
Chrome pages and Swagger POST controls. Commands, exact actions, screenshots,
scope boundaries and cleanup evidence are in [browser_acceptance.md](browser_acceptance.md).
The historical 135-pass regression was not repeated. Five security cases remain
PENDING. Final merged-version regression remains PENDING because the checked
main does not yet contain the integrated app. Four checkpoints, including
11bdf77, remain intact. See [submission_checklist.md](submission_checklist.md)
for final-version, report/video and official course-requirement coordination.

All local-results/ references and path-pointer commands below document the
original test machine. Those ignored records are not installed by git clone.
For teammate setup, use the installation instructions below, obtain the pinned
source archive and set source/environment variables to your own directories.
The separate handoff ZIP contains indexed evidence copies; it is not an
application installation or a replacement for configuring a disposable DB.

## Stage 4: recorded functional acceptance scope (2026-12-06)

Pinned integrated source: M3 branch m3-write-transactions at
`0aa7dd8b5eec206633ca5c1d23341ba1374a5559`, independently resolved from GitHub.
Source: [official exact-commit archive](https://codeload.github.com/Yggdrasil7D6/olist-ecommerce-platform/tar.gz/0aa7dd8b5eec206633ca5c1d23341ba1374a5559).
Observed archive SHA-256:
`3eb84474e3cae7291017f01f3521c803795e92acd920a6a699881cb0a61d479b`.
The source is under ignored local-results/member6/stage4/m3-source and is not a
branch merge. Checkpoints 7d57803, ac91830 and f574a96 remain preserved.
No M3-Submission.zip or M6-Handoff.md was supplied for comparison.

The user narrowed this stage to conventional software functionality, database
constraints, commits/rollbacks and concurrency. Do not execute the security
payload tests excluded below. Broader security acceptance is PENDING under that
scope restriction; no attempt to circumvent a restriction is authorized.
Historical results predating the scope change are retained, not relabeled as the
current functional run. Only the selected functional cases support this decision.

### Source, fixture and environment review

- backend/main.py includes both the read routers and writes_router.
- M4 products.py, orders.py, analytics.py and runtime requirements match b012cc4;
  the shared NUL pattern remains present. The four previous NUL regression cases
  pass in the functional suite, preserving M6-M4-001 closure.
- M1/M2/M5 executable files, schema/views and existing M2/M5 tests are unchanged.
  Only docs/member2/report_section.md differs in prose; it was not modified by M6.
- M3's module fixture creates an olist_m3_test_UUID database, installs original
  schema/views, truncates only its own payment/review tables per case, closes its
  connection and drops only that generated database. OLIST_TEST_ADMIN_DB is required.
- The existing M4-compatible venv satisfies M3's runtime/test requirements;
  pip check passed. No dependency installation or requirements-m6 change was needed.

### File organization and exact API contract

Keep all 75 original M6 cases in tests/test_api_db.py. Its six GET route-name and
GET-only assertions remain intact; the OpenAPI test additionally requires exactly
two POST paths: /reviews and /orders/{order_id}/payments. The full set of eight
paths and both POST-only method sets are asserted. This is contract expansion,
not a deletion or weakening of the original read checks.

M3's unchanged tests/test_write_transactions.py is run from its pinned snapshot.
M6's separate tests/test_write_acceptance.py adds independent acceptance coverage:

| M6-added functional area | Collected functional cases | Purpose |
| --- | ---: | --- |
| Strict JSON types / remaining validation fields | 13 | Reject Boolean/string/float scores or installments, NUL text/path values, timezone-aware answer time and missing amount without changing seeded rows |
| Repeated normal payments / optional review text | 1 | Identical valid payments append with different server sequences; empty optional strings and null answer time round-trip |
| Real order-lock wait | 1 | Observe actual blocking, release a preceding writer's commit, require fresh maximum + 1 and closed request connection |
| Mixed normal concurrent requests | 1 | Four payments and four duplicate-review submissions remain consistent and update reads/analytics correctly |
| Full-snapshot copy E2E | 1 | Commit normal review/payment on an owned full-data copy; verify detail, buyer/month/review aggregates and unaffected sales/status; reject invalid requests without residual business changes |
| Total new functional cases | 17 | All selected cases passed |

One previously authored new security-payload case remains in source but is not
executed in the functional run. M3 already covers duplicate-pair boundaries,
negative/zero/maximum amounts, exact decimal JSON tokens, missing orders, deferred
commit failure/recovery, separate concurrent review and payment requests. Those
32 tests remain M3's work; M6's contribution is independent execution.

### Functional run configuration

Use the existing isolated interpreter recorded under stage3, without changing the
working .venv. OLIST_M4_ROOT and PYTHONPATH must point to the same integrated source
so M3 and M6 import the identical backend.main:app. Example equivalent command:

```sh
M6_API_ENV=$(cat local-results/member6/stage3/backend-environment-path.txt)
M3_SOURCE=$(cat local-results/member6/stage4/source-path.txt)
export OLIST_M4_ROOT="$M3_SOURCE" PYTHONPATH="$M3_SOURCE"
export PGHOST=/tmp PGPORT=5432 PGUSER=your_test_role PGDATABASE=olist_m5_bench OLIST_TEST_ADMIN_DB=postgres
M6_RUN_DIR="local-results/member6/retests/$(date +%Y%m%dT%H%M%S)"
mkdir -p "$M6_RUN_DIR"
export OLIST_M6_EVIDENCE_DIR="$M6_RUN_DIR"
"$M6_API_ENV/bin/python" -m pytest tests/test_api_db.py "$M3_SOURCE/tests/test_write_transactions.py" tests/test_m2_import.py tests/test_analytics.py tests/test_write_acceptance.py -k 'not test_parameterized_sql_treats_payload_as_data and not test_injection_payloads and not test_sql_payloads_are_saved_as_literal_values' -v -ra --tb=short --junitxml="$M6_RUN_DIR/functional-regression.xml" > "$M6_RUN_DIR/functional-regression.log" 2>&1
```

This selection excludes 1 DB binding test, 3 read-API payload cases and 1 new
write-payload case: 5 deselected, not skips or passes. Original expected base 122
minus 4 excluded existing cases gives 118, plus 17 new functional cases = 135.
The actual latest run passed 135 plus five M2 subtests in 17.72s, with zero
failures/errors/skips. The 32-case M3-only run and focused debug runs overlap
this scope and must not be accumulated as extra independent tests.

The exact excluded groups are tests/test_api_db.py::test_parameterized_sql_treats_payload_as_data
(1 original DB case), tests/test_api_db.py::TestM4ReadAPI::test_injection_payloads
(3 original parameterized read cases), and
tests/test_write_acceptance.py::test_sql_payloads_are_saved_as_literal_values
(1 newly authored stage-4 case). The fifth exclusion is not missing from the old
75-case count: it comes from the new file. Full source collection is 122+18=140;
selected scope is 140-5=135. The results report preserves the per-file audit table.

### Data isolation and remaining scope

The small M6 fixtures are fresh UUID databases. The full E2E fixture creates
olist_m6_full_UUID using CREATE DATABASE ... TEMPLATE olist_m5_bench, then closes
its connections and drops only the database whose creation succeeded. No force
drop or prefix-wide cleanup exists. The source must be available without active
clients for template cloning; do not disconnect others or overwrite an existing DB.
The full source snapshot is never a write target. Full-copy evidence, including
before/after HTTP results, is saved under OLIST_M6_EVIDENCE_DIR when configured.
The original CSV comparison and protected database snapshot checks passed before
and after execution; all nine views remain present and unchanged.

Current functional acceptance passes for this exact unmerged source. Broader
security tests remain PENDING/out of scope. Final merged-commit regression,
frontend/browser acceptance, group video/report and final submission checks
remain to be coordinated. No commit, push or merge is authorized by this plan.

## Earlier stages (historical records)

## Stage 3: verified baseline (historical)

M4 fix `b012cc4e7ac0ac96eb1f0fb45f6f82f3d40c0925` was independently retested.
Original three NUL cases passed with unchanged assertions (0.45s). One new
`test_order_id_nul_input_rejected` case asserts HTTP 422 plus the pattern-error
location for `/orders/o1%00`. Current read-API count is 57 (original 56 + 1).
Full regression passed 90 top-level items plus five M2 subtests in 11.55s,
with zero failures, errors or skips. M6-M4-001 is VERIFIED / CLOSED for this SHA.
The stage-2 OPEN/failed entries below are historical evidence, not current status.

The exact fixed source was downloaded from
[official GitHub codeload](https://codeload.github.com/xqw111111/olist-ecommerce-platform/tar.gz/b012cc4e7ac0ac96eb1f0fb45f6f82f3d40c0925).
Its observed SHA-256 is
`01b0de32bb04eb8e82bd8aeaa1b35783d19680eadf86113b7c108a7f395461ad`.
It is isolated under `local-results/member6/stage3/m4-source/`; old snapshots,
logs and tests remain preserved. Backend dependencies did not change, so the
existing isolated environment was reused without installation. The dataset and
olist_m5_bench were reused without download or recreation.

Actual commands and per-case HTTP responses are recorded in
[test_results.md](test_results.md). To select this verified source/environment,
use the generated stage3 path files, or set OLIST_M4_ROOT to your own independently
verified extraction of the same SHA. Windows uses the same SHA and parameters;
Windows execution is still not claimed as independently tested.

```sh
M6_API_ENV=$(cat local-results/member6/stage3/backend-environment-path.txt)
export OLIST_M4_ROOT=$(cat local-results/member6/stage3/backend-source-path.txt)
export PGHOST=/tmp PGPORT=5432 PGUSER=your_test_role PGDATABASE=olist_m5_bench OLIST_TEST_ADMIN_DB=postgres
# For a future actual run, choose a fresh evidence directory rather than overwriting stage3.
M6_FUTURE_RUN="local-results/member6/retests/$(date +%Y%m%dT%H%M%S)"
mkdir -p "$M6_FUTURE_RUN"
"$M6_API_ENV/bin/python" -m pytest tests/test_api_db.py tests/test_m2_import.py tests/test_analytics.py -v -ra --tb=short --junitxml="$M6_FUTURE_RUN/full-regression.xml" > "$M6_FUTURE_RUN/full-regression.log" 2>&1
```

Do not repeatedly run the unchanged verified revision without a new reason.
M3 duplicate-review/write-payment validation, write rollback and concurrency,
the eventual merged app, browser/frontend and final submission checks remain
PENDING. M4's business fix is M4's contribution; M6 supplies defect detection,
reporting, independent retesting and regression coverage. M2/M5 authored their
existing tests, which M6 independently ran.

## Stage 1/2 setup and recorded coverage (historical baseline)

Review date: 2026-12-04 (Asia/Shanghai). Local base revision:
`1b4680028255b51687abe28af6b91c90a4af0fa9`, branch `member6-testing`.
Stage 1 is protected by authorized local checkpoint `7d57803`. Stage-2 remote
inspection confirmed main at the base revision above and M4 PR #3 still open at
`06b58699d8c6a627eb4474d8980151877a7456f1`. Git fetch attempts failed to connect to
github.com, including HTTP/1.1 retries. The exact M4 commit was instead downloaded
from official GitHub codeload into an ignored independent source directory.
No branch merge or worktree integration was performed. M3 has no PR in the checked
repository; this does not establish the state of private/unpublished M3 work.

## Available implementation

- M1: ten-table PostgreSQL schema, constraints, indexes and SQL checks.
- M2: CSV layout dictionary, profiler, importer, verifier and import regression test.
- M5: analytics views, queries, evaluation scripts and 14 collected test cases.
- M4: read API and frontend available in the pinned PR snapshot, not merged into
  this branch. Actual entry point is `backend.main:app`.
- M3: review/payment write API and write transaction contracts remain PENDING.
- Full Olist v2 CSVs are now preserved in ignored `data/raw/`, with archive SHA-256
  matching README. `olist_m5_bench` holds the verified full import and nine views.

## Database coverage completed

Use `tests/test_api_db.py` with real PostgreSQL and minimal synthetic records.
No full CSV download is needed. Despite its requested filename, this file currently
tests the database layer, not HTTP endpoints.

| Function | Cases | Expected result |
| --- | ---: | --- |
| `test_foreign_keys` | 8 | Every schema FK rejects an unknown parent with SQLSTATE 23503 and the exact constraint; original references survive |
| `test_order_items_composite_primary_key` | 1 | Duplicate pair rejected with 23505; same order/different line and different order/same line accepted |
| `test_negative_payment_rejected` | 4 | Inserts and updates at -0.01 and -1.00 rejected with 23514; zero accepted; existing payment preserved |
| `test_empty_database_rebuild` | 1 | Original DDL works in two independently empty databases; columns, constraints and indexes match; ten tables, eight statuses, no business rows |
| `test_duplicate_review_rejected` | 1 | Duplicate review/order pair rejected; same review on another order and another review on the same order accepted |
| `test_transaction_rollback_preserves_data` | 1 | Negative payment rolls back its preceding valid order insert; committed baseline survives |
| `test_parameterized_sql_treats_payload_as_data` | 1 | Three injection strings return no matching order and leave the table/data intact using psycopg2 binding |
| `test_original_schema_checks` | 1 | Unmodified M1 SQL emits seven PASS notices and rolls back its business fixtures |
| Total | 18 | All assertions must pass; connection problems are errors, not skips |

The FK cases update an existing valid child row for each of the eight references.
The M1 script and M2 regression additionally exercise missing-parent inserts.
Negative currency cases are representable at numeric(12,2) precision. Sub-cent
validation belongs to the importer/API contract and is not claimed here.

## Stage-1 database environment setup

The following setup remains valid for DB tests. The current M6 manifest also
includes the reviewed M4 backend versions and httpx for stage 2. Use the separate
environment described below to avoid changing the existing working `.venv`.

Validated versions: Python 3.12.10 and PostgreSQL 16.16. Use Python 3.12 and
PostgreSQL 16 for reproduction; other versions have not been validated here.
Windows instructions are provided, but this M6 release was executed on macOS ARM64.

Run all commands from the cloned repository root. For a new checkout, create a
virtual environment as below. If `.venv` already exists, skip creation and activate
it instead; do not delete or overwrite an existing environment.

### macOS / Linux shell

```sh
python3.12 -m venv .venv
source .venv/bin/activate
.venv/bin/python -m pip install -r requirements-m6.txt
.venv/bin/python -m pip check
export PGHOST=/tmp
export PGPORT=5432
export PGUSER=your_test_role
export OLIST_M6_ADMIN_DB=postgres
export OLIST_TEST_ADMIN_DB=postgres
unset OLIST_TEST_PROMPT
.venv/bin/python -m pytest tests/test_api_db.py -k 'not TestM4ReadAPI' -v -ra --junitxml=local-results/member6/db-tests.xml
.venv/bin/python -m pytest tests/test_api_db.py tests/test_m2_import.py -k 'not TestM4ReadAPI' -v -ra --junitxml=local-results/member6/regression-tests.xml
```

Replace `your_test_role` with your own PostgreSQL role. `/tmp` is the tested
Postgres.app socket directory; other installations may use a different directory.
For a TCP server, set `PGHOST=localhost` or its actual hostname instead.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -r requirements-m6.txt
.\.venv\Scripts\python.exe -m pip check
$env:PGHOST = "localhost"
$env:PGPORT = "5432"
$env:PGUSER = "your_test_role"
$env:OLIST_M6_ADMIN_DB = "postgres"
$env:OLIST_TEST_ADMIN_DB = "postgres"
Remove-Item Env:OLIST_TEST_PROMPT -ErrorAction SilentlyContinue
.\.venv\Scripts\python.exe -m pytest tests/test_api_db.py -k 'not TestM4ReadAPI' -v -ra --junitxml=local-results/member6/db-tests.xml
.\.venv\Scripts\python.exe -m pytest tests/test_api_db.py tests/test_m2_import.py -k 'not TestM4ReadAPI' -v -ra --junitxml=local-results/member6/regression-tests.xml
```

If PowerShell blocks activation, skip activation and keep using the explicit
`.\.venv\Scripts\python.exe` commands above. Activation is convenient, not required.
Do not weaken system execution policy merely to run these tests.

### Dependencies and connection settings

`requirements-m6.txt` includes the unchanged `requirements-m2.txt` and adds
`pytest==9.2.0`. The current M6 test imports pytest and psycopg2 plus Python's
standard library. Psycopg2 is supplied by `psycopg2-binary==2.9.10` in the M2 file;
pandas is inherited from that required shared file. Stage 2 additionally declares
M4's actual FastAPI 0.115.12, uvicorn 0.34.3 and pydantic >=2,<3, plus tested
httpx 0.28.1 for TestClient. Requests is not required. Transitive dependencies are
resolved by pip; the manifest is not a complete cross-platform lockfile.

| Setting | Meaning |
| --- | --- |
| `PGHOST` | Socket directory or TCP hostname; M6 defaults to `/tmp`, so Windows must set a hostname |
| `PGPORT` | Server port; M6 defaults to 5432 |
| `PGUSER` | Test role; M6 defaults to the OS username, which may differ from your database role |
| `OLIST_M6_ADMIN_DB` | Existing maintenance database used to create M6 disposable databases; default `postgres` |
| `OLIST_TEST_ADMIN_DB` | Existing maintenance database for M2; setting it enables M2's integration test, otherwise that test is skipped |
| `OLIST_TEST_PROMPT` | Optional M2-only password prompt when set to `1`; leave unset when running the combined suite with a password file |
| `PGPASSFILE` | Optional path to a private libpq password file |

These tests select their target database names explicitly; `PGDATABASE` does not
select an application database for them. The maintenance databases must already
exist. No pre-created `olist_test` database, CSV dataset or API is needed to run
this scoped suite. The role must have LOGIN, CONNECT on the maintenance database,
and CREATEDB (or equivalent administrative rights). Ask your database administrator
for a local test role with these rights if necessary; the tests do not grant them.

### Password safety

The validated local socket connection needs no password. If your server requires
one, use libpq's private password file: `~/.pgpass` on macOS/Linux or
`%APPDATA%\postgresql\pgpass.conf` on Windows, or select one using `PGPASSFILE`.
Its format is `hostname:port:database:username:password`. Random test databases
need a matching database field, normally `*` for the selected test server/role.
Restrict the entry to the intended host, port and role. On macOS/Linux set file
permissions to 0600; on Windows restrict access to your own account.

To select an existing private password file, use `export PGPASSFILE=/path/to/private/file`
on macOS/Linux or `$env:PGPASSFILE = "C:\private\pgpass.conf"` in PowerShell,
replacing the example path with your actual private file location.

Keep password files outside the repository. Do not place real passwords in these
commands, requirements, source files, screenshots or reports. Both suites use
libpq's password lookup. The M2 interactive prompt alone does not configure M6.
Never disable certificate verification to resolve a download or connection error.

### Isolation and cleanup

Each case creates a UUID-named `olist_m6_test_*` database from `template0`.
Cleanup closes its connection and drops only the database successfully created by
that invocation. Rebuild uses two fresh databases, never a destructive reset of
`olist_test`. Each schema application runs the unchanged `db/schema.sql` including
its BEGIN/COMMIT. Fixtures commit only inside the disposable databases; test work
rolls back on exit. Expected failures use savepoints so later assertions can run.
Administrative connections use autocommit for CREATE/DROP DATABASE.

M2 creates and cleans its own `olist_m2_test_*` database. Cleanup runs on normal
completion and test failures. A killed process, machine shutdown or server outage
can prevent cleanup: inspect the exact database name and ownership before manual
recovery; never bulk-delete databases by prefix. Use a local test server.

The rebuild snapshot includes character length, numeric precision/radix/scale,
timestamp precision, underlying types, identity and generated-column metadata,
and collation. Assertions explicitly check two-character state fields,
numeric(12,2) money fields, timestamp precision and GENERATED ALWAYS identity
fields, in addition to all original checks and cross-database snapshot equality.

### Common connection problems

| Symptom | Action |
| --- | --- |
| Socket file missing / connection refused | Start PostgreSQL; verify host/socket directory and port in Postgres.app or pgAdmin; use TCP on Windows |
| Role does not exist / peer authentication failed | Set `PGUSER` to an existing role; check that server's authentication policy with its administrator |
| Password authentication failed / no password supplied | Verify the private password file, host/port/role and wildcard database entry; check permissions; do not print the password |
| Maintenance database does not exist | Set `OLIST_M6_ADMIN_DB` and `OLIST_TEST_ADMIN_DB` to an existing maintenance database |
| Permission denied to create database | Use a test role with CREATEDB; do not replace the tests with writes to a shared application database |
| Operation not permitted in the Codex sandbox | Request local database socket permission; no schema or authentication change is needed |
| M2 is skipped | Set `OLIST_TEST_ADMIN_DB` explicitly and rerun; a skipped M2 test is not a passing regression |
| Pip DNS/network/SSL error | Check network/VPN and trusted certificates; report the actual error, retry with required network permission, and keep certificate verification enabled |

Run the scoped commands above rather than bare `pytest`: M5's tests need their
separate full-data database and API tests need the M4 source. The latest results and independent
review evidence are in [test_results.md](test_results.md) and
[quality_review.md](quality_review.md).

## Stage-2 API and full-snapshot execution

### Exact source used for the recorded run

M4 PR #3 was tested at commit
`06b58699d8c6a627eb4474d8980151877a7456f1` from
`xqw111111/olist-ecommerce-platform`. Official source archive:
[pinned GitHub codeload archive](https://codeload.github.com/xqw111111/olist-ecommerce-platform/tar.gz/06b58699d8c6a627eb4474d8980151877a7456f1).
The observed archive SHA-256 is
`0ffca9702a2d873f4b5644e687abc74cc87ba95003040c18a2911ec9d45d0164`.
The original downloaded archive, extracted source and source hashes are retained
in ignored `local-results/member6/stage2/`. They are not committed backend code.

On another machine, acquire that exact source into a new empty local directory,
without modifying the M6 checkout. For macOS, these commands prepare a source
copy only; do not repeat tests on the unfixed revision merely for another result:

```sh
M6_SOURCE_DIR=$(mktemp -d)
curl --http1.1 --fail --location --connect-timeout 10 --max-time 120 --output "$M6_SOURCE_DIR/m4.tar.gz" 'https://codeload.github.com/xqw111111/olist-ecommerce-platform/tar.gz/06b58699d8c6a627eb4474d8980151877a7456f1'
shasum -a 256 "$M6_SOURCE_DIR/m4.tar.gz"
# Stop unless the digest equals the recorded value above.
tar -xzf "$M6_SOURCE_DIR/m4.tar.gz" -C "$M6_SOURCE_DIR"
export OLIST_M4_ROOT="$M6_SOURCE_DIR/olist-ecommerce-platform-06b58699d8c6a627eb4474d8980151877a7456f1"
```

On Windows, download the same URL with `curl.exe`, verify using
`Get-FileHash -Algorithm SHA256`, extract into a new empty directory, and set
`$env:OLIST_M4_ROOT` to the extracted directory containing `backend/main.py`.
Keep certificate verification enabled. The original evidence's backend/source
path files are local conveniences, not prerequisites for another machine.

### Dependency isolation and recorded test scope

M4's pins differ from the original installed FastAPI 0.165.1 and uvicorn 0.55.0.
Do not downgrade that environment. Create another venv in a private temporary
directory (or an appropriately ignored directory). On macOS, for example:

```sh
M6_API_ENV=$(mktemp -d)
.venv/bin/python -m venv "$M6_API_ENV"
"$M6_API_ENV/bin/python" -m pip install -r requirements-m6.txt
"$M6_API_ENV/bin/python" -m pip check
export OLIST_M4_ROOT=/absolute/path/to/the/reviewed/m4/source
export PGHOST=/tmp PGPORT=5432 PGUSER=your_test_role
export PGDATABASE=olist_m5_bench OLIST_TEST_ADMIN_DB=postgres
"$M6_API_ENV/bin/python" -m pytest tests/test_api_db.py tests/test_m2_import.py tests/test_analytics.py -v -ra --tb=short --junitxml=local-results/member6/stage2/integrated-tests.xml
```

Windows: create a separate venv using `py -3.12 -m venv` and an unused local path;
use its `Scripts\python.exe`. Set `$env:OLIST_M4_ROOT`, `$env:PGHOST="localhost"`,
`$env:PGPORT`, `$env:PGUSER`, `$env:PGDATABASE="olist_m5_bench"` and
`$env:OLIST_TEST_ADMIN_DB="postgres"` in PowerShell, then pass the same pytest
arguments. Windows stage-2 execution has not been tested here.

`OLIST_M4_ROOT` must contain the reviewed `backend/main.py`; after M4 is merged,
it can be omitted if the backend is in this checkout. A configured invalid path
fails setup. An unavailable, unconfigured backend explicitly skips API cases;
such skips are not successful stage-2 validation. The executed stage-2 run had
zero skips. Tests do not substitute database results or backend cursors.
`monkeypatch` is used only to set/restore environment settings.

Each API case owns a fresh DB with real schema/views and adversarial synthetic
records: one buyer across two customer IDs, an unrelated buyer, missing children,
three items/two payments/two reviews on one order, NULL category, untranslated
category, unpriced product, zero price and multiple historical prices. Fixture
settings point the unchanged M4 connection code at that DB. After each case,
all table rows and sequence values are compared to the seeded baseline. One test
temporarily renames a view in its owned DB and restores it to check missing-view
handling. The driver readonly transaction also rejects an attempted UPDATE.
The full `olist_m5_bench` is never an API fixture target.

| M6-written API function | Cases | Goal |
| --- | ---: | --- |
| `test_health_and_openapi` | 1 | Liveness, six actual GET paths and absence of unsupported sort parameter |
| `test_product_filters` | 10 | Category, literal/case-insensitive keyword, historical minimum price, NULL/unpriced/zero and combined filters |
| `test_categories` | 1 | Compare category keys and labels to actual DB query |
| `test_product_pagination` | 4 | Stable boundaries, offsets, has_more and documented upper bounds |
| `test_invalid_parameters` | 21 | Actual 422 contracts for numeric, length, range, missing-ID and nonfinite inputs |
| `test_customer_order_history` | 1 | Persistent buyer identity, independent DB expected results and pagination |
| `test_missing_buyer_and_order` | 1 | Empty buyer history and exact order 404 |
| `test_order_details` | 3 | All response fields and separately associated children, including empty arrays |
| `test_analytics_matches_views` | 2 | Every analytics section matches documented M5 view projections; headline matches raw table totals |
| `test_injection_payloads` | 3 | Each payload exercises product category/keyword, buyer and order path; no expanded results or mutations |
| `test_database_connection_failure` | 1 | Real unavailable DB produces generic 503 across five DB-backed paths |
| `test_missing_analytics_view` | 1 | Actual missing relation produces documented analytics 503 |
| `test_read_cursor_enforces_readonly` | 1 | PostgreSQL readonly/repeatable-read configuration and rejected write |
| `test_unsupported_write_methods` | 3 | POST produces 405 without mutation; does not test future M3 writes |
| `test_nul_input_rejected` | 3 | Strict 422 safety requirement for invalid text; currently FAILS with 500 (M6-M4-001) |
| Total | 56 | 53 passed, 3 failed in current M4 revision |

M3 duplicate-review, negative-payment writes, missing-order writes, concurrency
and write-transaction API cases remain PENDING. DB-level checks already passing
do not validate those future handlers.

### Retest gate after an M4 fix

M6-M4-001 remains OPEN, owned by M4. Wait for a corrected exact commit before
running these tests again. Acquire that new revision separately and update
`OLIST_M4_ROOT`; preserve the original 06b5869 source and stage-2 evidence.
Review new backend requirements before reusing or creating an isolated venv.
Record the corrected commit and source archive checksum in the new run evidence.

With `M6_API_ENV`, `OLIST_M4_ROOT`, database variables and the corrected source
configured, use a fresh directory for each actual retest:

```sh
M6_RETEST_DIR="local-results/member6/retests/$(date +%Y%m%dT%H%M%S)"
mkdir -p "$M6_RETEST_DIR"
"$M6_API_ENV/bin/python" -m pytest tests/test_api_db.py::TestM4ReadAPI::test_nul_input_rejected -v -ra --junitxml="$M6_RETEST_DIR/nul-regression.xml" > "$M6_RETEST_DIR/nul-regression.log" 2>&1
# Inspect the exit status and log. Keep failures as failures; do not alter assertions.
"$M6_API_ENV/bin/python" -m pytest tests/test_api_db.py tests/test_m2_import.py tests/test_analytics.py -v -ra --tb=short --junitxml="$M6_RETEST_DIR/integrated-tests.xml" > "$M6_RETEST_DIR/integrated-tests.log" 2>&1
```

These are future commands, not new executed results. Windows can use
`Get-Date -Format yyyyMMddTHHmmss`, a new directory and the isolated
`Scripts\python.exe` with the same targets/report names. Close the defect only
after actual corrected-revision results are reviewed.

For full-data M5 regression, use the version-2 archive linked in README and check
its SHA-256 before extraction. Preserve source files; create `olist_m5_bench`
only if absent, use original `db/schema.sql`, run the original importer with
`--keep-untranslated`, then the verifier and `db/analytics_views.sql`. If the DB
already exists, inspect and verify it; never reinitialize or delete it blindly.

```sh
PGHOST=/tmp PGPORT=5432 PGUSER=your_test_role .venv/bin/python scripts/import_olist.py --database olist_m5_bench --data-dir data/raw --keep-untranslated --receipt local-results/member6/stage2/full-import.json
PGHOST=/tmp PGPORT=5432 PGUSER=your_test_role .venv/bin/python scripts/verify_olist.py --database olist_m5_bench --data-dir data/raw
PGHOST=/tmp PGPORT=5432 PGUSER=your_test_role PGDATABASE=olist_m5_bench .venv/bin/python -m pytest tests/test_analytics.py -v -ra --junitxml=local-results/member6/stage2/m5-tests.xml
```

The first command requires freshly created schema/tables; use the original
schema/view SQL files through psycopg2 or psql as in README. M5 wrote these 14
tests. M6's contribution is independent local regression, not authorship.

## Submission checks

- DONE: local branch, clean initial workspace, ignored/untracked virtual environment,
  dependency imports, dependency consistency, schema initialization and M6/M2 tests.
- DONE: M6 dependency manifest, installation instructions, five English M6 documents
  and real local XML evidence; see the dated results for each environment.
- DONE: M5's 14 unchanged cases passed on the independently imported full snapshot.
- DONE: actual Uvicorn launch, OpenAPI inspection and read-only API tests; the
  full-data HTTP smoke also matched M4's sample and M5 headline totals.
- OPEN: M6-M4-001 malformed-input defect; see [bug_report.md](bug_report.md).
- PENDING: M3 write integration, frontend/browser regression, final group video
  and submission checks. No frontend/browser acceptance is claimed in this stage.
- Authorized checkpoint was committed locally; stage-2 changes remain uncommitted.
  User confirmation is required for further commits, pushing or merging.
