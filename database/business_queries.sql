-- 1. Qual e o faturamento total?
SELECT COALESCE(SUM(o.total_amount), 0) AS total_revenue
FROM orders AS o
WHERE o.order_id IN (
    SELECT p.order_id
    FROM payments AS p
    WHERE p.payment_status = 'approved'
);

-- 2. Qual e o faturamento de cada mes?
SELECT
    date_trunc('month', o.order_date)::date AS month,
    SUM(o.total_amount) AS revenue
FROM orders AS o
INNER JOIN payments AS p ON p.order_id = o.order_id
WHERE p.payment_status = 'approved'
GROUP BY date_trunc('month', o.order_date)
ORDER BY month;

-- 3. Quais sao os cinco produtos mais vendidos?
SELECT
    p.product_id,
    p.name AS product_name,
    SUM(oi.quantity) AS units_sold
FROM order_items AS oi
INNER JOIN products AS p ON p.product_id = oi.product_id
INNER JOIN payments AS pay ON pay.order_id = oi.order_id
WHERE pay.payment_status = 'approved'
GROUP BY p.product_id, p.name
ORDER BY units_sold DESC, product_name
LIMIT 5;

-- 4. Quais sao os cinco clientes que mais gastaram?
SELECT
    c.customer_id,
    c.name AS customer_name,
    SUM(o.total_amount) AS total_spent
FROM customers AS c
INNER JOIN orders AS o ON o.customer_id = c.customer_id
INNER JOIN payments AS p ON p.order_id = o.order_id
WHERE p.payment_status = 'approved'
GROUP BY c.customer_id, c.name
ORDER BY total_spent DESC, customer_name
LIMIT 5;

-- 5. Qual e o ticket medio dos pedidos entregues?
SELECT ROUND(AVG(total_amount), 2) AS average_delivered_order_value
FROM orders
WHERE status = 'delivered';

-- 6. Quantos pedidos existem em cada status?
SELECT status, COUNT(*) AS order_count
FROM orders
GROUP BY status
ORDER BY order_count DESC, status;

-- 7. Qual e o tempo medio de entrega por estado?
SELECT
    c.state,
    ROUND(AVG(s.delivered_at::date - o.order_date::date), 2) AS average_delivery_days
FROM shipments AS s
INNER JOIN orders AS o ON o.order_id = s.order_id
INNER JOIN customers AS c ON c.customer_id = o.customer_id
WHERE s.delivered_at IS NOT NULL
GROUP BY c.state
ORDER BY average_delivery_days, c.state;

-- 8. Qual transportadora possui mais entregas atrasadas?
SELECT
    carrier_name,
    COUNT(*) FILTER (WHERE is_late) AS late_deliveries
FROM vw_delivery_performance
WHERE delivered_at IS NOT NULL
GROUP BY carrier_name
HAVING COUNT(*) FILTER (WHERE is_late) > 0
ORDER BY late_deliveries DESC, carrier_name
LIMIT 1;

-- 9. Qual e a taxa de devolucao por categoria?
WITH category_orders AS (
    SELECT DISTINCT
        p.category_id,
        oi.order_id
    FROM order_items AS oi
    INNER JOIN products AS p ON p.product_id = oi.product_id
    INNER JOIN orders AS o ON o.order_id = oi.order_id
    WHERE o.status = 'delivered'
)
SELECT
    c.name AS category_name,
    COUNT(DISTINCT r.order_id) AS returned_orders,
    COUNT(DISTINCT co.order_id) AS delivered_orders,
    ROUND(
        100.0 * COUNT(DISTINCT r.order_id)
        / NULLIF(COUNT(DISTINCT co.order_id), 0),
        2
    ) AS return_rate_percent
FROM categories AS c
INNER JOIN category_orders AS co ON co.category_id = c.category_id
LEFT JOIN returns AS r ON r.order_id = co.order_id
GROUP BY c.category_id, c.name
ORDER BY return_rate_percent DESC, category_name;

-- 10. Como o faturamento de cada mes se compara ao mes anterior?
WITH monthly_revenue AS (
    SELECT
        date_trunc('month', o.order_date)::date AS month,
        SUM(o.total_amount) AS revenue
    FROM orders AS o
    INNER JOIN payments AS p ON p.order_id = o.order_id
    WHERE p.payment_status = 'approved'
    GROUP BY date_trunc('month', o.order_date)
),
revenue_comparison AS (
    SELECT
        month,
        revenue,
        LAG(revenue) OVER (ORDER BY month) AS previous_month_revenue
    FROM monthly_revenue
)
SELECT
    month,
    revenue,
    previous_month_revenue,
    revenue - previous_month_revenue AS absolute_change,
    ROUND(
        100.0 * (revenue - previous_month_revenue)
        / NULLIF(previous_month_revenue, 0),
        2
    ) AS percentage_change
FROM revenue_comparison
ORDER BY month;

