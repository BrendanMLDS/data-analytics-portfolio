-- SQLite. The date is the purchase date of a subsequently delivered order.
-- Use cents for aggregation and keep items without translated categories.
CREATE UNIQUE INDEX buyers ON olist_customers_dataset(customer_id);
CREATE UNIQUE INDEX products ON olist_products_dataset(product_id);
CREATE UNIQUE INDEX labels ON product_category_name_translation(product_category_name);
CREATE UNIQUE INDEX orders ON olist_orders_dataset(order_id);
CREATE UNIQUE INDEX lines ON olist_order_items_dataset(order_id,order_item_id);
CREATE TABLE sold AS
SELECT o.order_id, c.customer_unique_id AS buyer, i.seller_id,
       date(o.order_purchase_timestamp) AS day,
       coalesce(t.product_category_name_english,p.product_category_name,'Unclassified') AS category,
       cast(round(i.price*100) AS integer) AS cents
FROM olist_orders_dataset o JOIN olist_order_items_dataset i USING(order_id)
JOIN olist_customers_dataset c USING(customer_id)
LEFT JOIN olist_products_dataset p USING(product_id)
LEFT JOIN product_category_name_translation t USING(product_category_name)
WHERE o.order_status='delivered' AND o.order_purchase_timestamp >= '2018-01-01'
 AND o.order_purchase_timestamp < '2018-08-01';

CREATE VIEW study AS
SELECT *, CASE WHEN day<'2018-05-01' THEN 'Feb-Apr' ELSE 'May-Jul' END AS period,
 CASE WHEN day<'2018-05-01' THEN 89 ELSE 92 END AS days
FROM sold WHERE day>='2018-02-01';

CREATE VIEW performance AS
SELECT period,days,count(distinct buyer) buyers,count(distinct order_id) orders,
 count(*) items,sum(cents)/100.0 gmv, sum(cents)/100.0/days daily_gmv,
 count(distinct order_id)*1.0/days daily_orders,avg(cents)/100.0 item_value,
 sum(cents)/100.0/count(distinct order_id) aov
FROM study GROUP BY period,days;

-- Signed losses allow category gains to offset losses.
CREATE VIEW category_gap AS
SELECT category, sum(iif(days=89,cents,0))/100.0 earlier,
 sum(iif(days=92,cents,0))/100.0 later,
 sum(iif(days=89,cents*92.0/89,-cents))/100 gap,
 sum(days=89)/89.0 earlier_items_day,sum(days=92)/92.0 later_items_day,
 avg(iif(days=89,cents,NULL))/100 earlier_price,avg(iif(days=92,cents,NULL))/100 later_price
FROM study GROUP BY category;

CREATE VIEW focus AS SELECT * FROM study
WHERE category IN (SELECT category FROM category_gap ORDER BY gap DESC LIMIT 2);
CREATE VIEW priority AS
SELECT category,seller_id, sum(iif(days=89,cents,0))/100.0 earlier,
 sum(iif(days=92,cents,0))/100.0 later,
 sum(iif(days=89,cents*92.0/89,-cents))/100 gap
FROM focus GROUP BY category,seller_id ORDER BY gap DESC,seller_id LIMIT 10;

-- Full-history reconciliation, before applying the diagnostic time window.
CREATE VIEW audit AS
SELECT count(distinct CASE WHEN i.order_id IS NULL THEN o.order_id END) missing_items,
 sum(cast(round(i.price*100) AS integer))/100.0 all_gmv,
 sum(CASE WHEN o.order_status='delivered' THEN cast(round(i.price*100) AS integer) ELSE 0 END)/100.0 delivered_gmv
FROM olist_orders_dataset o LEFT JOIN olist_order_items_dataset i USING(order_id);
