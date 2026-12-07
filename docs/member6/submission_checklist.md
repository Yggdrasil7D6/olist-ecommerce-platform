# Member 6 submission and final acceptance checklist

Checked 2026-12-06 (Asia/Shanghai). Status reflects observed evidence, not a claim
that the full group submission is complete. No official course assignment/rubric,
deadline, filename convention or upload specification was supplied or found in
the inspected project. Those items require confirmation from the group leader.

## Source and release identity

| Item | Evidence / owner | Status |
| --- | --- | --- |
| Local M6 branch | member6-testing; checkpoints 7d57803, ac91830, f574a96, 11bdf77 | PASS |
| Latest checked remote main | 44ad078b3fa7b4a2ca5b226c3858a7b6bb6e3875; data-report revision, not integrated app | CONFIRMED |
| M4 merge | PR #3 open at b012cc4e7ac0ac96eb1f0fb45f6f82f3d40c0925 | PENDING |
| M3 merge | Branch m3-write-transactions at 0aa7dd8b5eec206633ca5c1d23341ba1374a5559; not in checked main; no M3 PR in returned list | PENDING |
| Integrated snapshot | Exact official M3 archive tested in stage 4; retains M4 NUL fix and read/write routers | PASS for recorded functional scope |
| Final merged SHA / acceptance | No final merged application version established | PENDING; leader must identify SHA after authorized integration |
| M6 delivery on shared repository | Four checkpoints are local; no push or PR created by M6 in this work | PENDING authorization and coordination |

## Reproduction and data

| Item | Evidence / next action | Status |
| --- | --- | --- |
| Python dependencies | requirements-m6.txt; M3 backend runtime/test requirements compatible with existing isolated venv; pip check previously passed | PASS for tested environment |
| README launch instructions | Present in integrated snapshot, including backend.main:app, PG* settings and Vite proxy; checked main lacks integrated app instructions | PENDING final-main reconciliation |
| Node / npm | User-installed Node.js v24.23.0, npm 11.21.3, arm64, /usr/local/bin/node; independently verified | PASS |
| Frontend lockfile/build | npm ci installed locked packages; npm run build passed in 288 ms; manifests/source unchanged | PASS on pinned snapshot |
| Schema/import | Original db/schema.sql and M2 import/verify instructions preserved | PASS for prior independent execution |
| Olist version and counts | v2 archive hash checked; 1,550,922 CSV records and 1,550,932 stored rows; nine views installed | PASS, dated evidence |
| Original databases | Stage-5 protected table counts, views/constraints, olist_test rows and DB names match pre-session state; no new full CSV comparison claimed | PASS within recorded comparison |
| Browser write isolation | Only newly created olist_m6_browser_e5b1ad2e481840e4b550a76c2ef55810 was written; owned copy removed, both servers stopped; cleanup.json true | PASS |

## Tests, evidence and browser

| Item | Evidence / limitation | Status |
| --- | --- | --- |
| Functional run | 135 passed, 0 failures/errors/skips, five M2 subtests, five deselected, 17.72s on exact M3 snapshot | PASS, stage-4 evidence only |
| Count audit | 140 collected; old M6 4 excluded plus new M6 1 excluded; JUnit tests=140 is 135 top-level + 5 subtests | PASS |
| Security coverage | Five excluded cases remain PENDING; do not bypass restrictions or count as passes | PENDING |
| M6-M4-001 | Old 500 failures, M4 correction, M6 independent 422 retest and regression recorded | VERIFIED / CLOSED |
| Evidence retention | Originals/backups under ignored local-results/member6/; separate indexed/checksummed handoff ZIP with selected evidence and all 15 screenshots | PASS locally; sharing/upload awaits user and leader coordination |
| Screenshots | 15 actual Chrome screenshots, trace, versions, HTTP captures and cleanup under ignored stage5/browser/e5b1ad2e481840e4b550a76c2ef55810 | PASS locally |
| Product/order/Analytics UI | Real Chrome operated filters/pages/buyer detail/charts; browser-results.json contains 15 passing functional scenarios overall and no uncaught page errors | PASS on pinned snapshot |
| Review/payment UI | No business frontend forms; actual Swagger browser POSTs returned review 201/409 and payment 201/422 | API workflow PASS; dedicated business forms absent, confirm course requirement |
| Post-write UI refresh | Order child arrays and Analytics payment/review deltas updated as expected; order count/status and unrelated sales preserved | PASS on disposable copy |
| Final merged-version regression | Do not rerun unchanged stage-4 snapshot merely to increase counts | PENDING new final SHA |

Actual results, screenshot filenames and repeatable manual actions are in
[browser_acceptance.md](browser_acceptance.md). The 15 browser scenarios are
separate from the 135 pytest passes and are not summed into a new test total.
No PENDING row above is a pytest skip or a passing browser test.

## Personal delivery inventory and evidence handoff

The complete M6 source/report inventory is 12 files, relative to the project root:

- requirements-m6.txt
- tests/test_api_db.py
- tests/test_write_acceptance.py
- docs/member6/test_plan.md
- docs/member6/test_results.md
- docs/member6/api_security_audit.md
- docs/member6/testing_and_challenges.md
- docs/member6/quality_review.md
- docs/member6/bug_report.md
- docs/member6/browser_acceptance.md
- docs/member6/demo_script.md
- docs/member6/submission_checklist.md

Only the seven stage-5 documents approved for this checkpoint may be committed
now; the other five files are protected existing work. No approval to commit or
push is implied by preparing this inventory.

The separate evidence archive is prepared under ignored
local-results/member6/handoff/ in a uniquely named delivery directory, alongside
its SHA-256 file. It is handed to the leader separately, not added to Git. Its
relative layout is:

```text
README.md                         Evidence index, versions, scope and path mapping
source/                           All 12 current M6 source/report files
evidence/automation/              Historical 135-pass log/XML, counts and M3 run
evidence/defect-history/          Original M4 failures and independent fixed-version retest
evidence/browser/                 Fifteen unchanged PNGs, HTTP/results and cleanup
evidence/environment/             Build/install/version and recorded remote status
MANIFEST.json                     Original/copy hashes and redaction provenance
```

local-results/ paths in reports are local evidence locators, not Git-hosted
attachments. The archive index maps them to evidence/ for recipients. Text
evidence copies redact personal absolute paths/host identifiers where present;
the original raw evidence remains unchanged locally. PNGs are not edited.
Datasets, database dumps, virtual environments, node_modules, npm caches,
Playwright tools, complete project snapshots, backup ZIPs and browser traces are
not included. The browser trace remains local and can be reviewed separately.

Before accepting the package, compare its SHA-256 with the supplied checksum,
extract it, read README.md, inspect MANIFEST.json and the original/copy hash
entries, and review the saved log/XML and screenshots. Do not run historical
commands merely to reproduce a screen for a video. The evidence does not start
servers or create a DB; its recorded loopback URLs are no longer active.

After the user authorizes the stage-5 local commit, verify the exact commit
file list and clean worktree, then check origin and authenticated Git write
access. Connector access alone does not prove terminal push authentication.
Request a separate confirmation before this personal-branch upload:

```sh
git -c http.version=HTTP/1.1 push -u origin member6-testing
```

If access is denied, the repository owner can invite the correct GitHub account
as a collaborator; accept that invitation and configure the terminal's approved
GitHub authentication. A fork is an alternative only after group coordination.
Never put a token in a remote URL/report, push directly to main, force-push or
merge without authorization. Remote status recorded here is dated evidence;
refresh it after the commit rather than assuming it cannot change.

## Report, contribution and video

| Item | Current position | Status |
| --- | --- | --- |
| M6 English report material | Methodology, integrity, API, rollback/concurrency, defect lifecycle, regression and limitations in testing_and_challenges.md | PREPARED |
| Combined group report | Member sections exist; no final assembled submission document verified | PENDING leader |
| Contribution attribution | M6 owns its test/verification/report work; M2 importer/tests, M3 write implementation/tests, M4 read/frontend/fix, M5 analytics/tests remain their work | CHECKED in M6 docs |
| M6 personal video | 50-60-second English draft and timed screen plan in demo_script.md | SCRIPT PREPARED; recording PENDING |
| Group video | README requests an accessible 5-8-minute URL; this is repository guidance, not a supplied official course rubric | PENDING leader confirmation/recording/link |
| Official filenames/formats | File naming, report format, personal video format, evidence attachments and package layout unknown | TO CONFIRM |
| Deadline/upload location | Not supplied | TO CONFIRM |

## Before any final submission

1. Leader confirms required features (including whether Swagger write demos are
   acceptable), course rubric, filename/format rules, deadline and destination.
2. Review the completed snapshot browser evidence and isolation/cleanup records.
   The local Chrome scope passed; cross-browser/mobile/accessibility checks are
   not performed. Confirm whether dedicated business write forms are required.
3. Authorized integration produces a precise final SHA. Compare that version
   with the tested snapshot and rerun the permitted functional regression when
   the version changes. Preserve earlier runs; keep excluded security scope explicit.
4. Assemble/report-review all member contributions and working launch instructions.
   Record the personal video and group video; check links/access and content.
5. Inspect the exact Git/package file list. Do not include datasets, environments,
   private password/config files, caches, machine-local snapshots or large logs.
6. Obtain user confirmation before commit, push or merge. This checklist does not
   authorize any of those actions or send any message/upload to another person.
