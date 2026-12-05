# Data Preparation and Quality Assurance

## Data Source and Profiling

The project uses version 2 of Olist’s Brazilian E-Commerce Public Dataset. The nine UTF-8 CSV files contain 1,550,922 records, including 99,441 orders placed from 4 September 2016 to 17 October 2018. Olist published the data under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). See the [Olist dataset, version 2](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce/versions/2).

Before import, pandas was used to check file headers, row counts, missing values, keys and timestamp formats. Postal prefixes were kept as text to preserve leading zeros in 23,995 customer records. The CSV parser preserved comments containing embedded line breaks. The field mappings are listed in the [data dictionary](data_dictionary.csv).

## Data Quality Findings

Table 1 summarizes the checks that affected the schema or import. Per-file counts and missing-value rates are available in the [data quality report](quality_report.md).

**Table 1. Key data-quality checks and handling**

| Check | Source finding | Treatment |
| --- | --- | --- |
| Buyer identity | 99,441 customer records represent 96,096 buyers. Of these, 2,997 placed repeat orders. | Join orders by `customer_id`. Group repeat purchases by `customer_unique_id`. |
| Order-item keys | The order and item number pair was unique across all 112,650 item rows. | Use (`order_id`, `order_item_id`) as the composite key. |
| Review keys | 789 review IDs appear on multiple orders. Deduplicating by review ID would discard 814 valid associations. | Preserve all 99,224 review–order pairs and enforce uniqueness on (`review_id`, `order_id`). |
| Product categories | 13 products use two categories with no English translation. Another 610 have no source category. | Keep the two Portuguese keys with `NULL` English labels. Leave absent categories as `NULL`. |
| Geolocation | 1,000,163 coordinate observations cover 19,015 postal prefixes. | Load all observations. Aggregate by postal prefix before joining address-level summaries. |
| Payments and dates | Nine payments were zero. In 1,359 orders, carrier handoff was recorded before approval. | Retain the source values and flag reversed intervals for delivery-time analysis. |

## PostgreSQL Import

The importer stages the CSVs in PostgreSQL and loads parent records before their dependent records. For example, customers are loaded before orders, and orders before items, payments and reviews. All inserts run in one transaction. The importer reconciles row counts and checks eight foreign keys before committing. A failure rolls back the load.

The full run stored 1,550,932 rows. The total includes 1,550,922 source records, two added category reference rows and eight order statuses seeded by the schema. The table counts and foreign-key results are recorded in the [full import receipt](import_receipt.json).

## Validation and Reproducibility

We ran the imports in separate UTF-8 databases on PostgreSQL 16.16. The verifier compared the typed source records with the stored values using `EXCEPT ALL` in both directions. This checks field values as well as the number of copies of repeated rows. Table 2 shows that all ten tables matched the expected records in every run.

**Table 2. Import and verification results**

| Import run | Source CSV records | Orders | Unmatched FK rows | Missing / extra rows |
| --- | ---: | ---: | ---: | ---: |
| 10,000-record pilot | 10,000 | 1,381 | 0 | 0 / 0 |
| 10,000-order sample | 707,832 | 10,000 | 0 | 0 / 0 |
| Full dataset | 1,550,922 | 99,441 | 0 | 0 / 0 |
| Full rerun from a clean copy | 1,550,922 | 99,441 | 0 | 0 / 0 |

In a separate test, a missing required city in the last CSV caused earlier inserts to roll back. After the file was corrected, the import succeeded on the same empty tables. A further attempt against the populated database was rejected and the stored records were preserved. See the [validation results](validation.md) for the test inputs and reproduction commands.

**Contribution statement.** Member 2 profiled the source files, documented field mappings and data-quality findings, implemented the sample and full import workflows, and verified the PostgreSQL load and its reproducibility.
