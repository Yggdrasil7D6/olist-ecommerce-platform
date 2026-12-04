# Member 6 testing and challenges

## Stage 3: independent defect retest and regression (current)

Both local checkpoints existed and the worktree was clean. M6 independently
checked PR #3 and downloaded M4's exact fix b012cc4e7ac0ac96eb1f0fb45f6f82f3d40c0925
through official codeload, without merging or replacing the old snapshot.
Only three backend files changed: a shared NUL-exclusion pattern and validators
for category, keyword, buyer ID and order ID. Handler/model bodies and SQL stayed
unchanged. No existing software was reinstalled; the compatible isolated venv
passed pip check. No full dataset was downloaded or benchmark DB recreated.

First ran the original three failure cases with byte-identical previous test
code: 3 passed in 0.45s. Actual HTTP captures independently recorded 422 and
string_pattern_mismatch for all three, plus order ID. Added exactly one new
order-ID NUL test; all prior code/assertions remain an identical prefix.
The complete suite then reported 90 passed, zero failures/errors/skips, plus five
M2 subtests in 11.55s. The extra item is the new test, not an accumulated rerun.

Original M2 verification before/after regression found zero missing/extra in all
ten benchmark tables. Nine view definitions, counts and constraints were intact;
olist_test state and DB names were unchanged; no generated test databases remained.
New evidence is isolated in local-results/member6/stage3, leaving old logs intact.

M6-M4-001 completed its lifecycle from detection/reporting through M4's fix,
M6 independent retest, regression and closure. Status: VERIFIED / CLOSED for the
fixed revision. M4 owns the business fix; M6 owns its test/report/verification
contribution. Existing importer and analytics tests remain M2/M5's work.
No new issue was observed; the old dependency deprecation warning was retained.
No commit, push or merge was performed in stage 3.

Current remaining work: obtain M3's actual write routes/contracts, test review
and payment validation, API write rollback/concurrency, validate the eventual
merged revision and coordinate final browser/video/submission checks. No M3 PR
was found; this does not assert that unpublished M3 work does not exist.
Earlier sections' waits for the M4 NUL fix are historical and now satisfied.

## Stage 2: independent full-data and M4 integration

The original seven-file stage was backed up with evidence and committed locally
as `7d57803` after user confirmation. No merge or push occurred. Remote API checks
confirmed main unchanged, M5 PR #2 merged and M4 PR #3 still open at 06b5869.
Git fetch could not reach github.com; an official codeload archive of that exact
M4 commit provided an isolated source snapshot. Shared DB/scripts/M5 tests in
that snapshot matched the local base. M4 business files were not edited.

The computer's common data folders contained no Olist dataset. Downloaded the
README's Kaggle v2 ZIP and checked its exact SHA-256. Preserved original data,
created a previously absent olist_m5_bench, ran original schema/import/verify
code, installed nine views, and independently ran M5's 14 tests: all passed in
5.51s. M6 is the verifier of those tests, not their author. No benchmark timing
experiment or regeneration of M5's charts was performed.

M4 pins differ from the existing .venv, so a separate Python 3.12.10 environment
was installed from the actual backend and updated M6 manifests. The existing
environment was not downgraded. The real app was launched with Uvicorn on a
loopback-only generated port; OpenAPI, all six read route shapes, full-data
headline and the documented sample order were checked. The server was stopped.

Added 15 API test functions (56 collected cases) to the existing test module,
preserving its entire previous source and assertions. Each API case uses a real
disposable PostgreSQL DB and unchanged M4 connections configured through PG*
environment settings. No DB, response or SQL result is mocked; monkeypatch is
only used for environment restoration. Fixture cleanup checks every table row
and sequence value, not merely counts.

Combined result: 86 passed, 3 failed, 0 errors, 0 skips, plus five M2 subtests
in 13.29s. Original M6 DB cases and M2/M5 cases pass. The three failures are
NUL inputs returning 500 instead of the required validation 422. A separate
reproduction confirmed the actual driver ValueError. M4 owns this fix; no
business-code edit, xfail, deletion or weakened assertion was used to hide it.
See [bug_report.md](bug_report.md).

An independent preservation run in the original environment passed 19 selected
M6/M2 items plus five subtests in 1.64s; 56 API items were deselected, not skipped.
These repeat existing cases and are not added to the combined 89 top-level items.

| Stage-2 challenge | Resolution / remaining work |
| --- | --- |
| Seven M6 files still uncommitted | Backup and user-authorized checkpoint before source changes |
| Git HTTPS unavailable | HTTP/1.1 attempted; pinned official source archive used, without pretending fetch succeeded |
| Full dataset absent | Legal README download, verified archive hash, original scripts and bidirectional comparison |
| M4 dependency versions differ | Separate venv; preserve original .venv and record actual dependency versions |
| Real app opens new DB connections per request | Commit synthetic fixtures only in disposable DB; configure libpq env rather than mock/replace connections |
| Multiple children can multiply totals | Fixture has three lines, two payments, two reviews; exact child arrays and view/raw headline checks |
| Malformed text reaches psycopg2 | Preserve three strict failures and report Medium-severity defect to M4 in local documentation |
| M3 not yet supplied | Keep write validation, duplicate-review policy, concurrency and API rollback PENDING |

Final DB inspection found no disposable leftovers and no business data added to
olist_test. M5's full snapshot remains reserved for read-only validation; future
M3 writes must use separate databases. No existing database was deleted.

## Stage 1: work completed (historical)

Reviewed the local README, database scripts, Python scripts, existing tests and
member documentation. Confirmed the requested branch and ignored virtual
environment. Imported all requested Python libraries and ran pip's dependency
consistency check. Used the original schema to initialize the verified empty
`olist_test` database. Added real PostgreSQL integration tests, the M6 dependency
manifest, complete installation instructions and five M6 reports.

Initial runs passed 18 M6 cases and then those same cases plus the M2 regression.
After review fixes, the existing environment passed 19 top-level items plus five
M2 subtests in 1.52s; an isolated requirements-only environment passed the same
scope in 1.45s. Each run had zero failures, errors and skips. Repeated runs are
not added together as independent tests. Post-run inspection confirmed no business
rows in `olist_test` and no leftover temporary test databases.

## Stage-1 challenges and resolutions (historical)

| Challenge | Observed evidence | Resolution |
| --- | --- | --- |
| macOS socket blocked by sandbox | Initial psycopg2 connection returned Operation not permitted | Requested permission, then connected to the local Unix socket successfully |
| Shared database must remain safe | `olist_test` initially had no user relations | Guarded empty-database check before applying existing DDL; all test writes use separate generated databases |
| Original schema has BEGIN/COMMIT | Schema source controls its transaction | Apply DDL with autocommit enabled; use transactions for fixture/test work afterward |
| PostgreSQL aborts a transaction after a constraint error | Negative cases intentionally trigger server errors | Assert exact exception class, SQLSTATE and constraint; restore savepoint before checking preserved data |
| Repeatable empty rebuild without deleting a database | The task forbids deleting existing databases | Apply original DDL in two newly generated databases; compare catalog definitions and seed rows |
| Duplicate-review rule can be misunderstood | Schema uniqueness is the review/order pair | Test duplicate rejection and both legal boundary cases; document the contract for M3 |
| M6 dependency instructions were incomplete | M2 requirements lacked pytest and M6 had no installation section | Add `requirements-m6.txt` referencing M2 plus pytest 9.2.0; validate in a fresh isolated environment |
| Security audit overstated a possible API rule | It called one-review-per-order incompatible with the schema | State that the DB does not enforce that rule; confirm stricter API behavior with M3; keep HTTP validation PENDING |
| Rebuild snapshot omitted type modifiers | Length and precision were absent from its selected fields | Add metadata and explicit state-length, currency, timestamp and identity assertions, preserving original checks |
| Clean install initially could not resolve the package host | Pip reported a sandbox DNS/network failure | Retry the same manifest installation with network permission; keep certificate verification enabled |
| No API implementation in local branch | No application/router/HTTP contract found | Mark all HTTP scenarios PENDING; do not invent endpoints or report HTTP passes |
| M5 full-snapshot requirements unavailable | Only three existing databases; no benchmark DB or raw data | Collect 14 tests only; leave full-data assertions intact and document the missing prerequisite |

No original-project pytest failure needed fixing during these runs. Savepoints, autocommit and
cleanup were designed from the existing schema before execution; they are not
claimed as fixes for errors that did not occur. The only observed execution
initial blocker was the sandbox socket restriction; clean dependency installation
later also needed network permission. Pip's disabled-cache warning had no effect
on the successful dependency checks. The existing `.venv` was not modified.

The independent review intentionally broke constraints, transaction boundaries
and SQL binding in temporary copies. All 16 selected fault cases failed as
expected. These are evidence that the tests detect faults, not original-project
test failures. See [quality_review.md](quality_review.md).

## How the tests work

`database_factory` is a fixture returning a context manager: it creates a random
database, optionally installs the schema, and closes connections and cleans up
its own database on normal exit or test failure. Creation must succeed before
cleanup is authorized. A forcibly killed process or unavailable server can prevent
cleanup; such recovery must identify the exact owned database first.
`db` adds the smallest valid customer/category/product/seller/order graph plus
one item, payment and review. Baseline data is committed only in disposable DBs.
`rejected` is a helper that checks an expected database rejection and restores a
savepoint. `schema_snapshot` reads stable column, constraint and index definitions.
The snapshot now also captures length, precision, underlying type, identity,
generated-column and collation information. These helpers are not extra test cases.

The eight original DB test functions and the 15 added API functions, with their case counts, are explained
in [test_plan.md](test_plan.md). Exact run commands, counts and local evidence paths
are in [test_results.md](test_results.md). The limits of the SQL review are in
[api_security_audit.md](api_security_audit.md).

## Stage-2 remaining coordination (historical; stage-3 status above)

- M3: supply write backend code, actual API contract and transaction configuration.
  The DB enforces review/order pair uniqueness and permits
  multiple different review IDs per order; confirm any stricter API review rules
  and payment transaction rules with M3.
- M4: fix M6-M4-001 and return a new exact revision for regression. M4 source is
  still unmerged; integrating any branch requires user approval.
- M2/M5: full-data correctness has now been independently verified. Existing
  performance reports remain their historical measurements, not new M6 benchmarks.
- Group integrator: collect frontend, tested application setup, final report and
  video; update the group README after integration tests.
- M6: rerun the three failing HTTP cases and full suite after M4's fix; add M3
  write tests when code arrives; validate the eventual integrated revision.

Review the updated M6 files and new bug report before a further commit. The branch
was preserved. An authorized stage-1 checkpoint was committed; stage-2 edits
remain uncommitted. Packages were installed only into separate environments.
No push, merge or change to another member's source files, schema or
`requirements-m2.txt` was performed.
