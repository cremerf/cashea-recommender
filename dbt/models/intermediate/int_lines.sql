{{
    config(
        materialized='incremental',
        incremental_strategy='merge',
        unique_key='line_id',
    )
}}
-- Merge on line_id with a load-time watermark. A late record (old InvoiceDate, new _loaded_at)
-- still gets in; a line delivered again with a later _loaded_at is matched by key and not
-- duplicated. Because line_id hashes the content, a corrected line arrives as a new key: corrections
-- and deletions are not propagated (declared limit; production needs a line key from the source).
-- One row per line_id: the overlap between the two sheets (identical rows, same keys) collapses
-- here. Every class is kept; downstream models filter by line_class.
select distinct on (line_id)
    line_id,
    invoice_id,
    invoice_prefix,
    stock_code_raw,
    product_id,
    description_raw,
    description_norm,
    quantity,
    unit_price,
    invoice_ts,
    customer_id,
    country,
    line_class,
    _source_sheet,
    _batch_id,
    _loaded_at,
    '{{ invocation_id }}'::text as _processed_invocation_id
from {{ ref('stg_retail__lines') }}
{% if is_incremental() %}
where _loaded_at > (select max(_loaded_at) from {{ this }})
{% endif %}
order by line_id, _loaded_at, _source_sheet
