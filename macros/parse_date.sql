{% macro parse_date(col) %}
    COALESCE(
        TRY_STRPTIME(CAST({{ col }} AS VARCHAR), '%Y-%m-%d'),
        TRY_STRPTIME(CAST({{ col }} AS VARCHAR), '%m/%d/%Y'),
        TRY_STRPTIME(CAST({{ col }} AS VARCHAR), '%Y%m%d')
    )::DATE
{% endmacro %}
