-- Scoring set for "today" (day after the last loaded sale): same features, same join, no label.
select f.*
from {{ ref('ml_pit_features') }} f
join {{ ref('ml_cutoffs') }} c on c.cutoff_date = f.cutoff_date and c.is_scoring
