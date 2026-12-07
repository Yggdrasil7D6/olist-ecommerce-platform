# Olist E-commerce Platform

A PostgreSQL-backed application for looking up orders and products, exploring sales and delivery analytics, and recording reviews and simulated payments. React renders the web interface and FastAPI serves the database operations.

## Get the integrated application

Start with the [integrated application snapshot](https://github.com/Yggdrasil7D6/olist-ecommerce-platform/tree/0aa7dd8b5eec206633ca5c1d23341ba1374a5559) from the `m3-write-transactions` branch. It contains the database schema, data scripts, backend, frontend, and application tests used below. [Download the snapshot as a ZIP](https://github.com/Yggdrasil7D6/olist-ecommerce-platform/archive/0aa7dd8b5eec206633ca5c1d23341ba1374a5559.zip)

~~~powershell
git clone https://github.com/Yggdrasil7D6/olist-ecommerce-platform.git
cd olist-ecommerce-platform
git switch --detach 0aa7dd8b5eec206633ca5c1d23341ba1374a5559
~~~

If you download the ZIP, extract it and run the remaining commands from the folder containing `db/`, `backend/`, and `frontend/`. The independent Member 6 test files and results are available in [PR #4](https://github.com/Yggdrasil7D6/olist-ecommerce-platform/pull/4) and are documented under **Independent QA** below.

## Project structure

Paths in this table refer to the integrated application snapshot.

| Location | Contents |
| --- | --- |
| `db/schema.sql` and `db/schema_tests.sql` | PostgreSQL tables, constraints, indexes and schema tests |
| `db/analytics_views.sql` and `db/analytics_queries.sql` | Views and queries for the analytics dashboard and evaluation |
| `scripts/` and `requirements-m2.txt` | Data profiling, sample generation, transactional import and source-to-database verification |
| `backend/` | FastAPI order, product, analytics, review and payment routes |
| `frontend/` | React/Vite interface and npm lockfile |
| `tests/` | Import, analytics and write-transaction tests in the integrated snapshot |
| `docs/` | Database design, data dictionary, quality findings, API handoff and benchmark evidence |

## Data and dependencies

The integrated snapshot was tested with Python 3.12.16 and PostgreSQL 16.16. Install Python 3.12, a PostgreSQL server and its command-line clients (`psql` and `createdb`), and Node.js with npm. The locked frontend requires Node.js 20.19+ on the 20.x line, or 22.12+. The examples use Windows PowerShell.

Download version 2 of Olist's **Brazilian E-Commerce Public Dataset** and extract the nine CSVs directly into `data/raw/`. The category translation file is one of the nine. Keep the original CSV headers and quoted line breaks in review text. The tested ZIP has SHA-256 `967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784`. [Olist dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce/versions/2) · [Versioned ZIP](https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce?datasetVersionNumber=2) · [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-m2.txt -r backend/requirements.txt
$env:PGHOST = "localhost"
$env:PGPORT = "5432"
$env:PGUSER = "postgres"
$env:PGDATABASE = "olist_m2_full"
~~~

Adjust the PostgreSQL host, port and role to match your installation. The setup below uses a role that can create a database and owns the resulting tables. On macOS/Linux, use `.venv/bin/python` and set the same connection variables with `export`.

## Create the database and import

Use a new UTF-8 database for an independent run. `createdb`, `psql` and the import script prompt for the PostgreSQL password in these commands.

~~~powershell
createdb -W -E UTF8 -T template0 $env:PGDATABASE
psql -X -W -v ON_ERROR_STOP=1 -d $env:PGDATABASE -f db/schema.sql
.\.venv\Scripts\python.exe scripts/import_olist.py --database $env:PGDATABASE --data-dir data/raw --keep-untranslated --prompt-password --receipt local-results/full-import.json
psql -X -W -v ON_ERROR_STOP=1 -d $env:PGDATABASE -f db/analytics_views.sql
~~~

The full load retains all 1,550,922 CSV records. The `--keep-untranslated` option retains two Portuguese category keys with SQL NULL English labels. The schema seeds eight order statuses. The importer checks all eight foreign keys and reconciles row counts before commit. [Data quality report](docs/member2/quality_report.md) · [Full import receipt](docs/member2/import_receipt.json) · [Data dictionary](docs/member2/data_dictionary.csv)

## Start the application

In the repository root, keep the PostgreSQL settings from setup. Supply the password for the backend through a PostgreSQL password file or the session-local `PGPASSWORD` variable, then start FastAPI.

~~~powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
~~~

Open a second terminal in the repository root and start the frontend.

~~~powershell
cd frontend
npm ci
npm run dev
~~~

- Open the [React order lookup](http://127.0.0.1:5173/). On the full dataset, buyer `0aadc1d26d1c8b88a52c39a533ccea93` has two orders. Order `ca0400dec2c292340c373e63b1c2c597` initially has four items, two payment records and one review.
- Open the [product catalog](http://127.0.0.1:5173/products) and try **bed bath table** with a price range of **50–100 BRL**. The displayed price is the lowest recorded item price for each product, excluding freight.
- Open the [analytics dashboard](http://127.0.0.1:5173/analytics) for trends, rankings, buyer value, delivery metrics and review scores. The SQL views are installed by the last command in the import section.
- Use the [interactive API docs](http://127.0.0.1:8000/docs) to submit an order review or a simulated payment on a local test database. Refresh the order detail to see the recorded row. [Write API examples and architecture](https://github.com/Yggdrasil7D6/olist-ecommerce-platform/blob/0aa7dd8b5eec206633ca5c1d23341ba1374a5559/docs/member3/integration.md)

Vite forwards `/api/` to FastAPI on port 8000. If you use a different backend address, set `OLIST_API_TARGET` in the frontend terminal. The API health endpoint is [`/health`](http://127.0.0.1:8000/health).

## Run the data and application checks

Run these checks from the repository root in a terminal with the PostgreSQL settings from setup. Compare a fresh import before submitting demo reviews or payments. The verifier checks typed fields and duplicate counts in both directions. Each table should report `missing=0  extra=0`.

~~~powershell
.\.venv\Scripts\python.exe scripts/verify_olist.py --database $env:PGDATABASE --data-dir data/raw --prompt-password
psql -X -W -v ON_ERROR_STOP=1 -d $env:PGDATABASE -f db/schema_tests.sql
~~~

The import and write-transaction tests create their own temporary databases. Set the maintenance database name and use a role with `CREATEDB`. Use a PostgreSQL password file or session-local `PGPASSWORD` for the test connection.

~~~powershell
$env:OLIST_TEST_ADMIN_DB = "postgres"
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_m2_import.py -v
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-test.txt
.\.venv\Scripts\python.exe -m pytest -q tests/test_write_transactions.py
~~~

For the M5 full-dataset analytics tests and index benchmark, follow the [analytics setup and queries](docs/member5/analytics_design.md#gate-2-acceptance-on-olist-v2) and [benchmark protocol](docs/member5/experiment_protocol.md#reproduction). The analytics tests expect a pristine full load named `olist_m5_bench`.

### Independent QA

The [integration regression report](https://github.com/Yggdrasil7D6/olist-ecommerce-platform/blob/0aa7dd8b5eec206633ca5c1d23341ba1374a5559/docs/member3/regression.md) records the schema, importer, live API and frontend checks. Member 6's additional integration tests and browser acceptance evidence are in a separate [PR #4](https://github.com/Yggdrasil7D6/olist-ecommerce-platform/pull/4). See the [QA results](https://github.com/Yggdrasil7D6/olist-ecommerce-platform/blob/35c0e059483ebb4ff0b8f5baf76986f3d75dca0c/docs/member6/test_results.md) for the tested revision and scope.

## Inspect the source data

Generate the profiling report or a smaller order-linked pilot before a full load. Use a new output directory for each sample.

~~~powershell
.\.venv\Scripts\python.exe scripts/profile_olist.py --data-dir data/raw --report local-results/quality_report.md --sample-rows 10000 --sample-dir data/sample-d1
~~~

The pilot contains 10,000 logical CSV records across the nine files, with 1,381 orders and the referenced parent and child records. To import the pilot, use a separate UTF-8 database and pass `--data-dir data/sample-d1` to the importer. Use `--sample-orders 10000` with a new sample directory for the larger order-linked sample. Use the full dataset to reproduce the example order and the benchmark.

<details>
<summary>Data-layer test commands and original integration notes</summary>

~~~powershell
$env:OLIST_TEST_ADMIN_DB = "postgres"
$env:OLIST_TEST_PROMPT = "1"
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_m2_import.py -v
~~~

## Start the application

Use the database created and imported above. In the repository root, point libpq at that database with the same `PGHOST`, `PGPORT` and `PGUSER` settings. Provide its password with the PostgreSQL password file or a session-local `PGPASSWORD`.

```powershell
$env:PGDATABASE = "olist_m2_full"
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

In another terminal, start React from `frontend/`. Use Node.js 20.19+ or 22.12+ on a supported release line.

```powershell
cd frontend
npm ci
npm run dev
```

Open [the order lookup page](http://127.0.0.1:5173). On the full Olist v2 snapshot, search for buyer `0aadc1d26d1c8b88a52c39a533ccea93`. The buyer has two orders. Order `ca0400dec2c292340c373e63b1c2c597` has four items, two payments and one review. A sampled database may require a different buyer ID.

Open [the product catalog](http://127.0.0.1:5173/products) and try **bed bath table** with a price range of **50–100 BRL**. The displayed price is the lowest recorded `order_items.price` for each product, excluding freight. Products without a recorded price appear in unpriced searches and are excluded when either price bound is set.

Install M5's views in the database you imported, then open the dashboard. [Analytics dashboard](http://127.0.0.1:5173/analytics)

```powershell
psql -X -W -v ON_ERROR_STOP=1 -d $env:PGDATABASE -f db/analytics_views.sql
```

The dashboard shows monthly trends, category and seller sales, buyer value, delivery performance and score distributions. Recorded payments cover all order statuses. Category and seller rankings use merchandise value before freight. [M5's view contract](docs/member5/analytics_design.md)

[API docs](http://127.0.0.1:8000/docs) describe the read routes.

- `GET /orders` takes `customer_unique_id` and optional `limit` and `offset`. `GET /orders/{order_id}` returns the order with separate `items`, `payments` and `reviews` arrays.
- `GET /products` takes optional `category`, `keyword`, `min_price`, `max_price`, `limit` and `offset`. Use a source category key such as `cama_mesa_banho`, or send `category=` for uncategorized products. Keyword search matches a literal substring of the product ID or category, ignoring case. Price bounds are inclusive. `GET /products/categories` returns the keys and display labels used by the catalog.
- `GET /analytics` returns the dashboard data from seven M5 views. Set `top` to limit each category, seller or buyer ranking independently. The default is 10, and the accepted range is 1–25.

Amounts are decimal strings in BRL. The app entry point is `backend.main:app`. The read routers can be registered alongside the write routes. Vite forwards `/api/` to the local FastAPI server during development, with `OLIST_API_TARGET` available in the frontend terminal to override the target.

## Remaining integration and deliverables

M4 provides the interface report, a verification handoff and material for the final video. [Report section](docs/member4/report_section.md) · [Integration handoff](docs/member4/integration_handoff.md) · [Performance summary](docs/member4/performance_summary.md) · [M4 demo script](docs/member4/demo_script.md)

The shared implementation reviewed at `2a0b1d2` contains M1's database files. This M2 contribution supplies the data layer. The following group-level settings depend on the application and final video.

| Item | What to add at integration |
| --- | --- |
| FastAPI | Add the write router to the shared `backend.main:app` entry point. |
| React/Vite | Record the integrated demo flow. |
| Application tests | M6 supplies the API test command and result for the integrated revision. |
| Group video | M4 supplies the accessible 5–8 minute video URL for this README and the final PDF. |

The submission uses the shared group repository. [Source repository](https://github.com/Yggdrasil7D6/olist-ecommerce-platform)

</details>
