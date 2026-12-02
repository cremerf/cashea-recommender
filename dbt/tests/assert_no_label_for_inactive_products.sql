-- Practice test for the live exercise: candidates only include products sold in the 90 days before
-- the cutoff, so no positive label can belong to an inactive product. Remove the 90-day filter in
-- ml_candidates to make it fail.
select t.customer_id, t.product_id, t.cutoff_date
from {{ ref('ml_train_pit') }} t
where t.label = 1
  and not exists (
      select 1 from {{ ref('fct_sales_lines') }} s
      where s.product_id = t.product_id
        and s.invoice_ts >= t.cutoff_date - interval '90 days' and s.invoice_ts < t.cutoff_date
  )
