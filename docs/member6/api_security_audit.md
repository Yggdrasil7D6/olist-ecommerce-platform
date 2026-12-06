# Member 6 SQL and API security audit

## Stage 4: scope boundary and functional observations (2026-12-06)

Integrated source: M3 `0aa7dd8b5eec206633ca5c1d23341ba1374a5559`.
The user explicitly narrowed the continuation to conventional software quality
and DB integration. Broader/new security testing is PENDING; five payload cases
were deselected from the final run. They were not renamed, bypassed, rerun or
represented as successful current-scope coverage. Prior results remain history.

The permitted functional review found the actual two POST routes registered in
backend/main.py:6,12. The following are transaction/contract observations, not
an absolute security certification:

| Integrated source | Functional observation and verification |
| --- | --- |
| backend/writes.py:43-62 | Input models specify strict integer scores/installments, finite cent-precision amounts, optional local timestamps and forbidden extra fields; functional validation cases pass |
| backend/writes.py:74-77 | Existing-order lookup acquires a row lock; a real external blocker and fresh post-lock sequence were observed |
| backend/writes.py:80-104 | Review insert returns the saved row; pair constraint handles duplicate 409 and legal pair variations in M3's cases |
| backend/writes.py:107-137 | Simulated payments use current maximum + 1; duplicate normal POST adds a row; sequence/zero/precision/exhaustion cases pass |
| backend/database.py:29-36 | Dedicated READ COMMITTED write transaction, commit after handler body and before route return, connection cleanup; failure/retry cases pass |
| backend/database.py:37-41 | Real unavailable DB produces generic 503; deferred DB failure produces generic 500 and rolls back, as verified by M3-authored tests |
| backend/products.py / backend/orders.py | Corrected read modules match M4 b012cc4; previous NUL regression cases pass |

No M3 implementation change was made by M6. Current functional regression is
135 passed, zero failures/errors/skips, five deselected cases and five additional
M2 subtests in 17.72s. The test-harness statistics-cache issue was fixed within
M6 code while retaining assertions. Full security validation is not inferred
from these functional passes. See the test plan for the explicit selection and
the results report for preserved historical failures and actual artifacts.

The pre-checkpoint evidence audit confirmed that these five exclusions consist
of four original M6 cases and one newly authored write-acceptance case. Their
file/function names are enumerated in test_results.md. They remain PENDING;
this documentation check performed no security-test execution.

## Earlier security review records (historical, scope-limited)

## Stage 3: fix review and independent verification (historical)

Reviewed fix: M4 `b012cc4e7ac0ac96eb1f0fb45f6f82f3d40c0925`, compared with
`06b58699d8c6a627eb4474d8980151877a7456f1`. PR #3 remains open. No M4 code
was modified by M6; the exact official source snapshot was tested separately.

| Fixed source location | Actual change / verification |
| --- | --- |
| `backend/database.py:10` | Shared `POSTGRES_TEXT_PATTERN = r"^[^\x00]*$"` excludes U+0000 |
| `backend/products.py:8` | Imports the shared validation pattern |
| `backend/products.py:53` and `:57` | Category/keyword Query parameters add pattern validation before SQL |
| `backend/orders.py:8` | Imports the same shared pattern |
| `backend/orders.py:67` | Buyer Query parameter adds pattern validation |
| `backend/orders.py:93` | Order-ID Path parameter adds the same validation |

FastAPI/Pydantic reject invalid strings before route execution, returning 422
with string_pattern_mismatch. Real HTTP captures confirmed all four fields.
Original three tests passed; the new order-ID case also passed. M6-M4-001 is
VERIFIED / CLOSED (historical severity Medium/P2, implementation owner M4).

Only these three backend files changed. AST comparison found all function and
response-model bodies unchanged; no SQL, binding, sorting, transaction setup or
response business logic changed. Backend dependencies are byte-identical.
Full regression: 90 passed, 0 failures/errors/skips, five M2 subtests passed,
11.55s. Tested normal product/order/analytics behavior and injection/readonly
checks passed. No new issue was observed in this scope. The pre-existing
Starlette/AnyIO warning remains recorded, not suppressed.

The fix is a validation correction, not replacement of SQL parameter binding.
Future M3 write-route validation, authorization policy, concurrency and API write
transactions remain PENDING. Verification applies to the pinned read API, not
all future code. See [bug_report.md](bug_report.md) for the full defect lifecycle.

## Stage 2: historical audit before correction

Scope: shared base `1b4680028255b51687abe28af6b91c90a4af0fa9` plus unchanged M4
PR #3 commit `06b58699d8c6a627eb4474d8980151877a7456f1`, reviewed 2026-12-04.
M3 and future implementations are outside the completed read-API audit.

## Current M4 API findings

M4 is not merged into main. Its pinned source was acquired from official GitHub
codeload after Git HTTPS fetch failed. No M4 business code was changed. Actual
OpenAPI and six GET routes were inspected in both TestClient and a real loopback
Uvicorn smoke run. M6 wrote 56 API cases: 53 pass and 3 fail on malformed NUL text.
SQL binding and tested readonly behavior pass, but validation is not fully approved.

All source paths/line numbers below refer to that exact M4 revision.

| Area | Source lines | Finding / severity | Result or recommendation |
| --- | --- | --- | --- |
| DB connections | `backend/database.py:13` | PG settings and password-file lookup; no embedded credentials | PASS; generic connection-unavailable 503 confirmed |
| Readonly transactions | `backend/database.py:14` | PostgreSQL readonly, repeatable-read session | PASS; transaction settings and an attempted write verified on real DB |
| Connection cleanup | `backend/database.py:13-16` | closing and transaction context | PASS in success/error tests; no retained test DB connections blocked cleanup |
| Error mapping | `backend/database.py:17-18` | OperationalError mapped to generic 503; ValueError not handled | Medium: contributes to M6-M4-001; reject invalid request text before SQL |
| Category/keyword predicates | `backend/products.py:68-81` | Static SQL fragments; user values appended to a separate parameter list | PASS for reviewed paths and three hostile payloads |
| Price/pagination | `backend/products.py:58-64`, `83-107` | Decimal/range validation; values and LIMIT/OFFSET bound | PASS for tested negative/nonfinite/fractional/range and pagination cases |
| Product SQL composition | `backend/products.py:92-107` | SQL.format inserts only repository-defined SQL fragments | PASS; no user string becomes executable SQL |
| Buyer filter | `backend/orders.py:67-85` | Length/blank checks and bound buyer/limit/offset | Binding PASS; NUL validation FAIL, Medium |
| Order detail | `backend/orders.py:93-105` | Bound order ID and exact not-found 404 | PASS for tested known/missing/injection IDs |
| Child associations | `backend/orders.py:111-149` | Items, payments, reviews read separately | PASS; multi-child fixture preserved 3/2/2 rows and 41.00 payment total |
| Analytics | `backend/analytics.py:86-142` | Static report dictionaries and bound top limit | PASS; every section compared to actual M5 views, plus raw headline totals |
| Missing views | `backend/analytics.py:143-144` | UndefinedTable mapped to setup 503 | PASS on an isolated renamed view |
| Sorting | `backend/products.py:102`, `backend/orders.py:82`, `backend/analytics.py:90-102` | Static ORDER BY; no dynamic sort request parameter exists | No sort allowlist needed for current app; require allowlist if one is added |
| Invalid PostgreSQL text | `backend/products.py:52-61`, `backend/orders.py:67-73` | U+0000 passes string validation and fails in psycopg2 adaptation | FAIL, Medium; three retained 422 assertions observe 500; owner M4 |
| Liveness | `backend/main.py:13-15` | Health reports process liveness and does not query DB | Verified behavior, not a DB-readiness guarantee |

No SQL injection or unintended write was observed in the reviewed paths. This
is a scoped local audit and test result, not a guarantee for every possible input.
Normal and error API cases preserved seeded table rows and sequence values.
No password, connection DSN or SQL traceback appeared in the tested error bodies.
The observed NUL error body was generic 500, but that is still an open validation
defect. See [bug_report.md](bug_report.md) for reproduction and owner fix guidance.

Order monetary children are not joined to each other. Analytics uses M5's
pre-aggregated views, avoiding raw many-to-many multiplication. M5's independent
14-case full-snapshot suite also passed locally; M6 does not claim authorship.

## Actual route contract

| GET route | Inputs / successful response | Tested errors |
| --- | --- | --- |
| `/health` | status=ok; process liveness | No DB dependency |
| `/products` | category, keyword, min_price, max_price, limit 1-100, offset 0-2147483647; products/limit/offset/has_more | 422 validation; 503 unavailable DB; NUL currently 500 |
| `/products/categories` | list of product_category_name/category_label | 503 unavailable DB |
| `/orders` | required customer_unique_id, limit/offset; orders page | 422 validation; 503 unavailable DB; NUL currently 500 |
| `/orders/{order_id}` | order fields and separate items/payments/reviews arrays | 404 unknown; 422 overlength; 503 unavailable DB |
| `/analytics` | top 1-25; headline and seven report sections | 422 top validation; 503 unavailable DB or missing view |

POST on tested readonly route shapes returns 405; this does not exercise M3 writes.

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

Database checks alone do not prove HTTP behavior. The separate current M4 tests
above cover the listed HTTP cases only; authentication/authorization policy,
concurrency and M3 write semantics are not approved by these read-only tests.

## Remaining integration checklist: PENDING

1. Obtain M3's actual write routes, input models, read/write DB configuration and
   transaction contract. M4's read routes have been reviewed as listed above.
2. Require values to be bound (`execute(query, params)` or the ORM equivalent).
   Placeholders cannot bind identifiers; allowlist dynamic sorting and quote identifiers.
3. Use a disposable DB override for HTTP tests; do not target imported group data.
4. Verify rejected requests leave data unchanged, and errors avoid leaking SQL or credentials.
5. Agree exact success/error response contracts before writing assertions; verify
   duplicate-review, missing-order and negative-payment behavior against DB state.
6. Verify commit/rollback boundaries and concurrent duplicate/payment sequencing.

## Review closure and evidence boundary

The stage-1 inaccurate one-review-per-order wording remains corrected. The
stage-1 DB-only runs did not validate HTTP. Stage 2 now provides real HTTP/DB
coverage against the pinned M4 source, with a separate dependency environment.
Stricter M3 review policy and write API injection/transaction safety remain PENDING.
See [quality_review.md](quality_review.md) and [test_results.md](test_results.md).

No SSL verification settings, credentials, existing environment dependency
versions or business code were changed. The new M6 manifest declares the
already-validated pytest version; packages were installed only into a separate
temporary environment. No passwords or private configuration files were added.
