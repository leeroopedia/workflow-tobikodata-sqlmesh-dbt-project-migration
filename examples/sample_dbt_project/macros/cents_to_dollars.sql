{% macro cents_to_dollars(column_name) %}
    CAST({{ column_name }} AS DECIMAL) / 100
{% endmacro %}
