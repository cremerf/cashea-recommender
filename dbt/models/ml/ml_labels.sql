-- Label: identified customer bought the product in [cutoff, cutoff + 30 days), not counting sale
-- lines that were exactly cancelled (same customer, product, opposite quantity) inside the window.
with cutoffs as (
    select cutoff_date from {{ ref('ml_cutoffs') }} where not is_scoring
),

sales as (
    select c.cutoff_date, s.customer_id, s.product_id, s.quantity, s.invoice_ts
    from cutoffs c
    join {{ ref('fct_sales_lines') }} s
      on s.invoice_ts >= c.cutoff_date and s.invoice_ts < c.cutoff_date + 30
    where s.customer_id is not null
),

cancels as (
    select c.cutoff_date, x.customer_id, x.product_id, -x.quantity as quantity, x.invoice_ts
    from cutoffs c
    join {{ ref('int_cancellation_lines') }} x
      on x.invoice_ts >= c.cutoff_date and x.invoice_ts < c.cutoff_date + 30
    where x.customer_id is not null
)

select distinct s.customer_id, s.product_id, s.cutoff_date
from sales s
where not exists (
    select 1 from cancels x
    where x.cutoff_date = s.cutoff_date and x.customer_id = s.customer_id
      and x.product_id = s.product_id and x.quantity = s.quantity and x.invoice_ts >= s.invoice_ts
)
