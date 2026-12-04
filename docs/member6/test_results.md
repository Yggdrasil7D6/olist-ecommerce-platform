# Member 6 observed test results

Date: 2026-12-04 (Asia/Shanghai). Base revision:
`1b4680028255b51687abe28af6b91c90a4af0fa9`; branch `member6-testing`.
These are M6-observed local results, distinct from other members' reports.
Stage 3 below is current. Stage-1 and stage-2 results remain preserved as history
and in checkpoint commits `7d57803` and `ac91830`.

## Stage 3: independent M4 fix verification (current)

Both checkpoints existed and member6-testing was clean at the start. PR #3 was
independently checked: still open, now at exact M4 fix
`b012cc4e7ac0ac96eb1f0fb45f6f82f3d40c0925`. The official codeload archive from
M4's fork was extracted into a new ignored stage3 directory; no branch was merged.
Archive SHA-256: `01b0de32bb04eb8e82bd8aeaa1b35783d19680eadf86113b7c108a7f395461ad`.
No full dataset was downloaded again, and no existing database was recreated.

Only backend/database.py, backend/products.py and backend/orders.py changed
between old and fixed snapshots. The shared pattern excludes NUL in category,
keyword, buyer and order path IDs. Function/model bodies and SQL were identical;
backend requirements were identical. The existing M4-compatible isolated Python
3.12.10 environment was reused; pip check passed and nothing was installed.

### Original three failures: focused retest

The actual subprocess used the existing isolated Python, new source path and
PGHOST=/tmp, PGPORT=5432, PGUSER=wyx, PGDATABASE=olist_m5_bench,
OLIST_TEST_ADMIN_DB=postgres, OLIST_M4_ROOT pointing at the fixed snapshot.
Equivalent shell commands using the recorded path files:

```sh
M6_API_ENV=$(cat local-results/member6/stage3/backend-environment-path.txt)
export OLIST_M4_ROOT=$(cat local-results/member6/stage3/backend-source-path.txt)
export PGHOST=/tmp PGPORT=5432 PGUSER=wyx PGDATABASE=olist_m5_bench OLIST_TEST_ADMIN_DB=postgres
"$M6_API_ENV/bin/python" -m pytest tests/test_api_db.py::TestM4ReadAPI::test_nul_input_rejected -v -ra --junitxml=local-results/member6/stage3/original-nul-retest.xml
```

Observed: **3 passed, 1 warning in 0.45s**, 0 failures/errors/skips. This run was
performed before extending the test file, with byte-identical stage-2 test code.
Strict 422 assertions were preserved. Separate real-DB HTTP response capture
recorded the following results; this capture is not another collected test suite:

| Request | Actual status | Validation type / location |
| --- | ---: | --- |
| /products, keyword=NUL | 422 | string_pattern_mismatch / query.keyword |
| /products, category=NUL | 422 | string_pattern_mismatch / query.category |
| /orders, customer_unique_id=NUL | 422 | string_pattern_mismatch / query.customer_unique_id |
| /orders/o1%00 | 422 | string_pattern_mismatch / path.order_id |

The response-capture harness seeded a real disposable DB, exercised the actual
app and verified a normal /orders/o1 request also returned 200. It used no DB mock.

### Full regression with one new case

Added only `test_order_id_nul_input_rejected` (one top-level case). It asserts
422 and the path/order_id pattern error. The full prior module is preserved as
an identical prefix, including all original database and API assertions.

```sh
"$M6_API_ENV/bin/python" -m pytest tests/test_api_db.py tests/test_m2_import.py tests/test_analytics.py -v -ra --tb=short --junitxml=local-results/member6/stage3/full-regression.xml
```

Observed: **90 passed, 1 warning, 5 subtests passed in 11.55s**.
Failures: 0. Errors: 0. Skipped: 0.

| Authorship / scope | Passed |
| --- | ---: |
| M6 original database cases | 18 |
| M6 original read-API cases | 56 |
| M6 new order-ID NUL case | 1 |
| M2 existing importer case | 1 |
| M5 existing analytics cases | 14 |
| Total top-level | 90 |

Five M2 subtests are additional subtests within its one test. JUnit `tests=95`
includes them; there are 90 top-level testcase elements. The focused three cases
are repeated in the full suite and are not added again. The previous 89-item
baseline now passes; the increase to 90 is solely the new order-ID test.
The unchanged Starlette/AnyIO deprecation warning was already present in stage 2;
it is not a new failure or suppressed warning.

Normal product searches, filters, paging, category lookup, order details,
analytics/view agreement, injection payloads and readonly checks all passed.
No new business/compatibility defect was observed in the tested scope.
M4 authored the application fix; M6 authored the regression tests and performed
independent verification. Existing importer/analytics tests remain M2/M5's work.

### Data and evidence preservation

Original M2 CSV verification ran before and after regression: all ten tables
returned missing=0, extra=0. Existing olist_m5_bench retained its 1,550,932 rows
and all nine unchanged view definitions. Pre/post DB snapshots matched counts,
constraints, olist_test data and database names; no M6/M2 disposable DB remained.
Only this run's disposable DBs were created/cleaned. No existing DB was deleted.

New evidence under ignored `local-results/member6/stage3/` includes the exact
source archive, fixed-source-hashes.json, fix.diff, code-review.json, environment
check, original-nul-retest.xml/log, nul-http-responses.json, full-regression.xml/log,
verify-before.log, verify-after.log, database-before.json and database-after.json.
Original stage2 XML/log hashes were recorded before work and retained unchanged.
M6-M4-001 is now VERIFIED / CLOSED for b012cc4. M3 write APIs remain PENDING;
no M3 PR was found in the checked repository. No commit/push/merge was performed.

## Stage 2: historical results before the M4 fix

Remote checks confirmed main at the base SHA above, merged M5 PR #2, and open M4
PR #3 at `06b58699d8c6a627eb4474d8980151877a7456f1` in
`xqw111111/olist-ecommerce-platform`. No M3 PR was found. Git fetch over HTTP/1.1
failed to reach github.com. Official GitHub codeload supplied the exact M4 source
snapshot instead; no fetch success, branch merge or M4 business fix is claimed.
The source is outside versioned code in ignored `local-results/member6/stage2/`.

### Full data and M5 independent regression

No CSV/archive was found under Desktop, Downloads or Documents. The README's
Kaggle version-2 endpoint supplied the archive. SHA-256 was exactly
`967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784`.
Original ZIP is retained under `local-results/member6/stage2/olist-v2.zip`;
nine unmodified CSVs are in ignored `data/raw/`.

`olist_m5_bench` did not exist and was created from template0, UTF8. The unchanged
schema was applied via psycopg2. Original M2 commands were run with PGHOST=/tmp,
PGPORT=5432 and PGUSER=wyx:

```sh
.venv/bin/python scripts/import_olist.py --database olist_m5_bench --data-dir data/raw --keep-untranslated --receipt local-results/member6/stage2/full-import.json
.venv/bin/python scripts/verify_olist.py --database olist_m5_bench --data-dir data/raw
```

The wrapper supplied the environment above. Import committed 1,550,922 source
records; eight FK orphan counts were zero. The source comparison returned
missing=0 and extra=0 for all ten tables. Original `db/analytics_views.sql` was
then executed via psycopg2; all nine documented views exist.

| Table | Actual rows |
| --- | ---: |
| category_translation | 73 |
| customers | 99,441 |
| sellers | 3,095 |
| products | 32,951 |
| orders | 99,441 |
| order_items | 112,650 |
| order_payments | 103,886 |
| order_reviews | 99,224 |
| geolocation | 1,000,163 |
| order_statuses | 8 |
| Total stored | 1,550,932 |

The difference from source counts is the documented two untranslated category
keys and eight status seeds, not fabricated business data.

```sh
PGHOST=/tmp PGPORT=5432 PGUSER=wyx PGDATABASE=olist_m5_bench .venv/bin/python -m pytest tests/test_analytics.py -v -ra --junitxml=local-results/member6/stage2/m5-tests.xml
```

Observed: **14 passed in 5.51s**, 0 failures, 0 errors, 0 skips. These tests were
written by M5; M6 independently ran them on PostgreSQL 16.16 / Python 3.12.10.
This does not repeat or validate M5's historical performance benchmark timings.

### M4 backend and M6 API regression

A separate Python 3.12.10 venv was installed using updated requirements-m6.txt
and the pinned snapshot's backend/requirements.txt. Pip check passed. Observed
versions include FastAPI 0.115.12, uvicorn 0.34.3, pydantic 2.14.4, Starlette 0.46.2,
httpx 0.28.1, pytest 9.2.0 and psycopg2 2.9.10. The original `.venv` was not changed.
The ignored path files are `backend-environment-path.txt` and
`backend-source-path.txt` under the stage2 evidence directory.

Actual pytest subprocess arguments were equivalent to the following shell form
(the path variables are read from those generated path files):

```sh
M6_API_ENV=$(cat local-results/member6/stage2/backend-environment-path.txt)
export OLIST_M4_ROOT=$(cat local-results/member6/stage2/backend-source-path.txt)
PGHOST=/tmp PGPORT=5432 PGUSER=wyx PGDATABASE=olist_m5_bench OLIST_TEST_ADMIN_DB=postgres "$M6_API_ENV/bin/python" -m pytest tests/test_api_db.py tests/test_m2_import.py tests/test_analytics.py -v -ra --tb=short --junitxml=local-results/member6/stage2/integrated-tests.xml
```

Observed: **3 failed, 86 passed, 1 warning, 5 subtests passed in 13.29s**.
There were **89 top-level items, 0 errors and 0 skips**. Breakdown:

| Authorship / scope | Passed | Failed | Errors | Skipped |
| --- | ---: | ---: | ---: | ---: |
| M6 original DB cases | 18 | 0 | 0 | 0 |
| M6 new M4 API cases | 53 | 3 | 0 | 0 |
| M2 existing importer case | 1 | 0 | 0 | 0 |
| M5 existing analytics cases | 14 | 0 | 0 | 0 |
| Total top-level | 86 | 3 | 0 | 0 |

Five M2 subtests are reported separately. JUnit suite attribute `tests=94`
includes them; the XML has 89 top-level testcase elements. Repeated M5/DB runs
must not be added again to the independent-test count.

The three failures are reproducible NUL-input server errors in product keyword,
product category and buyer ID. Expected 422, actual 500. A separate real-DB
reproduction confirmed psycopg2 value adaptation raises ValueError. See
[bug_report.md](bug_report.md), M6-M4-001, owner M4. Assertions were retained.
These failures are defects in the unchanged reviewed app, not the earlier
intentional mutation experiments. No xfail or mock was introduced.
One dependency deprecation warning concerned Starlette's use of an AnyIO alias;
it did not cause a test failure and was not suppressed.

### Original environment preservation and live HTTP smoke

```sh
PGHOST=/tmp PGPORT=5432 PGUSER=wyx OLIST_TEST_ADMIN_DB=postgres .venv/bin/python -m pytest tests/test_api_db.py tests/test_m2_import.py -k 'not TestM4ReadAPI' -v -ra --junitxml=local-results/member6/stage2/original-environment-tests.xml
```

Observed: **19 passed, 56 deselected, 5 subtests passed in 1.64s**; 0 failures,
errors or skips. The 56 new API cases were deliberately outside this preservation
run, not skipped. The complete stage-1 test source remains an identical prefix
of the extended module compared with checkpoint `7d57803`.

The real Uvicorn entry point `backend.main:app` was also started with `--app-dir`
pointing to the pinned source, listening only on 127.0.0.1 and a generated port.
Actual OpenAPI was saved; all six route shapes returned 200 on appropriate smoke
requests. Full-data analytics headline was 99,441 orders and payment_value
`16008872.12`. M4's sample order had four items, two payments and one review.
The server was stopped after verification. This is not a browser/frontend test.

After all HTTP verification, the unchanged M2 verifier was run again against
olist_m5_bench: all ten tables still reported missing=0 and extra=0, with exit 0.

API test writes/seeding were confined to generated databases. Each case's cleanup
compared all table rows and sequence values, including the three failing cases.
Final checks found no M6/M2 test database leftovers, nine benchmark views, the
full-data row counts above, and only the original eight status rows in olist_test.
An initial/post-import protected snapshot also confirmed its data and constraints
were unchanged. No existing database was dropped.

Current evidence under ignored `local-results/member6/stage2/` includes
import/verify logs, full-import.json, full-database.json, m5-tests.xml/log,
integrated-tests.xml/log, original-environment-tests.xml, openapi.json,
http-smoke.json, uvicorn.log, backend-install.log, m4-source-hashes.json,
nul-error-causes.json, bug-reproduction.log, and final-database-check.json.
The exact source snapshot and dependency environment remain local, not versioned.

## Stage 1: historical environment and database inspection

## Environment and database inspection

Initial `git status --short --branch` reported only `## member6-testing`.
`git check-ignore .venv .venv/bin/python` matched both paths, and
`git ls-files .venv` returned no tracked virtual-environment files.

The `.venv/bin/python` import probe reported:

| Component | Observed version |
| --- | --- |
| Python | 3.12.10 |
| PostgreSQL | 16.16 (Postgres.app), ARM64 |
| pytest | 9.2.0 |
| pandas | 2.2.3 |
| psycopg2 | 2.9.10 |
| FastAPI | 0.165.1 |
| httpx | 0.29.0 |
| requests | 2.34.2 |
| uvicorn | 0.55.0 |

`.venv/bin/python -m pip check` returned `No broken requirements found.`
Pip warned that its external cache was not writable and disabled caching; this
did not prevent dependency checking. The existing `.venv` was not changed.
Dependencies were subsequently installed only in a separate temporary environment
for the clean-environment verification described below.

The first socket connection was blocked by the sandbox (`Operation not permitted`).
After permission was granted, psycopg2 connected through `/tmp`, port 5432, to
`olist_test` as `wyx` without a password. The role has CREATEDB. Existing databases
were `olist_test`, `postgres`, and `wyx`; no M5 benchmark database was present.

Before initialization, user-table inspection returned no tables. A second guarded
inspection found no user tables, views, materialized views or sequences before
executing the unchanged `db/schema.sql` with psycopg2. This created ten tables,
eight foreign keys, ten primary keys and the composite review uniqueness rule.
No schema file was edited, and no existing database was deleted.

## Stage 1: historical executed test commands

### Initial implementation runs (historical)

First M6 run:

```sh
PGHOST=/tmp PGPORT=5432 PGUSER=wyx .venv/bin/python -m pytest tests/test_api_db.py -v -ra --junitxml=local-results/member6/db-tests.xml
```

Observed: **18 passed in 1.46s**. Failed: 0. Errors: 0. Skipped: 0.

Repeat M6 plus the existing M2 regression:

```sh
PGHOST=/tmp PGPORT=5432 PGUSER=wyx OLIST_TEST_ADMIN_DB=postgres .venv/bin/python -m pytest tests/test_api_db.py tests/test_m2_import.py -v -ra --junitxml=local-results/member6/regression-tests.xml
```

Observed: **19 passed, 5 subtests passed in 1.51s**.
Failed: 0. Errors: 0. Skipped: 0. The five unittest subtests belong to the single
M2 test and are not added to the top-level count. The second run includes the
same 18 M6 cases; do not report 37 distinct tests.

M2 exercised untranslated-category handling, duplicate review, missing order,
negative payment, fractional-cent price, missing required city, rollback, corrected
retry, and preservation when a populated target rejects another import.

Collection only:

```sh
.venv/bin/python -m pytest tests/test_analytics.py --collect-only -q
```

Observed initially: **14 tests collected in 0.02s**; the post-fix collection
reported **14 tests collected in 0.01s**. They were NOT executed because the
required full-snapshot benchmark database is absent. These are PENDING, not
pytest skips or passing tests. HTTP tests are also PENDING; no API code is local.

### Post-review delivery runs

The dependency manifest and review wording were corrected. Rebuild assertions
were strengthened without deleting or weakening any original assertion.

Executed in the unchanged existing environment:

```sh
PGHOST=/tmp PGPORT=5432 PGUSER=wyx OLIST_TEST_ADMIN_DB=postgres .venv/bin/python -m pytest tests/test_api_db.py tests/test_m2_import.py -v -ra --junitxml=local-results/member6/regression-tests.xml
```

Observed: **19 passed, 5 subtests passed in 1.52s**; 0 failures, 0 errors, 0 skips.
The XML at this path now contains this post-fix run, replacing the earlier run.

A separate environment was created using `.venv/bin/python -m venv` in a fresh
OS temporary directory, without `--system-site-packages`. The recorded absolute
path is in ignored `local-results/member6/repro-environment-path.txt`.
The only installation command in that environment was its Python executable
running `-m pip install -r requirements-m6.txt --disable-pip-version-check`.
The first attempt failed with a sandbox DNS/network error; the same command
succeeded with authorized network access. No SSL verification was disabled, and
no SSL certificate error was observed.

To reproduce that isolation in a new temporary directory from the repository root:

```sh
M6_REPRO_DIR=$(mktemp -d)
.venv/bin/python -m venv "$M6_REPRO_DIR"
"$M6_REPRO_DIR/bin/python" -m pip install -r requirements-m6.txt --disable-pip-version-check
"$M6_REPRO_DIR/bin/python" -m pip check
PGHOST=/tmp PGPORT=5432 PGUSER=wyx OLIST_TEST_ADMIN_DB=postgres "$M6_REPRO_DIR/bin/python" -m pytest tests/test_api_db.py tests/test_m2_import.py -v -ra --junitxml=local-results/member6/repro-regression-tests.xml
```

The actual run used the generated interpreter path recorded in the path file,
through a subprocess wrapper with the same connection environment and pytest
arguments. Observed: **19 passed, 5 subtests passed in 1.45s**; 0 failures,
0 errors, 0 skips. Python was 3.12.10; pytest 9.2.0, psycopg2 2.9.10 and pandas
2.2.3 imported successfully. `pip check` reported `No broken requirements found.`
`pyvenv.cfg` confirmed `include-system-site-packages = false`. FastAPI, httpx,
requests and uvicorn were absent in the isolated environment.

| Environment | Top-level items passed | Additional M2 subtests passed | Failed / errors / skipped |
| --- | ---: | ---: | --- |
| Existing `.venv`, post-fix | 19 | 5 | 0 / 0 / 0 |
| Isolated requirements-only environment, post-fix | 19 | 5 | 0 / 0 / 0 |

These are repeated executions of the same 19 top-level items (18 M6 + 1 M2),
not 38 independent tests. The three injection payloads are also part of one test,
not three separately collected cases. Pytest's JUnit suite `tests` attribute is
24 here because it includes the five subtests; the XML has 19 top-level testcase
elements. Do not report 24 independent tests.

## Stage 1: historical post-run preservation check

A separate read-only psycopg2 connection inspected all ten `olist_test` tables and
the database catalog after the regression run:

| Table | Rows |
| --- | ---: |
| order_statuses | 8 |
| category_translation | 0 |
| customers | 0 |
| sellers | 0 |
| products | 0 |
| orders | 0 |
| order_items | 0 |
| order_payments | 0 |
| order_reviews | 0 |
| geolocation | 0 |

No `olist_m6_test_*` or `olist_m2_test_*` databases remained.
Local evidence is retained in ignored `local-results/member6/`:
`db-tests.xml` and `database-postcheck.json` retain initial evidence.
Current evidence comprises `regression-tests.xml`, `repro-regression-tests.xml`,
`repro-regression-tests.log`, `repro-install.log` (initial failed attempt),
`repro-install-authorized.log` (successful install),
`repro-environment-check.txt`, `repro-environment-path.txt`, and
`delivery-postcheck.json`. The temporary environment remains outside the
repository; none of its files is part of the handoff.
These local artifacts are not automatically included in a Git submission.

The post-fix check reconfirmed the table counts above, unchanged existing
database names, and no M6/M2 temporary databases. Independent pre-fix review
and 16 deliberately induced failures are documented in
[quality_review.md](quality_review.md); those expected failures do not represent
failures of the original project tests.

No original-project test failures occurred in those stage-1 initial or post-fix runs.
No assertion was removed or
weakened. Expected SQL constraint errors are successful negative cases, not
failed tests. No application business code was modified.
