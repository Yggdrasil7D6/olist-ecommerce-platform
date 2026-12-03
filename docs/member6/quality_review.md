# Member 6 quality review and closure record

Date: 2026-12-04 (Asia/Shanghai). Branch: `member6-testing`.
Base commit: `1b4680028255b51687abe28af6b91c90a4af0fa9`.
Scope: the local checkout and M6 delivery, not remote branches or future APIs.
This records an independent verification pass after implementation and the
subsequent authorized fixes. The prior fault experiments were performed before
the metadata enhancement; they are historical evidence, not a new mutation run.

## Findings and closure

| Finding | Original status | Fix and verification | Current status |
| --- | --- | --- | --- |
| Missing complete M6 dependency/install instructions | FAIL | Add root `requirements-m6.txt` with `-r requirements-m2.txt` and `pytest==9.2.0`; add macOS/Windows setup, connection, password and troubleshooting instructions; run M6/M2 in a fresh environment | PASS |
| Review rule wording conflated DB permissiveness with possible API policy | FAIL | Explicitly document pair uniqueness, legal shared IDs/different review IDs per order, and M3 confirmation for stricter API rules | PASS |
| Snapshot lacked field type modifiers (non-blocking) | Improvement | Capture length, numeric precision/radix/scale, timestamp precision, underlying type, identity, generation and collation; add explicit assertions without changing schema or weakening original assertions | PASS |

## Verification matrix

| Check | Evidence | Status |
| --- | --- | --- |
| Real PostgreSQL execution | psycopg2 connections, real CREATE DATABASE and SQL operations on PostgreSQL 16.16; no mocks | PASS |
| Assertions detect target faults | Exact exception classes, SQLSTATEs, constraint names and stored-row checks; 16 selected mutation cases failed as expected | PASS |
| Schema contract | Eight foreign keys, composite item PK, representable negative payment checks and review/order uniqueness match original schema | PASS |
| Transaction behavior | A later payment rejection rolls back the earlier valid order insert; committed baseline remains | PASS |
| Isolation and cleanup | Random per-case DB names, identifiers quoted, created flag before DROP, connection close before cleanup; success and failing mutation runs left no DBs | PASS |
| Portable source paths | Paths derived from `__file__`; prior relocation run from outside the repo passed all 18 M6 cases | PASS |
| Connection configuration | Environment overrides for host/port/user and maintenance DB; normal libpq password handling; no embedded password | PASS |
| Dependency reproducibility | Fresh Python 3.12.10 venv with system packages excluded, only manifest installation; imports, pip check and 19-item suite succeeded without API packages | PASS |
| Report counts | 18 M6 + 1 M2 top-level items; five M2 subtests reported separately; reruns not accumulated | PASS |
| Git hygiene | Only seven M6 delivery files added relative to base; no tracked member-source changes, virtual environments, caches or local logs; nothing staged | PASS |
| HTTP functionality/security | Actual app/routes and M3 review policy absent | PENDING |
| M5 full-snapshot correctness | 14 cases collected; required full dataset/benchmark database absent; not executed | PENDING |
| Windows execution | Setup instructions supplied; current M6 release executed on macOS ARM64 only | PENDING |

The source supports environment configuration; successful relocation does not
prove all operating systems have been tested. Cleanup handles normal exceptions,
not machine shutdowns or an unavailable server. Recovery must identify the exact
owned disposable database; do not bulk-drop by prefix.

## Prior independent fault experiments

The reviewer used disposable source/schema copies and real PostgreSQL databases.
The repository's files were not edited for these experiments. Each selected
case was required to fail with a test failure, not a setup error or skip.

| Deliberate defect in a temporary copy | Selected cases | Observed expected failures | Errors / skips |
| --- | ---: | ---: | --- |
| Remove all eight FK references | 8 | 8 | 0 / 0 |
| Remove order_items composite PK | 1 | 1 | 0 / 0 |
| Remove payment non-negative CHECK | 4 | 4 | 0 / 0 |
| Remove review/order UNIQUE | 1 | 1 | 0 / 0 |
| Commit the inserted order before the invalid payment | 1 | 1 | 0 / 0 |
| Replace bound SQL values with unsafe string interpolation | 1 | 1 | 0 / 0 |
| Total | 16 | 16 | 0 / 0 |

These 16 expected failures are successful fault-detection evidence. They are
NOT failures of the original project, not 16 extra passing project tests, and
not added to its normal test counts. Prior review's unchanged-source regression
reported 19 passed plus five subtests in 1.54s; its relocated M6 run reported
18 passed in 1.34s. Before/after DB snapshots and five M6 source hashes matched.

Original local experiment evidence is in `/tmp/olist-member6-review/`:
`review.py`, `summary.json`, `source-hashes.json` and the per-experiment XML/logs.
This OS temporary location is local and may expire; it is not a portable source
dependency or a committed artifact. The observed outcomes are preserved here.

## Post-fix reproducibility evidence

The existing `.venv` and `requirements-m2.txt` were not changed. A new venv was
created in a generated OS temporary directory using the installed Python 3.12.10.
`include-system-site-packages = false` was confirmed. Only the new M6 manifest
was passed to pip; its inherited/transitive dependencies were installed normally.
No additional test package, mock library or API package was installed.

Initial pip installation failed with a sandbox DNS/network error. The same
manifest install succeeded after network authorization, without disabling SSL
verification. No VPN or certificate failure was observed. The clean environment
successfully imported pytest 9.2.0, psycopg2 2.9.10 and pandas 2.2.3; `pip check`
reported no broken requirements. API packages FastAPI/httpx/requests/uvicorn
were absent. Dependency versions beyond the manifest pins were recorded locally;
the manifest is not claimed to be a complete transitive cross-platform lockfile.

| Post-fix run | Observed result | Failures / errors / skips |
| --- | --- | --- |
| Exact requested command in existing `.venv` | 19 passed, 5 subtests passed in 1.52s | 0 / 0 / 0 |
| Same test scope in fresh manifest-only venv | 19 passed, 5 subtests passed in 1.45s | 0 / 0 / 0 |

Each run contains the same 19 top-level items. JUnit's suite count of 24 includes
five subtests; there are 19 top-level testcase elements. Neither 24 nor the sum
of repeated executions is the independent-test count.

Exact original-environment command:

```sh
PGHOST=/tmp PGPORT=5432 PGUSER=wyx OLIST_TEST_ADMIN_DB=postgres .venv/bin/python -m pytest tests/test_api_db.py tests/test_m2_import.py -v -ra --junitxml=local-results/member6/regression-tests.xml
```

The clean-environment run substitutes its generated `bin/python` and writes
`local-results/member6/repro-regression-tests.xml`. Full reproduction instructions
are in [test_plan.md](test_plan.md); recorded commands, timing and evidence are
in [test_results.md](test_results.md).

Final read-only verification found all ten `olist_test` tables, eight seeded
statuses, zero business rows, unchanged existing database names and no M6/M2
temporary databases. The schema and other members' source files match HEAD.

Local post-fix XML, install logs, environment inventory and DB check JSON are
under ignored `local-results/member6/`. They are intentionally not versioned;
this English review record preserves the stage conclusions for the handoff.

## Handoff decision

PASS for this stage's database integration and reproducibility delivery. Both
review blockers are closed. Seven delivery files comprise the manifest, test
module and five English M6 documents. No original assertion was removed or
relaxed, and no schema/business implementation was modified.

API SQL-injection protection, API duplicate-review/negative-payment/missing-order
responses, product/order lookups, HTTP transaction handling and concurrency remain
PENDING until M3/M4 deliver their actual application and contracts. M5's 14
full-snapshot cases also remain PENDING and are not reported as pytest skips.
This is a stage review handoff, not final approval of the whole application.

No commit, push or merge was performed. User confirmation remains required before
those Git actions.
