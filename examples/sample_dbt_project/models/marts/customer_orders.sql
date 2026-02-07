{{
    config(
        materialized='table'
    )
}}

WITH orders AS (
    SELECT * FROM {{ ref('stg_orders') }}
),

aggregated AS (
    SELECT
        customer_id,
        COUNT(*) AS order_count,
        SUM(amount_dollars) AS total_revenue,
        AVG(amount_dollars) AS avg_order_value,
        MIN(order_date) AS first_order_date,
        MAX(order_date) AS last_order_date
    FROM orders
    GROUP BY customer_id
)

SELECT * FROM aggregated
