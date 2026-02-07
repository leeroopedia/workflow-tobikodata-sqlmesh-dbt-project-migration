{{
    config(
        materialized='view'
    )
}}

WITH source_orders AS (
    SELECT
        order_id,
        customer_id,
        order_date,
        status,
        amount_cents
    FROM {{ source('raw', 'orders') }}
),

transformed AS (
    SELECT
        order_id,
        customer_id,
        order_date,
        status,
        {{ cents_to_dollars('amount_cents') }} AS amount_dollars
    FROM source_orders
)

SELECT * FROM transformed
