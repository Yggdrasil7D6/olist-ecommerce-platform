# olist-ecommerce-platform

A database-centric e-commerce platform for transaction management and business analytics using the Olist dataset.

The data layer can be run independently on PostgreSQL. The commands below start in the root of the group repository, where `db`, `scripts` and `docs` appear together.

## Project structure

| Location | Contents |
| --- | --- |
| `db/schema.sql` and `db/schema_tests.sql` | M1's tables, constraints, indexes and rollback-based schema tests |
| `docs/member1/` | Database design and editable ER diagram |
| `scripts/profile_olist.py` | Offline pandas profile and reproducible order-linked samples |
| `scripts/import_olist.py` | Transactional PostgreSQL import |
| `scripts/verify_olist.py` | Source-to-database content comparison, including duplicate counts |
| `scripts/olist_layout.py` and `docs/member2/data_dictionary.csv` | Shared source-file, field, type and key definitions |
| `docs/member2/` | Quality report, full import receipt, validation results and report section |
| `tests/test_m2_import.py` | Import rollback and retry tests using a dedicated temporary database |

## Data and dependencies

Download version 2 of Olist's **Brazilian E-Commerce Public Dataset**. Unzip the nine CSVs directly into `data/raw/`. The category translation file is one of the nine. The tested archive has SHA-256 `967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784`. Keep the CSVs as published, including original headers and multiline review text. The dataset is attributed to Olist under CC BY-NC-SA 4.0. The two additional reference rows used during import are documented in the quality report. [Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce/versions/2) · [Versioned ZIP](https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce?datasetVersionNumber=2) · [Data license](https://creativecommons.org/licenses/by-nc-sa/4.0/)

The tested environment used 64-bit Windows, Python 3.9.10, pandas 2.2.3, psycopg2 2.9.10 and PostgreSQL 16.16 with UTF-8 encoding. Install Python and a local PostgreSQL server. The shell examples use PowerShell and the PostgreSQL client tools. The database owner needs permission to create tables and temporary tables in the test database.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-m2.txt
$env:PGHOST = "localhost"
$env:PGPORT = "5432"
$env:PGUSER = "postgres"
~~~

Use your own PostgreSQL host, port and role if they differ. Commands with `--prompt-password` read the password interactively. A configured PostgreSQL password file also works when the flag is omitted. On macOS or Linux use `.venv/bin/python` and set the same PostgreSQL connection variables in your shell.

## Inspect the source data

This step needs only Python and the extracted CSVs. It writes a fresh profile and a linked sample. Supply a new sample folder name for each export.

~~~powershell
.\.venv\Scripts\python.exe scripts/profile_olist.py --data-dir data/raw --report local-results/quality_report.md --sample-rows 10000 --sample-dir data/sample-d1
~~~

The D1 pilot contains exactly 10,000 logical CSV records across the nine files. Orders are selected in order-ID order, together with all their child rows and referenced parents. About one tenth of the pilot is reserved for geography, with matching postal prefixes selected first in source order. Use `--report` alone to profile the data. For a larger test, use `--sample-orders 10000 --sample-dir data/sample-orders-10000`. That mode retains all geographic observations for the selected address prefixes and produced 707,832 records for 10,000 orders.

## Create the database and import

Use a new UTF-8 database for each independent run. Run M1's schema once in that database. If the PostgreSQL client executables are outside your PATH, use SQL Shell (psql) or create the database in pgAdmin and execute the two SQL files from Query Tool.

~~~powershell
createdb -W -E UTF8 -T template0 olist_m2_full
psql -X -W -v ON_ERROR_STOP=1 -d olist_m2_full -f db/schema.sql
psql -X -W -v ON_ERROR_STOP=1 -d olist_m2_full -f db/schema_tests.sql
.\.venv\Scripts\python.exe scripts/import_olist.py --database olist_m2_full --data-dir data/raw --keep-untranslated --prompt-password --receipt local-results/full-import.json
~~~

`--keep-untranslated` explicitly retains a Portuguese category when the English label is unavailable. The full run inserts 71 source translation rows and two extra Portuguese keys with NULL English labels. Omitting the flag makes an untranslated category stop the import. After the schema seeds eight statuses, the importer stages each CSV, loads all nine tables in dependency order, verifies counts and checks all eight foreign keys before committing. A failed import rolls back the data. An occupied target is rejected so a retry preserves existing application records. For the D1 pilot, repeat these steps in a separate new database such as `olist_m2_sample` and substitute `data/sample-d1`. [Quality findings](docs/member2/quality_report.md) · [Full receipt](docs/member2/import_receipt.json)

## Verify the data and run the tests

Run the content comparison on a freshly imported snapshot, before adding application reviews or payments. It compares both directions across every source field using `EXCEPT ALL`, including the number of times each row occurs. The expected data includes the documented lookup additions. Every table should report `missing=0  extra=0`.

~~~powershell
.\.venv\Scripts\python.exe scripts/verify_olist.py --database olist_m2_full --data-dir data/raw --prompt-password
~~~

The importer integration test creates and removes a uniquely named test database on the same server. The role running this test needs `CREATEDB`. The following commands prompt once for the password. With a configured PostgreSQL password file, omit the `OLIST_TEST_PROMPT` setting. [Validation results](docs/member2/validation.md)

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

The shared FastAPI app exposes the following read and write routes. [Interactive API docs](http://127.0.0.1:8000/docs)

- `GET /orders` takes `customer_unique_id` and optional `limit` and `offset`. `GET /orders/{order_id}` returns the order with separate `items`, `payments` and `reviews` arrays.
- `GET /products` takes optional `category`, `keyword`, `min_price`, `max_price`, `limit` and `offset`. Use a source category key such as `cama_mesa_banho`, or send `category=` for uncategorized products. Keyword search matches a literal substring of the product ID or category, ignoring case. Price bounds are inclusive. `GET /products/categories` returns the keys and display labels used by the catalog.
- `GET /analytics` returns the dashboard data from seven M5 views. Set `top` to limit each category, seller or buyer ranking independently. The default is 10, and the accepted range is 1–25.
- `POST /reviews` records an order review and returns its generated row ID. A repeated review ID on the same order returns 409.
- `POST /orders/{order_id}/payments` appends a simulated BRL payment and returns its order-local sequence. Each successful request adds a payment.

Response amounts are decimal strings in BRL. The app entry point is `backend.main:app`. Vite forwards `/api/` to the local FastAPI server during development, with `OLIST_API_TARGET` available in the frontend terminal to override the target.

M3 provides the write API contract, an editable architecture diagram, the end-to-end business flow and regression instructions. [M6 handoff](docs/member3/integration.md) · [D5 regression results](docs/member3/regression.md)

## Remaining integration and deliverables

M4 provides the interface report, a verification handoff and material for the final video. [Report section](docs/member4/report_section.md) · [Integration handoff](docs/member4/integration_handoff.md) · [Performance summary](docs/member4/performance_summary.md) · [M4 demo script](docs/member4/demo_script.md)

The shared implementation reviewed at `2a0b1d2` contains M1's database files. This M2 contribution supplies the data layer. The following group-level settings depend on the application and final video.

| Item | What to add at integration |
| --- | --- |
| React/Vite | Record the integrated demo flow. |
| Application tests | M6 supplies the API test command and result for the integrated revision. |
| Group video | M4 supplies the accessible 5–8 minute video URL for this README and the final PDF. |

The submission uses the shared group repository. [Source repository](https://github.com/Yggdrasil7D6/olist-ecommerce-platform)
