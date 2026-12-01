# Olist data quality report

Olist published these anonymised Brazilian marketplace records on Kaggle. This profile counts logical CSV records after decoding UTF-8. An empty field counts as missing. Quoted newlines in reviews belong to the same record. [Olist dataset, version 2](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce/versions/2) · [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

The nine input files contain **1,550,922 records**. The reference run on the full dataset records PostgreSQL row counts and eight post-load reference checks in [the full import receipt](import_receipt.json).

## Source files and row identities

Duplicate excess counts every occurrence after the first. The review source key maps to a UNIQUE pair. PostgreSQL generates the physical review and geolocation row IDs.

| Table | CSV rows | Fields | Source key | Key duplicates | Full-row duplicates |
| --- | --- | --- | --- | --- | --- |
| category_translation | 71 | 2 | product_category_name | 0 | 0 |
| customers | 99,441 | 5 | customer_id | 0 | 0 |
| sellers | 3,095 | 4 | seller_id | 0 | 0 |
| products | 32,951 | 9 | product_id | 0 | 0 |
| orders | 99,441 | 8 | order_id | 0 | 0 |
| order_items | 112,650 | 7 | order_id, order_item_id | 0 | 0 |
| order_payments | 103,886 | 5 | order_id, payment_sequential | 0 | 0 |
| order_reviews | 99,224 | 7 | review_id, order_id | 0 | 0 |
| geolocation | 1,000,163 | 5 | One raw observation | n/a | 261,831 |

The [data dictionary](data_dictionary.csv) lists every CSV field, its PostgreSQL mapping, nullability, keys and units, plus the database-generated fields.

## Missing fields and date formats

All fields with at least one empty value appear below. Every other CSV field had zero empty values.

| Table | Field | Empty records | Share of table | Required by schema |
| --- | --- | --- | --- | --- |
| products | product_category_name | 610 | 1.85% | no |
| products | product_name_lenght | 610 | 1.85% | no |
| products | product_description_lenght | 610 | 1.85% | no |
| products | product_photos_qty | 610 | 1.85% | no |
| products | product_weight_g | 2 | 0.01% | no |
| products | product_length_cm | 2 | 0.01% | no |
| products | product_height_cm | 2 | 0.01% | no |
| products | product_width_cm | 2 | 0.01% | no |
| orders | order_approved_at | 160 | 0.16% | no |
| orders | order_delivered_carrier_date | 1,783 | 1.79% | no |
| orders | order_delivered_customer_date | 2,965 | 2.98% | no |
| order_reviews | review_comment_title | 87,656 | 88.34% | no |
| order_reviews | review_comment_message | 58,247 | 58.70% | no |

Timestamps use YYYY-MM-DD HH:MM:SS, with no source time-zone offset.

| Timestamp | Nonempty | Invalid nonempty |
| --- | --- | --- |
| order_purchase_timestamp | 99,441 | 0 |
| order_approved_at | 99,281 | 0 |
| order_delivered_carrier_date | 97,658 | 0 |
| order_delivered_customer_date | 96,476 | 0 |
| order_estimated_delivery_date | 99,441 | 0 |
| shipping_limit_date | 112,650 | 0 |
| review_creation_date | 99,224 | 0 |
| review_answer_timestamp | 99,224 | 0 |

Purchases span **2016-09-04 21:15:19** through **2018-10-17 17:30:18**. A missing milestone remains NULL. The following comparisons use only pairs with both timestamps.

| Start | End | Comparable orders | End before start |
| --- | --- | --- | --- |
| order_purchase_timestamp | order_approved_at | 99,281 | 0 |
| order_approved_at | order_delivered_carrier_date | 97,644 | 1,359 |
| order_delivered_carrier_date | order_delivered_customer_date | 96,475 | 23 |

The delivery dashboard should state its valid-pair denominator and report exclusions for each interval.

## Reference coverage before import

| Source field | Reference | Unmatched nonempty rows | Distinct unmatched keys |
| --- | --- | --- | --- |
| products.product_category_name | category_translation.product_category_name | 13 | 2 |
| orders.customer_id | customers.customer_id | 0 | 0 |
| orders.order_status | order_statuses.order_status | 0 | 0 |
| order_items.order_id | orders.order_id | 0 | 0 |
| order_items.product_id | products.product_id | 0 | 0 |
| order_items.seller_id | sellers.seller_id | 0 | 0 |
| order_payments.order_id | orders.order_id | 0 | 0 |
| order_reviews.order_id | orders.order_id | 0 | 0 |

Each category below has products and lacks a published English translation. The reviewed import option copies its Portuguese key into the lookup with a NULL English label. The product rows keep their original category. Empty source categories remain NULL.

| Untranslated source key | Affected products |
| --- | --- |
| pc_gamer | 3 |
| portateis_cozinha_e_preparadores_de_alimentos | 10 |

## Customer, review and payment keys

- 99,441 distinct customer records link orders to 96,096 identifiable buyers with orders. 2,997 buyers placed at least two orders. Orders with an unresolved or ambiguous buyer mapping: 0. Use customer_unique_id for repeat purchases.
- 99,224 review rows carry 98,410 distinct review IDs. 789 IDs occur across multiple orders, representing 814 rows in excess of one per ID. The (review_id, order_id) pair has 0 duplicates.
- Payment values contain 0 negatives and 9 zeros. Nonempty amounts that are invalid or nonfinite: 0. 2,961 orders have multiple payment rows. Payment sequence identifies the component within an order. Instalments describe that component.
- Among all orders, 775 lack items, 1 lack payments and 768 lack reviews. Aggregate each child table per order before combining payment, item and review measures.

## Order statuses

| Order status | Orders |
| --- | --- |
| delivered | 96,478 |
| shipped | 1,107 |
| canceled | 625 |
| unavailable | 609 |
| invoiced | 314 |
| processing | 301 |
| created | 5 |
| approved | 2 |

## Geographic observations

The import retains all 1,000,163 geolocation observations across 19,015 postal prefixes, including 261,831 excess exact duplicate records. The identity column distinguishes stored rows. For address-level analysis, aggregate geography to one row per prefix before joining.

| Table | Invalid five-digit strings | Leading-zero rows | Rows absent from geo | Distinct absent prefixes |
| --- | --- | --- | --- | --- |
| customers | 0 | 23,995 | 278 | 157 |
| sellers | 0 | 1,027 | 7 | 7 |
| geolocation | 0 | 245,733 | 0 | 0 |

The geographic prefix is a lookup aid. The observed coverage and repeated coordinates make a raw address-to-geolocation foreign key unsuitable.
