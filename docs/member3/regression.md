# D5 integration regression report

**47 tests and five additional M2 subtests passed.** Pytest reported zero failures, errors, or skips. JUnit lists the five subtests separately, giving 52 entries. Starlette's TestClient emitted one deprecation warning for an AnyIO interface. [JUnit results](results/d5-pytest.xml)

The integration combines main commit `44ad078b3fa7b4a2ca5b226c3858a7b6bb6e3875` with M4 commit `b012cc4e7ac0ac96eb1f0fb45f6f82f3d40c0925`. The D5 environment used Python 3.12.16, PostgreSQL 16.16, FastAPI 0.115.12, psycopg2-binary 2.9.10, pytest 9.2.0 and httpx 0.29.0. [M4 pull request](https://github.com/Yggdrasil7D6/olist-ecommerce-platform/pull/3)

| Test module | Passed | Coverage |
| --- | ---: | --- |
| `tests/test_write_transactions.py` | 32 | Both POST routes against real M1 tables and M5 views in a temporary PostgreSQL database. Checks cover order and analytics readback, review uniqueness, input validation, decimal precision, payment sequence limits, commit failures, database unavailability and concurrent requests. |
| `tests/test_analytics.py` | 14 | M5's existing analytics assertions on the full Olist v2 snapshot. |
| `tests/test_m2_import.py` | 1 plus 5 subtests | Import, rollback, retry and preservation of existing data in a separate temporary database. |

## Transaction checks

For each write route, a deferred constraint trigger allowed the insert and its `RETURNING` clause to succeed, then raised an error at `COMMIT`. The API returned HTTP 500. A second connection found zero new rows. After the test removed the trigger, the same request returned 201 and created exactly one row.

Four simultaneous requests submitted the same review for the same order. One returned 201, three returned 409, and the database contained one matching review. Four simultaneous payments on an order whose highest payment sequence was 3 all returned 201. The database contained one new payment at each sequence from 4 through 7.

## Full-dataset integration observations

The following observations come from the D5 full-dataset and live HTTP checks conducted on December 6, 2026. The write demonstration used a disposable copy of the imported database.

1. **Source reconciliation.** The nine Olist v2 CSV files contained 1,550,922 records. M2's import receipt matched the published table counts. All eight foreign-key checks found zero orphan rows. The field-by-field comparison preserved duplicate counts and reported `missing=0, extra=0` across all ten tables. M1's `db/schema_tests.sql` reported seven passes. [Olist v2 dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce/versions/2) · [CSV mirror revision](https://huggingface.co/datasets/bulutttt/olist-raw-data/tree/5acf1f37d7197d4979e714721a1ec13a7c3da728)
2. **Baseline reads.** The M4 product query returned 1,113 distinct products across 12 pages for the selected category and BRL 50–100 price range. The example buyer had two orders. Analytics reported 99,441 orders and BRL 16,008,872.12 in recorded payments.
3. **Writes over HTTP.** With Uvicorn and Vite running, order `ca0400dec2c292340c373e63b1c2c597` began with four items, two payments and one review. Posting a BRL 12.34 payment and a four-star review returned 201 for each request. The payment received sequence 3. Resubmitting the review returned 409.
4. **Readback through Vite.** `GET /api/orders/{order_id}` returned four items, three payments and two reviews, matching a direct FastAPI request. The order status remained `delivered`. `GET /api/analytics` reported BRL 16,008,884.46 in recorded payments, one additional four-star review and 99,441 orders. The frontend dependency installation and production build both succeeded with `npm ci` and `npm run build`.
5. **Baseline after cleanup.** After the test discarded the copy, the original database still held 99,441 orders, 103,886 payments and 99,224 reviews. Recorded payments totaled BRL 16,008,872.12.

## Independent M6 acceptance

M6 previously reported **90 passing tests and five additional M2 subtests** on M4 commit `b012cc4`. M6 marked defect M6-M4-001 as verified and closed on that revision. The earlier open report referred to commit `06b5869`.

The 47 tests above cover the three modules available in the M3 submission. M6's independent acceptance of this M3 revision is pending. The handoff includes database settings, test commands and sample requests for that run. [M6 integration handoff](integration.md)
