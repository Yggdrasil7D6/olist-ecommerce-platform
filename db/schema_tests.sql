-- Run in a test database after schema.sql. Each expected failure must match
-- both its SQLSTATE and its constraint. Everything is rolled back.
BEGIN;
SET LOCAL search_path = public;
INSERT INTO customers VALUES ('m1-c1','m1-buyer','01000','Sao Paulo','SP'),
                             ('m1-c2','m1-buyer','01000','Sao Paulo','SP');
INSERT INTO orders (order_id,customer_id,order_status,order_purchase_timestamp)
VALUES ('m1-o1','m1-c1','delivered','2018-01-01'), ('m1-o2','m1-c2','created','2018-02-01');
INSERT INTO sellers VALUES ('m1-s','01000','Sao Paulo','SP');
INSERT INTO products (product_id) VALUES ('m1-p');
INSERT INTO order_items VALUES
    ('m1-o1',1,'m1-p','m1-s','2018-01-02',12,2),
    ('m1-o1',2,'m1-p','m1-s','2018-01-02',12,2),
    ('m1-o2',1,'m1-p','m1-s','2018-02-02',14,2);
INSERT INTO order_reviews (review_id,order_id,review_score,review_creation_date)
VALUES ('m1-r','m1-o1',4,'2018-01-10'), ('m1-r','m1-o2',5,'2018-02-10');
INSERT INTO order_payments VALUES ('m1-o1',1,'voucher',1,0), ('m1-o1',2,'credit_card',1,28);

CREATE FUNCTION pg_temp.expect_rejection(label text, stmt text, expected_code text, expected_name text)
RETURNS void LANGUAGE plpgsql AS $$
DECLARE
    actual_name text;
BEGIN
    BEGIN
        EXECUTE stmt;
    EXCEPTION WHEN integrity_constraint_violation THEN
        GET STACKED DIAGNOSTICS actual_name = CONSTRAINT_NAME;
        IF SQLSTATE <> expected_code OR actual_name <> expected_name THEN
            RAISE;
        END IF;
        RAISE NOTICE 'PASS % [% / %]', label, SQLSTATE, actual_name;
        RETURN;
    END;
    RAISE EXCEPTION 'FAIL %: statement was unexpectedly accepted', label;
END;
$$;

SELECT pg_temp.expect_rejection('duplicate item key',
    'INSERT INTO order_items SELECT * FROM order_items WHERE order_id=''m1-o1'' AND order_item_id=1',
    '23505','order_items_pkey');
SELECT pg_temp.expect_rejection('unknown parent order',
    'INSERT INTO order_payments VALUES (''m1-absent'',1,''voucher'',1,10)',
    '23503','order_payments_order_id_fkey');
SELECT pg_temp.expect_rejection('negative payment',
    'UPDATE order_payments SET payment_value=-1 WHERE order_id=''m1-o1'' AND payment_sequential=1',
    '23514','order_payments_payment_value_check');
SELECT pg_temp.expect_rejection('unknown order status',
    'UPDATE orders SET order_status=''teleported'' WHERE order_id=''m1-o1''',
    '23503','orders_order_status_fkey');
SELECT pg_temp.expect_rejection('duplicate review within order',
    'INSERT INTO order_reviews (review_id,order_id,review_score,review_creation_date) VALUES (''m1-r'',''m1-o1'',5,now())',
    '23505','uq_review_order');
SELECT pg_temp.expect_rejection('duplicate payment sequence',
    'INSERT INTO order_payments VALUES (''m1-o1'',1,''voucher'',1,10)',
    '23505','order_payments_pkey');
DO $$
BEGIN
    IF (SELECT count(*) FROM orders JOIN customers USING (customer_id)
        WHERE customer_unique_id='m1-buyer') <> 2 THEN
        RAISE EXCEPTION 'Repeat-buyer lookup failed';
    END IF;
    RAISE NOTICE 'PASS repeat buyer, item numbering, shared review ID, zero and split payments';
END;
$$;
ROLLBACK;
