# Write API and integration handoff

The shared FastAPI application, `backend.main:app`, accepts order reviews and simulated payment records. To reproduce the examples below, use a test copy of the full Olist v2 database. Submit the JSON in Swagger UI at `/docs`, then open the order in the M4 interface or call `GET /orders/{order_id}` to check the result.

Check out the published branch and record its commit ID with the independent test results.

```sh
git clone --branch m3-write-transactions https://github.com/Yggdrasil7D6/olist-ecommerce-platform.git olist-m3
cd olist-m3
git rev-parse HEAD
```

## System architecture and business flow

![Clients, FastAPI read and write routes, PostgreSQL tables and views, and the Olist import process](architecture.png)

[Editable draw.io diagram](architecture.drawio)

1. **Import the baseline.** M1's `db/schema.sql` creates the tables and constraints. M2 imports the nine Olist CSV files and checks their contents against PostgreSQL with `scripts/verify_olist.py`. Installing `db/analytics_views.sql` makes the nine M5 views available.
2. **Find an order.** Users can filter the product catalog, search order history by `customer_unique_id`, and open an order by `order_id`. Vite forwards requests from `/api/` to FastAPI. The order detail route reads items, payments, and reviews separately so each collection retains its original row count.
3. **Record a review or payment.** Each POST validates the input, starts its own transaction, and locks the order. It returns the saved row with HTTP 201 after PostgreSQL commits the transaction.
4. **Check the business result.** Refresh the order to see its new review or numbered payment. In Analytics, the review increments its score bucket. A payment increases recorded spending for the buyer and the order's purchase month. Product sales rankings continue to use merchandise values from order items. [Analytics definitions](../member5/analytics_design.md)
5. **Verify the integration.** M3's tests exercise commits, rollbacks, concurrent requests, and readback through the M4 API. M6 can run its independent suite against the published revision. [D5 regression results](regression.md)

## POST /reviews

Send a JSON body with the `Content-Type: application/json` header.

```json
{
  "order_id": "ca0400dec2c292340c373e63b1c2c597",
  "review_id": "m3-review-demo-001",
  "review_score": 4,
  "review_creation_date": "2018-07-04T10:00:00",
  "review_answer_timestamp": "2018-07-04T12:30:00",
  "review_comment_title": "Delivery",
  "review_comment_message": "The parcel arrived on time."
}
```

| Field | Requirement |
| --- | --- |
| `order_id`, `review_id` | Required strings of 1 to 128 characters. Each must contain at least one non-whitespace character. Matching is exact and case-sensitive. |
| `review_score` | Required JSON integer from 1 to 5. |
| `review_creation_date` | Required questionnaire creation time. Supply an ISO local date and time without a timezone offset, matching the PostgreSQL `timestamp` column. |
| `review_answer_timestamp` | Optional questionnaire response time, in the same format. Omit it or send `null` if the time is unknown. |
| `review_comment_title`, `review_comment_message` | Optional strings. Quotes, line breaks, and multilingual text are accepted. Omit either field or send `null`. |

A successful request returns the saved fields and the database-generated integer `review_row_id`. Each pair of `review_id` and `order_id` may occur once. Repeating the pair returns 409 and preserves the original review, even when the new request changes the score or text. One order can have several distinct review IDs, and different orders can share a review ID. The database's `uq_review_order` constraint enforces this rule for imported rows and concurrent submissions alike.

## POST /orders/{order_id}/payments

For the example order, submit this body to `/orders/ca0400dec2c292340c373e63b1c2c597/payments`.

```json
{"payment_type": "voucher", "payment_installments": 1, "payment_value": "12.34"}
```

| Field | Requirement |
| --- | --- |
| `order_id` in the path | Required. The same identifier rules apply as for reviews. |
| `payment_type` | Required method name, such as `voucher` or `credit_card`. Supply 1 to 128 characters, including at least one non-whitespace character. |
| `payment_installments` | Required JSON integer from 0 to 2,147,483,647. The source model permits zero installments. |
| `payment_value` | Required finite amount from 0 to 9,999,999,999.99 BRL, representable in whole cents. JSON numbers and decimal strings are accepted. Fractions of a cent return 422. |

If the largest existing payment sequence on this order is 2, the API responds with HTTP 201 and the following row.

```json
{"order_id":"ca0400dec2c292340c373e63b1c2c597","payment_sequential":3,"payment_type":"voucher","payment_installments":1,"payment_value":"12.34"}
```

The first payment on an order receives sequence 1. Each subsequent payment receives the current maximum for that order plus one. Supplying `payment_sequential` in the request returns 422. Each successful POST adds one simulated payment record in PostgreSQL. Repeating the same request can therefore add a second payment. If a response is lost, inspect the order's payment list before deciding whether to retry.

## Transactions and status

Each request uses a separate psycopg2 connection at `READ COMMITTED` isolation. The first statement starts the transaction. A parameterized `SELECT ... FOR UPDATE` checks that the order exists and locks it. For payments, the next statement reads the maximum sequence after acquiring the lock, so a waiting writer sees the previous writer's commit. For reviews, `INSERT ... ON CONFLICT ON CONSTRAINT uq_review_order DO NOTHING RETURNING ...` detects duplicates atomically. All SQL statements bind request values as parameters.

The psycopg2 connection context commits on normal exit and rolls back when the operation raises an exception. The service closes the connection after either outcome. If PostgreSQL rejects the commit after a successful `INSERT ... RETURNING`, the caller receives an error. Generated review row IDs can have gaps.

Both routes accept existing orders in any of the eight fulfillment states and preserve the stored state. The allowed values are `created`, `approved`, `invoiced`, `processing`, `shipped`, `delivered`, `unavailable`, and `canceled`. A 201 on the review route means the rating is recorded and visible to later reads. The review model records questionnaire creation and answer times. A null answer time means the timestamp was unspecified.

| HTTP status | Meaning |
| --- | --- |
| 201 Created | The write committed. The response includes the saved row and its generated key. |
| 404 Not Found | The request was valid, but the order does not exist. |
| 409 Conflict | The review pair already exists, or the order's payment sequence conflicts or is exhausted. |
| 422 Unprocessable Entity | Input validation failed before a transaction started. Examples include missing or extra fields, invalid IDs, out-of-range values, timezone-aware timestamps, and NUL characters. |
| 500 Internal Server Error | An unexpected database write or commit error occurred. The response contains a generic description. |
| 503 Service Unavailable | A database connection or operation failed. If a payment's commit outcome is uncertain, check the order detail before retrying. |

Errors use the JSON `detail` field. Field validation produces a list of issues. Business errors use a string, for example `{"detail":"Order not found."}`.

## Setup and verification

Run the commands from the repository root. Set `PGHOST`, `PGPORT`, `PGUSER`, and `PGDATABASE` for your PostgreSQL instance and use local libpq credentials. The application role needs permission to lock order rows, insert into the two child tables, and use the review identity. M3 uses M4's FastAPI, Pydantic, psycopg2-binary, and Uvicorn runtime dependencies. The test requirements also install pytest and httpx. [Project setup and frontend startup](../../README.md#start-the-application)

```sh
python -m pip install -r backend/requirements-test.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

To run only the M3 tests, set `OLIST_TEST_ADMIN_DB` to a maintenance database such as `postgres` and use a role with `CREATEDB`. The suite creates a uniquely named test database, installs the real schema and views, and drops the database after the run.

```sh
python -m pytest -q tests/test_write_transactions.py
```

For the combined run, set `PGDATABASE=olist_m5_bench` to select the pristine full Olist v2 snapshot required by M5. Keep the maintenance database setting for M2 and M3.

```sh
python -m pip install -r requirements-m2.txt
python -m pytest -q tests
```
