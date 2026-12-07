# Member 6 quality review and closure record

References to ignored local-results/ identify original local evidence. Selected
log/XML copies and browser screenshots are supplied separately in the handoff
ZIP, with relative paths and original/copy SHA-256 provenance. Machine paths in
copied text evidence are redacted; original evidence is retained unchanged.
The package is not committed to Git and does not assert final-release approval.

## Stage 5: browser acceptance addendum (2026-12-06)

The pinned integration snapshot additionally passed 15 real Chrome functional
browser scenarios, documented in [browser_acceptance.md](browser_acceptance.md).
Writes used a newly created disposable full-data copy and actual Swagger
controls; no business frontend write form exists. Screenshots, trace, response
JSON and successful cleanup records are saved locally. Recorded protected DB
state is unchanged. The four checkpoints, original test/assertion files, source
hashes and historical 135-pass log/JUnit remain protected. No pytest rerun was
needed for this unchanged SHA, and excluded security scope remains PENDING.

This supports handoff of the tested snapshot's normal functional results.
It does not approve a final merged release: that SHA is not established, five
security cases remain unexecuted, wider browser coverage is absent and official
course packaging/video requirements await confirmation. M6-M4-001 retains its
VERIFIED / CLOSED history. No new functional defect was reproduced here.
See [submission_checklist.md](submission_checklist.md) for remaining delivery work.

## Stage 4: recorded functional acceptance decision (2026-12-06)

Actual source: M3 `0aa7dd8b5eec206633ca5c1d23341ba1374a5559`, tested as an
independent official GitHub archive, not merged into member6-testing. All three
checkpoints and earlier evidence were protected before work. M4's corrected read
modules, schema, import/analytics code and existing tests match the verified
baseline; only M2 report prose differs. Runtime/test requirements are compatible
with the existing isolated environment; no packages/data were reinstalled.

The user narrowed the continuation to ordinary software functionality. No further
excluded security tests were run or renamed to bypass that scope. Current safety
payload coverage is PENDING/out of scope even though older pre-change results
remain in historical evidence. This decision approves only the selected functions.

| Gate | Actual independent evidence | Decision |
| --- | --- | --- |
| M3 fixture isolation | Random owned module DB; TRUNCATE confined to it; connection closed before generated DB cleanup | PASS |
| M3 authored tests | 32 passed locally in 0.80s, 0 failures/errors/skips; member-reported 47 is not substituted | PASS |
| Original M6 tests retained | All 75 original cases remain; AST check retains every prior assertion expression | PASS |
| OpenAPI adaptation | Six exact GET paths and GET-only checks retained; exact two POST-only paths and complete eight-path set added | PASS |
| New M6 functional acceptance | 17 selected cases for strict types, repeat payments, optional fields, lock visibility, mixed writers and full-copy E2E | PASS |
| Lock observer correction | Refresh pg_stat_activity snapshot before each observation; all actual-lock, fresh-sequence and closure assertions retained | PASS after M6 harness fix |
| Current functional regression | 135 passed, 5 deselected, 5 M2 subtests passed, 17.72s, 0 failures/errors/skips | PASS |
| Commit failure / rollback | M3 deferred real constraint triggers fail at COMMIT, return 500, leave no row, then successful retry commits | PASS |
| Concurrency | M3 duplicate-review winner/payment sequence cases; M6 mixed normal writers and external order-lock wait | PASS |
| Complete-data E2E | Owned full snapshot copy, real 201 responses, detail and buyer/month/review analytics deltas; source sales/status unchanged | PASS |
| Protected original data | Zero CSV differences; nine view definitions and protected DB states unchanged; no owned temporary leftovers | PASS |
| M6-M4-001 regression | Original read-side NUL 422 assertions pass on integrated source | VERIFIED / CLOSED remains valid |
| Five excluded payload tests / broader security acceptance | Excluded explicitly at the user's scope change; not counted as passes or pytest skips | PENDING |
| Final merged version, browser/frontend and final submission | Not independently completed in this scope | PENDING |

Count reconciliation: original 122-case combined base - 4 excluded old cases +
17 newly selected functional cases = 135. New source contains 18 collected M6
acceptance cases, one excluded. Current JUnit tests=140 includes five M2 subtests;
there are 135 top-level testcase elements. Excluded count=5 is unrelated to those
five subtests. Do not add historical/focused/M3-only runs together.

Pre-checkpoint count/quality audit used existing artifacts only: 140 collected,
135 executed/passed and 5 excluded. Four exclusions are old M6 cases (one DB and
three read-API parameters); the fifth is the new write-acceptance payload case.
The exact file/function table is in test_results.md. No statistical error was
found; the documents were clarified without changing any test or rerunning it.
The code preserves all old assertion expressions, exact six-GET/two-POST checks,
real PostgreSQL fixtures and the strict lock/rollback assertions. Saved pre/post
DB records match and contain no owned temporary leftovers; the full-copy fixture
closes clients/connections before dropping only its successfully created UUID DB.
Current reports do not approve security or browser/final-merged-version coverage.

Historical first joint run had 139 passes/1 M6 observer failure in 28.10s. The
first focused observer correction still failed on a cached final connection
count (0.37s); after refreshing both observations it passed (0.28s). These records
remain preserved. The test issue was not attributed to M3 or hidden by weakening
assertions. No new business-function defect was found in the selected scope.

M3 implemented write features; M4 implemented the read API and NUL fix. M2/M3/M5
authored their existing suites. M6's contribution is independent execution, test
review, additional functional acceptance, observability correction and reporting.
Current handoff is functionally acceptable for the pinned branch; this is neither
final merged-app approval nor an absolute security claim. No commit/push/merge.

## Earlier stage records (historical)

## Stage 3: closure decision (historical)

Protected checkpoints 7d57803 and ac91830 both exist. The branch was clean before
work. M4 fix b012cc4e7ac0ac96eb1f0fb45f6f82f3d40c0925 was downloaded to a fresh
ignored exact-commit source directory; no merge or implementation edit occurred.

| Gate | Independent evidence | Status |
| --- | --- | --- |
| Old tests preserved | Entire ac91830 test module remains an identical prefix; original three 422 assertions unchanged | PASS |
| Fix correctness | Shared NUL exclusion on product keyword/category, buyer ID and order path ID; only three backend files changed | PASS |
| Normal SQL/business behavior | AST function/model bodies and backend dependency file unchanged; bindings remain static/parameterized | PASS |
| Focused retest | Original three cases: 3 passed, 0 failures/errors/skips, 0.45s | PASS |
| Actual HTTP responses | All three original query fields plus order path ID returned 422 / string_pattern_mismatch on real app | PASS |
| New coverage | One new order-ID NUL test; no case removed, xfailed or weakened | PASS |
| Full regression | 90 passed, 0 failures/errors/skips, five M2 subtests passed, 11.55s | PASS |
| Protected data | Before/after CSV verification zero differences in all ten tables; nine view definitions, DB constraints and protected state unchanged; no disposable DB leftovers | PASS |
| Evidence preservation | New stage3 logs/XML and captured HTTP JSON; stage2 failures remain unchanged | PASS |
| M3 write API | No new PR in the checked repository; unpublished/private work unknown | PENDING |

M6-M4-001 is VERIFIED / CLOSED for the fixed SHA, following:
Defect Detection → Bug Reporting → Developer Fix → Independent Retesting → Regression Testing → Defect Closure.
The application fix was written by M4. M6 found/reported it, wrote tests and
performed independent retesting. M2/M5 authored their existing test suites.

Count reconciliation: original baseline 89 items + 1 new order-ID case = 90.
The focused three-case run repeats cases in the full run and is not added again.
JUnit suite tests=95 includes five M2 subtests; top-level testcase elements=90.
M6 DB 18 + M6 API 57 + M2 1 + M5 14 = 90. No new defect was found in scope;
the previously observed dependency deprecation warning remains non-failing.

No package reinstall, full-data redownload, existing DB recreation, commit,
push or merge occurred. Stage-3 results can be reviewed as a verified defect
closure. M3 writes, eventual merged-revision integration, browser/frontend,
Windows execution and final group submission remain outside completed scope.
All earlier OPEN/failed decisions below are preserved historical records.

Date: 2026-12-04 (Asia/Shanghai). Branch: `member6-testing`.
Base commit: `1b4680028255b51687abe28af6b91c90a4af0fa9`.
Stage-1 checkpoint: `7d57803` (authorized local commit; no push).

## Stage 2: current independent verification and open defect

The stage-1 record below is historical. Stage 2 independently inspected the
remote repository and M4 PR, downloaded/verified full v2 data, and added actual
M4 HTTP/DB tests without changing another member's implementation.

| Current check | Observed evidence | Status |
| --- | --- | --- |
| First-stage protection | Seven source files plus local evidence backed up; authorized checkpoint 7d57803; entire original test module preserved as the prefix of the extended source | PASS |
| Remote state | main=1b46800, PR #2 merged, PR #3 open at 06b5869 in M4 fork; no M3 PR in checked repo | Verified snapshot, not a claim about unpublished M3 code |
| Safe acquisition | Git HTTPS fetch failed despite HTTP/1.1 retry; official codeload exact-commit archive used; no merge | PASS for isolated source acquisition; Git fetch remains unsuccessful |
| Data provenance | README's official Kaggle v2 endpoint; ZIP SHA-256 exactly matches README; original ZIP/CSVs preserved | PASS |
| Full import and comparison | Original schema/importer/verifier; 1,550,922 source rows, 1,550,932 stored rows, zero FK orphans and zero missing/extra in all tables | PASS |
| M5 independent regression | All nine views exist; M5-authored 14 tests passed locally in 5.51s | PASS |
| M4 dependency isolation | Actual M4 pins conflict with installed FastAPI/uvicorn; new venv installed from M6 and M4 manifests; pip check passed | PASS |
| M6 actual API coverage | 15 new functions collect 56 cases; 53 pass; no DB result mocks or modified backend | PARTIAL: 3 failures remain |
| SQL injection / readonly | Hostile strings passed through actual HTTP fields; real readonly transaction rejects write; rows and sequence values unchanged | PASS for tested read routes |
| NUL validation | Three malformed query fields produce 500, expected 422; actual driver ValueError independently confirmed | FAIL, M6-M4-001, owner M4 |
| Full combined run | 89 top-level items: 86 passed, 3 failed, 0 errors, 0 skipped, plus 5 M2 subtests, 13.29s | Reproduced; not green |
| Original environment preservation run | Original M6/M2 scope: 19 passed, 56 new API cases deselected, 5 subtests passed, 1.64s | PASS |
| Live backend | Actual Uvicorn startup and OpenAPI; six GET route shapes return 200 for smoke requests, full headline/sample children match | PASS; server stopped |
| Data preservation | olist_test retains eight status rows only; benchmark counts/views preserved; no temporary M6/M2 DBs remain | PASS |
| M3 writes/concurrency | Actual write routes and contracts unavailable | PENDING |
| Frontend/browser / Windows | No independent frontend or Windows execution in this stage | PENDING |

The stage-2 XML has 89 top-level testcase elements. Its suite `tests=94`
includes five M2 subtests. The earlier 14-case M5 run and 19-case preservation
run repeat cases within the combined scope; do not add them to 89.
The three current failures are genuine malformed-input defects in unchanged M4
code. They are distinct from the 16 expected mutation failures in the historical
review below. Neither assertions nor tests were removed, weakened or xfailed.

M6 wrote the original 18 DB cases and the new 56 API cases. M2 wrote its importer
case and M5 wrote its 14 analytics cases. M6's contribution to those existing
suites is independent local verification. M4's reported frontend/full-data
acceptance is not counted as M6's execution.

Stage-2 outcome: ready to hand off the independent test/audit report and open bug
to the group, but NOT ready to approve M4 as fully passing. Member 4 should fix
M6-M4-001, then M6 should rerun retained failing cases and the full suite. M3
integration and any Git merge require subsequent work and authorization.
No additional commit, merge or push was performed after the authorized checkpoint.

See [test_results.md](test_results.md) for commands/data/results,
[api_security_audit.md](api_security_audit.md) for exact source locations and
[bug_report.md](bug_report.md) for the reproducible M4 defect. Raw evidence is
under ignored `local-results/member6/stage2/`; the reports preserve the findings
without committing CSV data, environments or noisy machine-local logs.

Checkpoint preparation preserves this same recorded result: no tests were rerun
on the unchanged M4 revision. M6-M4-001 remains OPEN, assigned to M4 and awaiting
a corrected exact commit. The three failing cases and their 422 assertions were
checked against the existing JUnit failure records. Retest instructions preserve
the original logs/XML and use a new output directory for the corrected revision.
The current eight M6 delivery files and local stage-2 evidence are backed up with
SHA-256 checksums under ignored `local-results/member6/stage2-protection/` before
requesting confirmation for a second local checkpoint. No virtual environment,
raw dataset or password file is included in that checkpoint's source file list.

## Stage 1: historical quality review

The remaining sections record the completed first-stage review. Their PENDING
and no-commit statements describe that earlier point in time and are superseded
by the stage-2 status above.

Scope: the stage-1 local checkout and M6 delivery, not future APIs.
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

## Stage-1 handoff decision (historical)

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
