-- Apply once to a new database. Keep DDL and lookup data atomic.
BEGIN;
SET LOCAL search_path = public;

CREATE TABLE order_statuses (
    order_status text PRIMARY KEY
);
INSERT INTO order_statuses VALUES
    ('created'), ('approved'), ('invoiced'), ('processing'),
    ('shipped'), ('delivered'), ('unavailable'), ('canceled');

CREATE TABLE category_translation (
    product_category_name text PRIMARY KEY,
    product_category_name_english text
);

CREATE TABLE customers (
    customer_id text PRIMARY KEY,
    customer_unique_id text NOT NULL,
    customer_zip_code_prefix text NOT NULL CHECK (customer_zip_code_prefix ~ '^[0-9]{5}$'),
    customer_city text NOT NULL,
    customer_state varchar(2) NOT NULL
);

CREATE TABLE sellers (
    seller_id text PRIMARY KEY,
    seller_zip_code_prefix text NOT NULL CHECK (seller_zip_code_prefix ~ '^[0-9]{5}$'),
    seller_city text NOT NULL,
    seller_state varchar(2) NOT NULL
);

CREATE TABLE products (
    product_id text PRIMARY KEY,
    product_category_name text REFERENCES category_translation(product_category_name),
    product_name_lenght integer,
    product_description_lenght integer,
    product_photos_qty integer,
    product_weight_g integer,
    product_length_cm integer,
    product_height_cm integer,
    product_width_cm integer
);

CREATE TABLE orders (
    order_id text PRIMARY KEY,
    customer_id text NOT NULL REFERENCES customers(customer_id),
    order_status text NOT NULL REFERENCES order_statuses(order_status),
    order_purchase_timestamp timestamp NOT NULL,
    order_approved_at timestamp,
    order_delivered_carrier_date timestamp,
    order_delivered_customer_date timestamp,
    order_estimated_delivery_date timestamp
);

CREATE TABLE order_items (
    order_id text NOT NULL REFERENCES orders(order_id),
    order_item_id integer NOT NULL CHECK (order_item_id > 0),
    product_id text NOT NULL REFERENCES products(product_id),
    seller_id text NOT NULL REFERENCES sellers(seller_id),
    shipping_limit_date timestamp NOT NULL,
    price numeric(12,2) NOT NULL CHECK (price >= 0 AND price <> 'NaN'::numeric),
    freight_value numeric(12,2) NOT NULL CHECK (freight_value >= 0 AND freight_value <> 'NaN'::numeric),
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE order_payments (
    order_id text NOT NULL REFERENCES orders(order_id),
    payment_sequential integer NOT NULL CHECK (payment_sequential > 0),
    payment_type text NOT NULL,
    payment_installments integer NOT NULL CHECK (payment_installments >= 0),
    payment_value numeric(12,2) NOT NULL CHECK (payment_value >= 0 AND payment_value <> 'NaN'::numeric),
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE order_reviews (
    review_row_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    review_id text NOT NULL,
    order_id text NOT NULL REFERENCES orders(order_id),
    review_score smallint NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title text,
    review_comment_message text,
    review_creation_date timestamp NOT NULL,
    review_answer_timestamp timestamp,
    CONSTRAINT uq_review_order UNIQUE (review_id, order_id)
);

CREATE TABLE geolocation (
    geolocation_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    zip_code_prefix text NOT NULL CHECK (zip_code_prefix ~ '^[0-9]{5}$'),
    geolocation_lat double precision NOT NULL CHECK (geolocation_lat BETWEEN -90 AND 90),
    geolocation_lng double precision NOT NULL CHECK (geolocation_lng BETWEEN -180 AND 180),
    geolocation_city text NOT NULL,
    geolocation_state varchar(2) NOT NULL
);

-- Order-first composite primary keys already index order_items and order_payments by order_id.
CREATE INDEX idx_customers_unique_id ON customers(customer_unique_id);
CREATE INDEX idx_orders_customer_purchase ON orders(customer_id, order_purchase_timestamp);
CREATE INDEX idx_items_product ON order_items(product_id);
CREATE INDEX idx_items_seller ON order_items(seller_id);
CREATE INDEX idx_reviews_order ON order_reviews(order_id);
CREATE INDEX idx_products_category ON products(product_category_name);
CREATE INDEX idx_geo_zip ON geolocation(zip_code_prefix);
COMMIT;
