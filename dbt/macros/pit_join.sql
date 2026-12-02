{#- Point-in-time join: for each row on the left, the feature row with the latest `ts_col` at or
    before `as_of` (+ pit_leak_days, 0 by default). One definition, used for both the training set
    and the scoring set, so training and serving read features the same way.

    Two physical strategies, same semantics:
      - lateral (default): ORDER BY ts DESC LIMIT 1 per left row (for daily snapshot tables);
      - range (valid_to_col given): versions are contiguous [valid_from, valid_to), so the row
        valid at as_of is the one with ts <= as_of < valid_to (set-based, for large left sides).
    Exposes <prefix>_feature_ts, <prefix>_max_source_ts and <prefix>_<column> (see pit_columns). -#}
{% macro pit_join(relation, keys, ts_col, as_of, prefix, columns, valid_to_col=none) -%}
{%- set cutoff -%}({{ as_of }} + make_interval(days => {{ var('pit_leak_days') }})){%- endset -%}
{%- if valid_to_col is none %}
left join lateral (
    select
        f.{{ ts_col }} as {{ prefix }}_feature_ts,
        f._max_source_ts as {{ prefix }}_max_source_ts
        {%- for c in columns %},
        f.{{ c }} as {{ prefix }}_{{ c }}
        {%- endfor %}
    from {{ relation }} f
    where {% for left_key, right_key in keys.items() %}f.{{ right_key }} = {{ left_key }} and {% endfor -%}
          f.{{ ts_col }} <= {{ cutoff }}
    order by f.{{ ts_col }} desc
    limit 1
) {{ prefix }} on true
{%- else %}
left join (
    select
        {%- for right_key in keys.values() %}
        f.{{ right_key }} as {{ prefix }}__{{ right_key }},
        {%- endfor %}
        f.{{ ts_col }} as {{ prefix }}_feature_ts,
        f.{{ valid_to_col }} as {{ prefix }}__valid_to,
        f._max_source_ts as {{ prefix }}_max_source_ts
        {%- for c in columns %},
        f.{{ c }} as {{ prefix }}_{{ c }}
        {%- endfor %}
    from {{ relation }} f
) {{ prefix }}
  on {% for left_key, right_key in keys.items() %}{{ prefix }}.{{ prefix }}__{{ right_key }} = {{ left_key }} and {% endfor -%}
     {{ prefix }}.{{ prefix }}_feature_ts <= {{ cutoff }}
     and ({{ prefix }}.{{ prefix }}__valid_to is null or {{ prefix }}.{{ prefix }}__valid_to > {{ cutoff }})
{%- endif %}
{%- endmacro %}

{% macro pit_columns(prefix, columns) -%}
    {{ prefix }}.{{ prefix }}_feature_ts, {{ prefix }}.{{ prefix }}_max_source_ts
    {%- for c in columns %}, {{ prefix }}.{{ prefix }}_{{ c }}{% endfor %}
{%- endmacro %}
