# Member 6 test plan

Review date: 2026-12-04 (Asia/Shanghai). Local base revision:
`1b4680028255b51687abe28af6b91c90a4af0fa9`, branch `member6-testing`.
This assessment covers the local checkout; remote branches were not fetched.

## Available implementation

- M1: ten-table PostgreSQL schema, constraints, indexes and SQL checks.
- M2: CSV layout dictionary, profiler, importer, verifier and import regression test.
- M5: analytics views, queries, evaluation scripts and 14 collected test cases.
- PENDING: M3/M4 application code. No FastAPI app, router, ASGI entry point,
  HTTP contract or frontend is present in this checkout.
- No local full CSV dataset or `olist_m5_bench` database is available.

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

## Environment setup and reproducible execution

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
.venv/bin/python -m pytest tests/test_api_db.py -v -ra --junitxml=local-results/member6/db-tests.xml
.venv/bin/python -m pytest tests/test_api_db.py tests/test_m2_import.py -v -ra --junitxml=local-results/member6/regression-tests.xml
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
.\.venv\Scripts\python.exe -m pytest tests/test_api_db.py -v -ra --junitxml=local-results/member6/db-tests.xml
.\.venv\Scripts\python.exe -m pytest tests/test_api_db.py tests/test_m2_import.py -v -ra --junitxml=local-results/member6/regression-tests.xml
```

If PowerShell blocks activation, skip activation and keep using the explicit
`.\.venv\Scripts\python.exe` commands above. Activation is convenient, not required.
Do not weaken system execution policy merely to run these tests.

### Dependencies and connection settings

`requirements-m6.txt` includes the unchanged `requirements-m2.txt` and adds
`pytest==9.2.0`. The current M6 test imports pytest and psycopg2 plus Python's
standard library. Psycopg2 is supplied by `psycopg2-binary==2.9.10` in the M2 file;
pandas is inherited from that required shared file. No new API packages are
needed. Transitive dependencies are resolved by pip; they are not a complete
cross-platform lockfile. FastAPI/httpx/requests/uvicorn are not M6 requirements.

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
separate full-data database. The latest clean-environment results and independent
review evidence are in [test_results.md](test_results.md) and
[quality_review.md](quality_review.md).

## HTTP coverage: PENDING

Do not invent route names, request fields or exact HTTP codes before integration.
After M3/M4 provide their app and contract, use their real application with a test
database dependency override. Check responses and database effects independently.

| Scenario | Planned verification | Status |
| --- | --- | --- |
| SQL injection | Send quote, boolean, UNION and statement payloads through actual ID/filter inputs; no expanded results, schema damage or leaked DB error | PENDING |
| Duplicate review | Confirm M3's API rule; submit same pair twice; verify agreed response and stored rows; verify other review cases against that contract | PENDING |
| Negative payment | Submit -0.01/-1 and attempt updates where supported; agreed validation error; no added payment or changed total; test zero | PENDING |
| Missing order | Unknown well-formed order ID for reads/writes; agreed missing-resource response; no orphan/partial rows | PENDING |
| Product lookup | Known/missing IDs and supported filters; compare response fields/prices/category and ordering/pagination to seeded DB truth | PENDING |
| Order lookup | Verify buyer, status, items, split payments, reviews and totals, including orders with no children | PENDING |
| Transaction failure | Fail a later write; check all related changes roll back and connection remains usable | PENDING |

Also agree concurrent duplicate-review/payment sequencing behavior with M3.
Database parameter-binding tests do not establish that future routes bind inputs.

## Submission checks

- DONE: local branch, clean initial workspace, ignored/untracked virtual environment,
  dependency imports, dependency consistency, schema initialization and M6/M2 tests.
- DONE: M6 dependency manifest, installation instructions, five English M6 documents
  and real local XML evidence; see the dated results for each environment.
- PENDING: run M5's 14 cases on the full snapshot with installed analytics views.
  Do not replace their expected full-dataset counts with the synthetic fixture.
- PENDING: application launch command, API tests, frontend integration, group video
  and final group report/readme checks after owners deliver them.
- User review is required before pushing or merging. No push or merge was performed.
