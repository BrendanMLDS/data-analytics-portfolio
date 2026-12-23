CREATE VIEW qu_basket AS
SELECT transactions_id, count(*) AS lines, sum(product_qty) AS units, sum(product_amount) AS item_value
FROM qu_transactions_item GROUP BY transactions_id;
CREATE VIEW qu_orders AS
SELECT t.*, b.lines,b.units,b.item_value,u.location,u.age,u.register_date,
m.payment_method, s.traffic_source,s.traffic_medium,e.timestamp AS checkout_at,
CASE WHEN status='canceled' THEN 1 ELSE 0 END AS cancel_flag
FROM qu_transactions t
LEFT JOIN qu_basket b USING(transactions_id)
LEFT JOIN qu_users u ON u.user_id=t.user_id
LEFT JOIN qu_payment_method m USING(payment_method_id)
LEFT JOIN qu_sessions s ON s.sessions_id=t.sessions_id AND s.user_id=t.user_id
LEFT JOIN qu_events e ON e.sessions_id=t.sessions_id AND e.user_id=t.user_id AND e.event='checkout';
CREATE VIEW qu_checks AS
SELECT status,count(*) AS orders,sum(total_amount) AS header_idr,
sum(CASE WHEN lines IS NULL THEN 1 ELSE 0 END) AS missing_items,
sum(CASE WHEN item_value<>total_amount THEN 1 ELSE 0 END) AS disagreements,
sum(CASE WHEN traffic_source IS NULL THEN 1 ELSE 0 END) AS unlinked
FROM qu_orders GROUP BY status;
