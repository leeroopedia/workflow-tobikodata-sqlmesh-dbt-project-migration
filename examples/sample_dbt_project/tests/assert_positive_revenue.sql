-- Test that all customers have positive revenue

SELECT
    customer_id,
    total_revenue
FROM {{ ref('customer_orders') }}
WHERE total_revenue <= 0
