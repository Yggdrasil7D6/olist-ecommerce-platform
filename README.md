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

## Application startup and deliverables

The shared implementation reviewed at `2a0b1d2` contains M1's database files. This M2 contribution supplies the data layer. The following group-level settings depend on the application and final video.

| Item | What to add at integration |
| --- | --- |
| FastAPI | M3/M4 supply the actual backend directory, dependency file, ASGI module and database settings. Record the tested launch command and one working endpoint here. |
| React/Vite | M4 supplies the frontend directory, lockfile, API base URL and working development command. Record the local page URL after the end-to-end test. |
| Application tests | M6 supplies the API test command and result for the integrated revision. |
| Group video | M4 supplies the accessible 5–8 minute video URL for this README and the final PDF. |

The submission uses the shared group repository. [Source repository](https://github.com/Yggdrasil7D6/olist-ecommerce-platform)
