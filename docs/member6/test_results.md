# Member 6 observed test results

Date: 2026-12-04 (Asia/Shanghai). Base revision:
`1b4680028255b51687abe28af6b91c90a4af0fa9`; branch `member6-testing`.
These are M6 session results, not the historical M1/M2/M5 report results.
The initial runs are retained below as history; the post-review delivery runs
are identified separately and determine the current handoff status.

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

## Executed test commands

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

## Post-run preservation check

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

No original-project test failures occurred in the initial or post-fix runs.
No assertion was removed or
weakened. Expected SQL constraint errors are successful negative cases, not
failed tests. No application business code was modified.
