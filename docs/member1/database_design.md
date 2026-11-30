# E-Commerce Data Intelligence Platform
## Database Design & Architecture · Member 1 · Track 1

The proposal places PostgreSQL behind a FastAPI service and React interface. This release provides the relational foundation for customer order history, order detail, review and payment writes, sales ranking and customer-value analysis. The agreed implementation takes order creation and inventory management from the broader proposal as future extensions. Reviews in Olist belong to an order. Attributing a review to a particular product in a multi-item order would require an additional relationship.

### Model and grain

The nine CSVs map to nine relations, including category_translation. To satisfy the ten-table reading of the assignment, a tenth reference relation, order_statuses, defines accepted order states. The schema seeds its eight rows. It is independent of the CSV import. The accompanying olist.drawio is the physical ERD. Open it in diagrams.net via File → Open From → Device.

| Relation | One row represents | Identifier |
|---|---|---|
| customers | A source customer record and the address supplied for it | customer_id |
| orders | One order and lifecycle timestamps | order_id |
| order_items | One numbered item within an order | (order_id, order_item_id) |
| order_payments | One numbered payment component of an order | (order_id, payment_sequential) |
| order_reviews | A review associated with one order | review_row_id, with UNIQUE (review_id, order_id) |
| products | One source product and its descriptive measurements | product_id |
| sellers | One seller and its source address | seller_id |
| category_translation | One Portuguese category and an optional English label | product_category_name |
| geolocation | One source coordinate observation | generated geolocation_id |
| order_statuses | One permitted order status | order_status |

### Relationships and three key traps

Each order references one customer row and one status. Each item references exactly one order, product and seller. Each payment and review references exactly one order. Each parent permits zero or more children. A product can reference zero or one category, and each category can describe any number of products. A customer row can be loaded before an order exists. The schema does not impose one order per customer_id.

1. **Buyer identity.** orders.customer_id references customers.customer_id. A returning buyer can receive a different customer_id while retaining the same customer_unique_id. Join using customer_id, then filter or group by customer_unique_id for lifetime value. A UNIQUE constraint on customer_unique_id would reject legitimate repeat buyers.
2. **Item identity.** The source numbers items within each order. Item 1 in two orders is valid, and one product can appear on two lines of the same order. The pair (order_id, order_item_id) distinguishes both cases.
3. **Review identity.** A source review_id can appear on multiple orders. review_row_id identifies the physical row and UNIQUE (review_id, order_id) enforces the M3 duplicate rule. Different review IDs for the same order remain valid. If two CSV records share the exact pair, M2 must retain the evidence and resolve the conflict before promotion into this table.

### Normalization and transaction history

**1NF.** Items, payments and reviews each occupy their own rows. An order with two payment methods has two numbered payment rows. Each column stores one value at the declared grain.

**2NF.** Order status and purchase time depend on order_id and live in orders. Item price, freight, product and seller describe the identified order line. Payment type, installments and amount describe the complete payment key. Neither a line number nor a payment sequence identifies a transaction outside its order.

**3NF.** Within the modeled dependencies, customer addresses are attributes of the source customer record, product measurements depend on product_id, and the English category label depends on the Portuguese category key. Orders reference the customer and status rather than copying their descriptive attributes. Seller information is held once per seller. Raw geographic observations have their own identity. The model assumes neither ZIP → exact coordinates nor buyer → one address; 3NF here is a design assessment under these dependencies, not an empirical proof about every input row.

**Historical amounts.** order_items.price and freight_value preserve the recorded commercial terms for that line. order_payments.payment_value records what was assigned to that payment component. Two units of the same product may have different historical prices. A checkout may use a voucher and a card. Summing line prices measures merchandise value, while summing payment components measures recorded payments. Aggregate each child table to order_id before combining totals; directly joining two items to two payments produces four rows and inflates both totals. Olist has no authoritative current catalog price or inventory quantity. A catalog display based on observed prices should label its aggregation and time range.

### Index inventory

| Requested lookup | Physical PostgreSQL index | Intended access |
|---|---|---|
| customers(customer_unique_id) | idx_customers_unique_id | Find all source records for a buyer |
| orders(customer_id, order_purchase_timestamp) | idx_orders_customer_purchase | Retrieve a customer record's orders in time order |
| order_items(order_id) | order_items_pkey, leading column | Retrieve order lines |
| order_items(product_id) | idx_items_product | Find sales for a product |
| order_items(seller_id) | idx_items_seller | Find sales for a seller |
| order_reviews(order_id) | idx_reviews_order | Retrieve reviews of one order |
| order_payments(order_id) | order_payments_pkey, leading column | Retrieve all payment components |
| products(product_category_name) | idx_products_category | Filter a catalog by category |
| geolocation(zip_code_prefix) | idx_geo_zip | Find observations for a ZIP prefix |

The two composite primary keys supply the requested order lookups through their leftmost columns. Seven additional B-tree indexes cover the other requested access paths. PostgreSQL also creates indexes for primary keys and the review UNIQUE constraint. An index's existence does not guarantee plan selection.

### Team integration agreements for review

**M2 · Import.** Run schema.sql once per new database. Load category_translation → customers → sellers → products → orders → order_items → order_payments → order_reviews → geolocation. Read ZIP prefixes as text, preserving five digits; map geolocation_zip_code_prefix to zip_code_prefix. Import with explicit column lists and omit both generated IDs. Preserve CSV spellings product_name_lenght and product_description_lenght. Use NULL for missing optional category, text, measurements and milestones. For a nonempty category missing from the translation file, report the source key and insert a reference row with its original name and NULL English label before loading products, subject to team agreement. For required-field or key violations, retain the offending row in staging and report it. Use full geolocation observations with generated IDs. A ZIP can have many observations or no matching source location. Aggregate observations by ZIP before an analytical address join to avoid multiplying orders. Reloads should use a fresh test database or a team-managed staging/promotion workflow.

**M3 · Writes.** POST /reviews accepts review_id, order_id, review_score, review_creation_date and optional comment fields and answer timestamp; omit review_row_id. POST /orders/{order_id}/payments takes order_id from the route, plus payment_type, payment_installments and payment_value. Use decimal amounts with at most two fractional digits. In one transaction, look up the order and lock its row with SELECT ... FOR UPDATE before allocating the next payment_sequential (start at 1). All payment writers must use the same lock sequence; the composite PK guards conflicts. Bind values, insert, return the generated review key or payment pair, and commit as one unit. Roll back on error. Proposed responses: 201 for creation, 404 for a missing order, 409 for a duplicate pair, 422 for invalid input. Repeating a payment request after an uncertain network response needs an agreed idempotency mechanism before automatic retries. The status dictionary validates membership only; the schema defines no status-transition workflow.

**M5 · Performance.** On a disposable database populated by M2, run ANALYZE. Use a real buyer identifier and the same data, parameters and planner settings for both runs. Capture EXPLAIN (ANALYZE, BUFFERS) for this query with idx_customers_unique_id present. Begin a transaction, drop only that secondary index in the benchmark copy, repeat the query, then ROLLBACK. Record row counts, plan nodes, buffers and repeated warm-run timings for each condition. Repeat across volumes if reporting scalability. Broad aggregates can legitimately use a sequential scan. M5 supplies measured plans and timings after import.

~~~sql
SELECT o.order_id, o.order_purchase_timestamp
FROM customers AS c
JOIN orders AS o ON o.customer_id = c.customer_id
WHERE c.customer_unique_id = '<replace with a real buyer ID>'
ORDER BY o.order_purchase_timestamp DESC;
~~~

### Acceptance evidence and scope

See schema_test_results.txt for the empty-database run and exact PostgreSQL outcomes. The fixtures exercise identity rules and transaction boundaries. Production-volume CSV quality, API behavior, benchmark timings and teammate sign-off are separate integration checks.

Dataset: Olist, Brazilian E-Commerce Public Dataset. https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
