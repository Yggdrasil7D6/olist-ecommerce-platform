# Member 6 testing and challenges

## Current report: methodology and environment

Updated 2026-12-06. M6 used layered verification: minimal real PostgreSQL
integrity fixtures, real FastAPI integration tests, imported full-data analysis
checks, transaction/concurrency checks, and finally actual browser interaction.
HTTP responses were compared with persisted records, order details and analysis
results. Database behavior was not replaced with mocked success responses.
Normal and invalid inputs had exact assertions; failures were retained until
the responsible implementation or M6 test instrumentation was corrected.

Evidence paths under local-results/ throughout this report refer to ignored
records on the original test machine, not Git-hosted attachments. The separate
handoff ZIP includes selected log/XML copies, browser screenshots/results,
reports and a provenance/checksum index. Copied text evidence has machine paths
redacted; unchanged original evidence remains local. Recipients should use the
ZIP's relative evidence/ paths. See [submission_checklist.md](submission_checklist.md).

The tested integration source is the official pinned M3 snapshot
`0aa7dd8b5eec206633ca5c1d23341ba1374a5559`, containing M3 writes, M4 reads/frontend
and the retained M4 NUL fix. It was kept outside tracked source, without merging
or overwriting member6-testing. Four local checkpoints remain:
7d57803, ac91830, f574a96 and 11bdf77. The tested source must not be confused with
the final group release.

The environment was macOS ARM64, Python 3.12.10 and PostgreSQL 16.16, with libpq
PG* configuration. Existing Python environments and Olist v2 data were reused.
The separate API-compatible environment used FastAPI 0.115.12, Uvicorn 0.34.3,
httpx 0.28.1 and pytest 9.2.0; the original .venv was not downgraded.
For browser work, the user installed Node.js; M6 independently checked
v24.23.0, npm 11.21.3 and /usr/local/bin/node. Locked frontend packages were
installed with npm ci and the production build passed. Neither the package
manifest nor lockfile was edited. Existing software and the full dataset were
not reinstalled or downloaded again during this browser continuation.

## Database integrity and data protection

M6's original tests exercise foreign keys, the order_items composite primary
key, payment amount constraints, review/order pair uniqueness, legal review-ID
reuse, transaction recovery and empty-schema reconstruction. They check exact
rejection types, SQLSTATE/constraints and preserved state, not only whether a
query raises any exception. Reconstruction compares columns, type modifiers,
constraints, indexes and seeded definitions from the existing schema; M6 did
not redesign the database. Sixteen historical deliberate faults were detected
as expected; those controlled failures are not original-project regressions.

Generated databases are created successfully before cleanup ownership is
recorded. Tests close connections and remove only their own newly created DBs.
Existing DBs are never dropped. Full-data writes use disposable copies of
olist_m5_bench, not the original snapshot or olist_test. Baselines and cleanup
evidence are retained locally. Passwords are not hard-coded or included in Git.

## API integration, rollback and concurrency

M6's read integration tests preserve the original exact GET route checks,
product/category/filter/page assertions, buyer/order child arrays, Analytics
comparisons and invalid-input expectations. Two precise POST route checks were
added when M3 arrived. M6's separate write acceptance file uses the real app and
PostgreSQL to check committed reviews/payments, legal pair variations, server
payment sequences, validation, rollback, concurrent normal requests and
read/analysis integration. Review uniqueness is the (review_id, order_id) pair;
neither one-review-per-order nor unique review_id across orders is asserted.
Repeated valid payment requests append simulated records, not real transfers.

M6 also independently ran M3's existing 32 tests, including deferred COMMIT
failure and recovery, concurrent duplicate reviews and payment sequences. Those
tests and M3's write implementation remain M3's contribution. M6's own observer
initially cached PostgreSQL statistics and missed connection/wait changes. M6
fixed its observer with pg_stat_clear_snapshot at both observation points,
preserving the assertions for a genuine lock wait, sequence allocation and
closed connections. Earlier failed observer evidence remains available.

The full-copy functional test confirmed detail, buyer/month payment statistics
and review results after committed writes, while order status/count and
unrelated sales remained unchanged. Rollback checks verified the absence of
failed writes and successful subsequent recovery. Concurrency checks exercised
specific local schedules; they do not establish behavior under every production
load or failure mode.

## Defect discovery and resolution: M6-M4-001

The full lifecycle was:
**Defect Detection -> Bug Reporting -> Developer Fix -> Independent Retesting
-> Regression Testing -> Defect Closure**.

| Step | Actual evidence and responsibility |
| --- | --- |
| Detection | On M4 06b5869, three original M6 cases for product keyword, category and buyer-ID NUL inputs received HTTP 500 instead of the strict expected 422. The stage-2 run had 86 passes and three failures. |
| Reporting | M6 recorded affected routes, exact version, reproducible inputs, actual/expected responses, Medium risk and M4 ownership in bug_report.md. Failures were not deleted or weakened. |
| Developer fix | M4 implemented shared text-pattern validation in b012cc4e7ac0ac96eb1f0fb45f6f82f3d40c0925, including order ID. This business fix is M4's work. |
| Independent retest | M6 kept the original three cases unchanged: three passed with actual HTTP 422. M6 added one order-ID NUL case and recorded the HTTP validation responses. |
| Regression | The stage-3 suite passed 90 top-level cases plus five M2 subtests in 11.55s, with no failures/errors/skips. Stage-4 permitted functionality also retained the fix on the integrated snapshot. |
| Closure | VERIFIED / CLOSED for the verified fix; original 500 evidence and the complete history remain. No new stage-5 functional defect was reproduced. |

This historical retest is distinct from the five security cases currently
excluded from execution. Stage 5 did not rerun those cases or expand restricted
testing. Full defect evidence and scope are in [bug_report.md](bug_report.md).

## Regression results and contribution attribution

| Stage-4 selected scope | Author | Top-level passes |
| --- | --- | ---: |
| Original DB functionality | M6 | 17 |
| Original read API functionality | M6 | 54 |
| New write acceptance functionality | M6 | 17 |
| Existing write transactions | M3 | 32 |
| Existing importer test | M2 | 1 |
| Existing analysis correctness | M5 | 14 |
| Total in one run | M6 independently executed the combined scope | 135 |

The saved run collected 140 top-level cases, selected and passed 135, and
deselected five: zero failures, errors and skips, plus five additional passing
M2 subtests, in 17.72s. Four exclusions are from the original M6 75 cases; one is
from the new acceptance file. JUnit tests=140 includes 135 selected top-level
items plus five subtests; it does not mean all 140 collected cases passed.
Historical runs and browser scenarios are not added to this count.

The original log and JUnit remain at
local-results/member6/stage4/functional-regression.log and
local-results/member6/stage4/functional/functional-regression.xml. Exact commands/configuration and
count details are in [test_results.md](test_results.md). This unchanged snapshot
was not run again merely to increase the number of test executions.

## Stage 5: real browser integration (2026-12-06)

The initial preparation lacked Node and the native browser-control connection
timed out. After the user installed Node, npm ci initially hit sandbox DNS
failure, then succeeded with network permission and TLS verification retained.
npm run build passed in 288 ms. The browser connection still timed out, so a
separate ignored Playwright 1.65.2 tool drove the already installed Google Chrome
158.0.8127.108, headless with Chromium sandbox enabled. It operated actual pages
and responses; no mock server or substituted data was used.

The actual backend.main:app and Vite frontend ran on loopback 8000/5173 against
the newly created full-data clone
olist_m6_browser_e5b1ad2e481840e4b550a76c2ef55810. All **15 browser scenarios
passed**: products, combined keyword/category/price filtering, pagination,
invalid range/empty states, buyer lookup/detail, Analytics controls, normal
review/payment creation, duplicate review/negative payment responses, and
post-write detail/analysis refresh. No uncaught page error was recorded.

The React app has no business review/payment forms. Browser POST checks used
the backend's actual Swagger Try it out/Execute controls, followed by refreshing
the React reading pages. This is a verified API/browser integration boundary,
not a claim that missing frontend forms were implemented or accepted by the
course rubric. M6 did not modify frontend/backend business code.

For order ca0400dec2c292340c373e63b1c2c597, the new review returned 201, duplicate
pair returned 409, simulated 12.34 payment returned 201 with sequence 3, and
negative payment returned 422. Detail changed from two to three payments and
one to two reviews, retaining four items and delivered status. The Analytics
payment total rose from 16,008,872.12 to 16,008,884.46 and review count from
99,224 to 99,225; order count remained 99,441 and unrelated category/seller/
delivery outputs were unchanged.

Fifteen real screenshots, a browser trace, HTTP JSON, version/session records
and process logs are saved under ignored
local-results/member6/stage5/browser/e5b1ad2e481840e4b550a76c2ef55810/.
Only this owned DB was removed afterward and both servers stopped. Before/after
protected table counts, view/constraint definitions, olist_test rows and DB
catalog names were identical; cleanup.json records success. This stage does
not claim a new full row-by-row CSV comparison. The browser matrix and future
manual actions are in [browser_acceptance.md](browser_acceptance.md).

## Testing limitations and remaining delivery work

- Five explicitly excluded security tests remain PENDING. They were not run in
  this continuation and are not passes, failures or pytest skips. This limited
  audit does not establish absolute system security.
- The latest checked main is 44ad078b3fa7b4a2ca5b226c3858a7b6bb6e3875, a report
  update rather than the integrated app. M4 PR #3 remains open and the M3 branch
  remains 0aa7dd8. Final merged-SHA acceptance/regression is PENDING until the
  group supplies an integrated final revision. No unauthorized merge occurred.
- Browser coverage is one desktop Chrome configuration, not Safari/Firefox,
  mobile, accessibility, performance or a production deployment validation.
  POST workflows are Swagger-only in this snapshot; a dedicated write UI is
  absent and must be discussed with the leader if required.
- Existing M5 performance reports/charts were not rebenchmarked by M6. M2/M3/M5
  tests and M3/M4 business functions remain their authors' work; M6 owns its
  tests, independent execution, defect reporting/retest and delivery checks.
- The personal video script and submission checklist are prepared, not recorded
  or submitted. The leader must confirm the official rubric, filenames, formats,
  deadline and upload destination. No new commit, push or merge occurred here.

## Stage 4: recovery and functional acceptance (historical, 2026-12-06)

The continuation recovered the existing files, scripts and outputs rather than
starting again. At that point only tests/test_api_db.py was tracked-modified and
tests/test_write_acceptance.py was newly authored; helper scripts were outside
tracked source. Checkpoints 7d57803/ac91830/f574a96 and source/evidence backups
were intact. Exact M3 source remained 0aa7dd8b5eec206633ca5c1d23341ba1374a5559.
No local handoff ZIP/Markdown was supplied. No merge or external message occurred.

M3's 32 existing cases had already passed independently in 0.80s. Their real DB
fixtures were reviewed before execution. This is M6 verification of M3-authored
tests, separate from M3's own reported 47-test run and submitted JUnit.

The first joint run had finished with 139 passes and one M6 observer failure.
The user then limited continuation to normal functionality. Five SQL payload
tests were excluded from subsequent runs; no attempt to evade that restriction
was made. Their current-scope status is PENDING. No assertion was weakened to
change a red result into green.

The lock test's observer was retaining PostgreSQL's statistics snapshot. It first
missed the new API backend while polling, then after one correction it still
cached the final connection count. M6 added pg_stat_clear_snapshot before both
observation points. The unchanged requirements for a genuine wait, a fresh
payment sequence and closed request connections then passed. These are test
instrumentation fixes, not claimed M3 business fixes; both failed records remain.

The final selected run passed 135 top-level cases plus five M2 subtests in
17.72s: zero failures/errors/skips and five explicit deselections. It includes
17 new M6 functional cases, all 32 M3 cases, 17 selected old DB cases, 54 selected
old read cases, one M2 case and 14 M5 cases. Counts are not summed across reruns.

Checkpoint preparation reconciled the apparent 4-versus-5 exclusion difference:
the original 75 M6 cases exclude four (one DB, three read API); the new file adds
18 available cases and excludes its one payload case, leaving 17 functional cases.
Full collection=140, selected=135, excluded=5. JUnit's separate five M2 subtests
are not part of the excluded set. No number needed changing, and the explicit
file/function explanation was added to the results report without any rerun.

| Functional work | Observed result |
| --- | --- |
| Read/write OpenAPI integration | Exact two POST routes plus all old GET checks pass |
| Reviews | Real 201 commits, 409 duplicate pair, legal pair variations and strict score constraints pass |
| Payments | Real 201 commits, zero/negative/precision handling and server-generated sequences pass; identical normal requests append |
| Transaction failure | Real deferred COMMIT failure returns 500, leaves no row, and successful retry recovers |
| Concurrency | Review winner, independent payment sequences, mixed normal requests and external lock wait pass |
| Full-copy E2E | Detail and buyer/month/review analytics reflect committed additions; sales/status/order count preserved |
| Data preservation | Owned copy removed, no disposable leftovers; original DB snapshots and all CSV comparisons unchanged |

M6's acceptance module is separate from M3's module and does not mock DB behavior.
Environment patches configure the real app. The full-copy fixture never writes
to olist_m5_bench. The recorded payment is simulated data, not a financial transfer.
Normal integration passed on the pinned unmerged source, with no new product
defect observed. M6-M4-001's existing closure was reconfirmed.

At the end of stage 4, remaining work was scoped-out security acceptance; final merged-commit regression;
frontend/browser, final report/video and submission checks. M3 write functionality
is now tested within the selected scope; earlier sections' M3 waits are history.
The existing environment and dataset were reused. No software installation,
full-data download, existing DB deletion, commit, push or branch merge occurred.

## Earlier stage records (historical)

## Stage 3: independent defect retest and regression (historical)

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

At the stage-2 record, further review was required before committing the updated
M6 files and new bug report. The branch was preserved. The stage-1 checkpoint
existed, while stage-2 edits were then uncommitted. Later authorized checkpoints
are listed in the current report above. Packages were installed only into separate environments.
No push, merge or change to another member's source files, schema or
`requirements-m2.txt` was performed.
