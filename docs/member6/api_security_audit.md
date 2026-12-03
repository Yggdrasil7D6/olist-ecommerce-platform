# Member 6 SQL and API security audit

Scope: local checkout at `1b4680028255b51687abe28af6b91c90a4af0fa9`,
reviewed 2026-12-04. Remote or future implementations are outside this audit.

## API status: PENDING

No backend application, FastAPI router, HTTP handler or API dependency setup was
found in the tracked checkout. Installing FastAPI does not supply application
code. Therefore API SQL parameterization, response validation, error handling,
connection lifecycle, transaction behavior and security cannot yet be approved.
No HTTP request was sent and no endpoint was invented.

## Existing SQL callers reviewed

| Location | Observation | Assessment |
| --- | --- | --- |
| `scripts/import_olist.py` | Missing-category values use `%s` with `executemany`; dynamic tables/columns use `sql.Identifier`; CSV input uses COPY FROM STDIN; transaction context wraps promotion | Parameter binding and identifier quoting found in reviewed paths |
| `scripts/verify_olist.py` | Category list uses `%s::text[]`; identifiers composed via helpers using `sql.Identifier`; typed source rows use COPY | Values and identifiers separated in reviewed paths |
| `scripts/evaluation.py` | Buyer/category/seller/date predicates use `%s`; `fetch` passes args to `execute`; DROP INDEX identifiers use `sql.Identifier` | Bound predicates found; benchmark is a local administrative tool |
| `scripts/evaluation.py::expected_indexes` | Index DDL uses formatted names parsed from the repository schema | Trusted local schema dependency; never expose arbitrary schema content as HTTP input |
| `tests/test_analytics.py` | Some f-strings interpolate fixed local view/column lists; metric values use `%s` | Not currently request-controlled; future API inputs need explicit allowlists/identifier quoting |
| `db/*.sql` | Static schema, views, reports and schema-check fixtures; M1 helper uses dynamic EXECUTE with fixed test strings | Not HTTP handlers; no conclusion about future endpoints |
| `tests/test_api_db.py` | Fixture values and injection strings use placeholders; dynamic identifiers use `sql.Identifier` | Driver/database evidence only |

No direct interpolation of external values into executable SQL was found in these
reviewed paths. This is a scoped manual finding, not a complete security guarantee.
`COPY FROM STDIN` supplies data through PostgreSQL's data-loading protocol rather
than constructing SQL statements from CSV records.

## Verified database controls

- All eight foreign keys reject unknown parents.
- `order_items` enforces uniqueness of `(order_id, order_item_id)`.
- Negative representable payment values are rejected on inserts and updates.
- The database enforces uniqueness of `(review_id, order_id)` pairs.
- The database does not enforce one review per order. Different orders can share
  a `review_id`; one order can have reviews with different `review_id` values,
  provided all other database constraints are satisfied. These database boundary
  cases are covered by the current test.
- Whether the API imposes stricter review rules must be confirmed with Member 3.
  Such rules have not been implemented or verified in this checkout and remain PENDING.
- A failing later payment write rolls back the earlier order insert in one transaction.
- Three injection strings passed as bound order IDs produce no rows or table damage.

Database checks do not prove HTTP validation, proper status codes, authentication,
authorization, concurrency handling or safe error messages. These await the app.

## Integration review checklist: PENDING

1. Obtain actual route definitions, input models, DB connection dependency and
   startup command from M3/M4. Review every request-to-SQL path.
2. Require values to be bound (`execute(query, params)` or the ORM equivalent).
   Placeholders cannot bind identifiers; allowlist dynamic sorting and quote identifiers.
3. Use a disposable DB override for HTTP tests; do not target imported group data.
4. Verify rejected requests leave data unchanged, and errors avoid leaking SQL or credentials.
5. Agree exact success/error response contracts before writing assertions; verify
   duplicate-review, missing-order and negative-payment behavior against DB state.
6. Verify commit/rollback boundaries and concurrent duplicate/payment sequencing.

## Review closure and evidence boundary

The independent review's inaccurate one-review-per-order wording has been
corrected above. Both post-fix M6/M2 runs passed 19 top-level items and five
subtests, including the review pair boundary cases, without HTTP execution.
The requirements-only environment did not contain API packages. No conclusion
about stricter API review policy or end-to-end SQL injection protection follows
from these passes. See [quality_review.md](quality_review.md) for review closure
and [test_results.md](test_results.md) for observed results.

No SSL verification settings, credentials, existing environment dependency
versions or business code were changed. The new M6 manifest declares the
already-validated pytest version; packages were installed only into a separate
temporary environment. No passwords or private configuration files were added.
