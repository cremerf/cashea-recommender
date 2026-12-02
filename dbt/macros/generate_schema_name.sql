{# Use the layer name as the exact schema (staging, intermediate, marts, ...), without the
   default "<target_schema>_" prefix, so the medallion layers read the same in Postgres. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}{{ target.schema }}{%- else -%}{{ custom_schema_name | trim }}{%- endif -%}
{%- endmacro %}
