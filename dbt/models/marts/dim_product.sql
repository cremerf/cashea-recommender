select
    a.product_id,
    a.canonical_description,
    a.reference_price,
    a.first_sale_ts,
    a.last_sale_ts,
    a.last_sale_ts > m.max_ts - interval '90 days' as is_active_90d
from {{ ref('int_product_attributes') }} a
cross join (select max(invoice_ts) as max_ts from {{ ref('int_sales_lines') }}) m
