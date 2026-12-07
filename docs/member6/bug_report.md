# M6 bug report: M4 read API rejects NUL input with server errors

## Stage 4: current functional status (2026-12-06)

M6-M4-001 remains VERIFIED / CLOSED. The original three query-field cases and
added order-ID case passed on integrated M3 source
`0aa7dd8b5eec206633ca5c1d23341ba1374a5559`; the M4 b012cc4 correction is present.
No new business-function defect was established by the current selected suite:
135 passed, 0 failures/errors/skips, five excluded cases and five additional M2
subtests in 17.72s. This is scoped functional acceptance, not security approval.

### M6 test-harness issue (resolved; not an M3 product defect)

The initial joint run failed the new lock-observation assertion. The observer's
pg_stat_activity snapshot stayed cached within one transaction. After refreshing
it before each poll, lock/fresh-sequence assertions passed, but a first focused
run still read stale data at the final connection count. Refreshing that final
observation too fixed the test. The actual blocking, unfinished request, correct
post-commit sequence and zero live request connections are still asserted.
No business code or original expected response was changed.

Evidence is retained as joint-regression.xml/log (139 passed, 1 failed),
lock-observer-retest.xml/log (1 failed), lock-observer-final.xml/log (1 passed),
and functional/functional-regression.xml plus functional-regression.log (135
passed). Historical runs overlap and are not added to the current case count.

Broader security coverage was deferred after the user narrowed scope. Five cases
were explicitly deselected and remain PENDING; no blocked coverage was disguised
as a normal test or counted as passed. Original defect history follows unchanged.

Count clarification before checkpoint: four excluded cases belong to the old
75-case M6 module, and one belongs to the new acceptance module. This does not
change the 135 functional passes or the five additional M2 subtests. No new
execution or defect-status change occurred during the documentation audit.

## M6-M4-001 lifecycle and history

ID: M6-M4-001. Severity: Medium (P2). Status: VERIFIED / CLOSED. Owner: Member 4.
Observed: 2026-12-04, PostgreSQL 16.16 / Python 3.12.10.
Initially tested M4 commit: `06b58699d8c6a627eb4474d8980151877a7456f1`, PR #3.
Fixed and independently verified commit: `b012cc4e7ac0ac96eb1f0fb45f6f82f3d40c0925`.
Disposition: Closed after M6's real-DB retest and complete regression on 2026-12-04.
Member 4 implemented the fix; M6 discovered/reported the defect, authored its tests
and independently verified the correction. At that historical stage M3 write
integration was PENDING; the stage-4 functional result above supersedes that wait.

## Defect lifecycle and independent closure

Defect Detection → Bug Reporting → Developer Fix → Independent Retesting → Regression Testing → Defect Closure

| Step | Evidence / responsibility |
| --- | --- |
| Detection | M6 observed three HTTP 500 results on 06b5869, against required 422 |
| Reporting | M6-M4-001, Medium/P2, assigned to Member 4; original logs retained |
| Developer fix | M4 commit b012cc4 adds POSTGRES_TEXT_PATTERN and four parameter validators |
| Independent retesting | Original unchanged three tests: 3 passed in 0.45s; each actual response 422 |
| Regression testing | 90 passed, 0 failures/errors/skips, five M2 subtests passed in 11.55s |
| Closure | VERIFIED / CLOSED for the exact fixed revision; no new defect observed in this scope |

Actual independently captured responses were 422 with `string_pattern_mismatch`
for query.keyword, query.category and query.customer_unique_id. The additional
path.order_id request `/orders/o1%00` also returned 422 with the same error type.
Its new test is one additional top-level case; the focused three-case retest is
not added again to the regression count.

Fix locations in b012cc4:
- `backend/database.py:10`: `POSTGRES_TEXT_PATTERN = r"^[^\x00]*$"`.
- `backend/products.py:53` and `:57`: pattern added to category and keyword Query validation.
- `backend/orders.py:67` and `:93`: pattern added to buyer Query and order-ID Path validation.

The regex excludes U+0000 before the handler runs, using FastAPI/Pydantic's 422
validation response. Normal handler/model bodies, SQL and parameter binding are
unchanged. Tests passed for normal filtering, pagination, category/order details,
analytics, hostile strings, unavailable DB and readonly behavior. Dependencies
were unchanged and the existing isolated environment was reused without installs.

New evidence is in ignored `local-results/member6/stage3/`:
`original-nul-retest.xml/.log`, `nul-http-responses.json`, `full-regression.xml/.log`,
`fix.diff`, `code-review.json`, and pre/post database/CSV verification records.
Original stage-2 failure evidence remains intact. The closure does not approve
unavailable M3 writes or future revisions automatically.

## Initially affected code (06b5869; historical)

- `backend/products.py`, lines 52-61: string parameter validation limits length but permits NUL.
- `backend/products.py`, lines 71-81 and 106-107: category/keyword reach bound SQL values.
- `backend/orders.py`, lines 67-73 and 75-85: buyer ID reaches bound SQL after strip().
- `backend/database.py`, lines 11-18: only OperationalError is mapped to a client-facing DB-unavailable response.

Paths refer to the unchanged M4 snapshot, not business files added to the M6 branch.

## Initial reproduction and actual failure (historical)

Start the actual M4 backend with a valid PostgreSQL test database. Example HTTP requests:

```sh
curl -i 'http://127.0.0.1:8000/products?keyword=%00'
curl -i 'http://127.0.0.1:8000/products?category=%00'
curl -i 'http://127.0.0.1:8000/orders?customer_unique_id=%00'
```

M6 actually reproduced these requests through FastAPI TestClient and a real,
UUID-named disposable PostgreSQL database, not a mock. With normal exception
handling each returned HTTP 500 and body `Internal Server Error`. With TestClient's
exception propagation enabled, each raised Python ValueError:
`A string literal cannot contain NUL (0x00) characters.`

## Expected behavior and impact

The requested safety behavior is to reject invalid PostgreSQL text with HTTP 422,
consistent with the app's other parameter validation errors. This is an M6 safety
requirement for malformed input; the current OpenAPI string constraints do not
yet explicitly prohibit NUL on the original revision. All three
`test_nul_input_rejected` cases retain strict 422 assertions: they failed on
06b5869 and now pass on b012cc4. No xfail or weakened assertion was added.

The defect turns malformed client input into unhandled server errors. No SQL
injection, data write or sensitive configuration disclosure was observed. The
SQL is still parameterized; this is a validation/error-handling defect.

## Suggested owner fix

Reject U+0000 in request-controlled strings before executing SQL, using a shared
validator or explicit input check that returns 422. Review order path IDs as well
as query fields when implementing that validator. Keep value binding and readonly
transactions. Do not broadly suppress all exceptions or return empty successful
results for invalid requests. No M4 implementation was changed by M6.

This recommendation was implemented by M4, then independently retested by M6.
The historical final stage-2 run reported 86 passed, 3 failed, 0 errors, 0 skips,
plus five M2 subtests; 53 of 56 M6-written API cases pass.

Evidence: ignored `local-results/member6/stage2/integrated-tests.xml`,
`integrated-tests.log`, `nul-error-causes.json`, and `bug-reproduction.log`.
This report is local handoff documentation; no GitHub issue or message was sent.

Retest instructions are in [test_plan.md](test_plan.md). The earlier OPEN status
was retained until the independent corrected-revision results above were reviewed.
Future revisions need fresh evidence; do not overwrite the original failure logs.
