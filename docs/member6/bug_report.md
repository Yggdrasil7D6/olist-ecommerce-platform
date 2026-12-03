# M6 bug report: M4 read API rejects NUL input with server errors

ID: M6-M4-001. Severity: Medium (P2). Status: OPEN. Owner: Member 4.
Observed: 2026-12-04, PostgreSQL 16.16 / Python 3.12.10.
Reviewed M4 commit: `06b58699d8c6a627eb4474d8980151877a7456f1`, PR #3.
Disposition: Awaiting M4's fix and a new exact commit for retest. No fix has
been applied by M6, and no new passing result is claimed. M3 write integration
is a separate pending task.

## Affected code

- `backend/products.py`, lines 52-61: string parameter validation limits length but permits NUL.
- `backend/products.py`, lines 71-81 and 106-107: category/keyword reach bound SQL values.
- `backend/orders.py`, lines 67-73 and 75-85: buyer ID reaches bound SQL after strip().
- `backend/database.py`, lines 11-18: only OperationalError is mapped to a client-facing DB-unavailable response.

Paths refer to the unchanged M4 snapshot, not business files added to the M6 branch.

## Reproduction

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
yet explicitly prohibit NUL. All three `test_nul_input_rejected` cases retain
strict 422 assertions and currently fail. No xfail or weakened assertion was added.

The defect turns malformed client input into unhandled server errors. No SQL
injection, data write or sensitive configuration disclosure was observed. The
SQL is still parameterized; this is a validation/error-handling defect.

## Suggested owner fix

Reject U+0000 in request-controlled strings before executing SQL, using a shared
validator or explicit input check that returns 422. Review order path IDs as well
as query fields when implementing that validator. Keep value binding and readonly
transactions. Do not broadly suppress all exceptions or return empty successful
results for invalid requests. No M4 implementation was changed by M6.

After M4 supplies the fix, rerun the three cases and the full integration suite.
The final stage-2 run currently reports 86 passed, 3 failed, 0 errors, 0 skips,
plus five M2 subtests; 53 of 56 M6-written API cases pass.

Evidence: ignored `local-results/member6/stage2/integrated-tests.xml`,
`integrated-tests.log`, `nul-error-causes.json`, and `bug-reproduction.log`.
This report is local handoff documentation; no GitHub issue or message was sent.

Retest instructions are in [test_plan.md](test_plan.md). Keep this defect OPEN
until the retained three cases and the full suite have been executed against
M4's corrected revision and their actual results reviewed. Save retest evidence
in a new run directory; do not overwrite the stage-2 failure logs or XML.
