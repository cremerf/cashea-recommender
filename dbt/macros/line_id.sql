{# Stable line identity: md5 of the typed content plus the copy number among identical rows of
   the same sheet. Copies are indistinguishable, so numbering them is deterministic; the two
   sheets hold the same multiset in their overlap, so both produce the same keys. #}
{% macro line_id(content_hash, sheet_col, row_col) -%}
    {{ content_hash }} || '-' || row_number() over (
        partition by {{ content_hash }}, {{ sheet_col }} order by {{ row_col }}
    )
{%- endmacro %}
