-- SQLite. Aggregate item lines before joining sessions. Preserve unlinked orders.
CREATE UNIQUE INDEX tx ON transactions(transactions_id);
CREATE UNIQUE INDEX lines ON transactions_items(transaction_items_id);
CREATE UNIQUE INDEX visits ON sessions(sessions_id);
CREATE UNIQUE INDEX buyers ON users(user_id);
CREATE UNIQUE INDEX sku ON products(product_id);
CREATE UNIQUE INDEX city ON locations(locations_id);
CREATE UNIQUE INDEX pay ON payment_methods(payment_method_id);
CREATE UNIQUE INDEX offer ON vouchers(voucher_id);
CREATE UNIQUE INDEX event_key ON events(event_id);

CREATE TABLE orders AS
WITH basket AS (
 SELECT transactions_id,sum("product qty") units,sum("product amount") value
 FROM transactions_items GROUP BY transactions_id
)
SELECT t.*, b.units,b.value, substr(transactions_timestamps,1,4) yr,
 substr(transactions_timestamps,1,7) month, v.voucher, p.payment_method,l.location,
 coalesce(s.traffic_source,'Unattributed') source, s.sessions_id IS NULL missing_session
FROM transactions t LEFT JOIN basket b USING(transactions_id)
LEFT JOIN sessions s USING(sessions_id)
LEFT JOIN users u ON u.user_id=t.user_id LEFT JOIN locations l USING(locations_id)
LEFT JOIN payment_methods p USING(payment_method_id) LEFT JOIN vouchers v USING(voucher_id);

-- Rank over all history, including December 2019, before filtering reporting years.
CREATE TABLE sales AS
SELECT *,row_number() OVER (PARTITION BY user_id ORDER BY transactions_timestamps,transactions_id) seq,
 min(month) OVER (PARTITION BY user_id) cohort
FROM orders WHERE status='completed' AND yr<='2022';

CREATE VIEW annual AS
WITH visits AS (
 SELECT substr(visits_timestamps,1,4) yr,count(*) sessions,count(distinct user_id) active
 FROM sessions GROUP BY 1
), totals AS (
 SELECT yr,count(*) attempts,sum(status='completed') completed,
 avg(status='completed') completion_rate, avg(voucher_id<>4) voucher_rate
 FROM orders GROUP BY yr
), revenue AS (
 SELECT yr,sum(value) gmv,avg(value) aov,avg(units) basket_size,sum(seq=1) new_buyers,
 sum(iif(seq=1,value,0)) first_gmv,sum(iif(seq>1,value,0)) returning_gmv,
 avg(iif(seq=1,value,NULL)) first_aov,sum(value*missing_session) unattributed_gmv
 FROM sales GROUP BY yr
)
SELECT * FROM totals JOIN visits USING(yr) JOIN revenue USING(yr)
WHERE yr BETWEEN '2020' AND '2022' ORDER BY yr;

CREATE VIEW rfm AS
SELECT user_id,cast(julianday('2023-01-01')-julianday(substr(max(transactions_timestamps),1,10)) AS integer) recency,
 count(*) frequency,sum(value) monetary FROM sales GROUP BY user_id;

CREATE VIEW categories AS
SELECT yr,product_category,sum("product amount") gmv,sum("product qty") units,
 sum(iif(seq=1,"product amount",0)) first_gmv
FROM sales JOIN transactions_items USING(transactions_id) JOIN products USING(product_id)
WHERE yr>='2020' GROUP BY yr,product_category;

CREATE VIEW retention AS
WITH counts AS (
 SELECT cohort,month,count(distinct user_id) buyers FROM sales GROUP BY cohort,month
)
SELECT cohort,month,buyers, buyers*1.0/first_value(buyers) OVER
 (PARTITION BY cohort ORDER BY month) active_share FROM counts ORDER BY cohort,month;
