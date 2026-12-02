with src as (
    select * from {{ source('raw', 'online_retail_lines') }}
),

typed as (
    select
        invoice                                                     as invoice_id,
        case when invoice like 'C%' then 'C'
             when invoice like 'A%' then 'A'
             else '' end                                            as invoice_prefix,
        stock_code                                                  as stock_code_raw,
        upper(trim(stock_code))                                     as product_id,
        description                                                 as description_raw,
        nullif(upper(regexp_replace(trim(description), '\s+', ' ', 'g')), '') as description_norm,
        quantity::integer                                           as quantity,
        price::numeric(12, 3)                                       as unit_price,
        invoice_date::timestamp                                     as invoice_ts,
        customer_id::integer                                        as customer_id,
        country,
        _source_sheet,
        _source_row,
        _batch_id,
        _loaded_at
    from src
),

hashed as (
    select
        *,
        md5(concat_ws('|', invoice_id, stock_code_raw, coalesce(description_raw, '<null>'),
                      quantity, invoice_ts, unit_price, coalesce(customer_id::text, '<null>'),
                      country)) as content_hash
    from typed
)

select
    {{ line_id('h.content_hash', 'h._source_sheet', 'h._source_row') }} as line_id,
    h.invoice_id,
    h.invoice_prefix,
    h.stock_code_raw,
    h.product_id,
    h.description_raw,
    h.description_norm,
    h.quantity,
    h.unit_price,
    h.invoice_ts,
    h.customer_id,
    h.country,
    case
        when h.invoice_prefix = 'A' then 'bad_debt_adjustment'
        when h.invoice_prefix = 'C' then 'cancellation'
        when np.code is not null then 'non_product'
        when h.quantity < 0 then 'stock_adjustment'
        when h.unit_price = 0 then 'zero_price'
        else 'sale'
    end as line_class,
    h._source_sheet,
    h._source_row,
    h._batch_id,
    h._loaded_at
from hashed h
left join {{ ref('non_product_codes') }} np on upper(trim(np.code)) = h.product_id
