# Member 6 testing and challenges

## Work completed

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

## Challenges and resolutions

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

The eight actual test functions and their parameterized case counts are explained
in [test_plan.md](test_plan.md). Exact run commands, counts and local evidence paths
are in [test_results.md](test_results.md). The limits of the SQL review are in
[api_security_audit.md](api_security_audit.md).

## Remaining coordination

- M3/M4: supply backend code, launch instructions, actual API contract and test DB
  dependency configuration. The DB enforces review/order pair uniqueness and permits
  multiple different review IDs per order; confirm any stricter API review rules
  and payment transaction rules with M3.
- M2/M5: supply the full dataset/benchmark setup when full-data validation is due.
  Existing reports are useful historical evidence, not new local test results.
- Group integrator: collect frontend, tested application setup, final report and
  video; update the group README after integration tests.
- M6: add HTTP tests against the real app, rerun DB/M2/M5/API checks for the final
  integrated revision, and replace PENDING entries only with observed results.

Review the seven M6 delivery files before staging or committing. The working
branch was preserved. Packages were installed only into the isolated temporary
environment. No commit, push, merge or change to another member's source files,
schema or `requirements-m2.txt` was performed.
