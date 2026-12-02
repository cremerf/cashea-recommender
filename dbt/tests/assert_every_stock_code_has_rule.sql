-- Every StockCode must fall under an explicit rule: product regex, product exception, or the
-- non-product seed. Returns the codes that no rule covers (a new, unruled code fails the build).
select distinct s.product_id
from {{ ref('stg_retail__lines') }} s
left join {{ ref('non_product_codes') }} np on upper(trim(np.code)) = s.product_id
where s.product_id !~ '^[0-9]{5}[A-Z]*$'
  and np.code is null
  and not exists (
      select 1 from {{ ref('product_code_exceptions') }} e where s.product_id ~ e.pattern
  )
