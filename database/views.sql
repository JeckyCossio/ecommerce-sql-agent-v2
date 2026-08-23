CREATE OR REPLACE VIEW vw_order_summary AS
SELECT
    o.order_id,
    o.order_date,
    o.status,
    o.total_amount,
    c.customer_id,
    c.name AS customer_name,
    c.city AS customer_city,
    c.state AS customer_state
FROM orders AS o
INNER JOIN customers AS c ON c.customer_id = o.customer_id;

CREATE OR REPLACE VIEW vw_delivery_performance AS
SELECT
    s.order_id,
    s.carrier_name,
    s.estimated_delivery_date,
    s.delivered_at,
    CASE
        WHEN s.delivered_at IS NULL THEN NULL
        ELSE s.delivered_at::date > s.estimated_delivery_date
    END AS is_late
FROM shipments AS s;

