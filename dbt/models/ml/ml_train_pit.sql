-- §6.10 training set: candidate (customer, product) pairs at each monthly cutoff, with the
-- feature values they had at that instant and the label observed in the following 30 days.
select
    f.*,
    case when l.customer_id is not null then 1 else 0 end as label,
    f.cutoff_date + 30 as label_end_date
from {{ ref('ml_pit_features') }} f
join {{ ref('ml_cutoffs') }} c on c.cutoff_date = f.cutoff_date and not c.is_scoring
left join {{ ref('ml_labels') }} l
  on l.customer_id = f.customer_id and l.product_id = f.product_id and l.cutoff_date = f.cutoff_date
