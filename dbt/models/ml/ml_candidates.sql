{{ config(post_hook=["analyze {{ this }}"]) }}
-- Candidates per (customer, cutoff): what the customer bought in the previous 365 days, plus the
-- top-N products (var n_popular_candidates, 30) by distinct identified buyers in the previous 30 days. Only products sold in
-- the 90 days before the cutoff (a discontinued product cannot be recommended).
with cutoffs as (
    select * from {{ ref('ml_cutoffs') }}
),

sales as (
    select customer_id, product_id, invoice_ts from {{ ref('fct_sales_lines') }}
),

eligible as (
    select distinct c.cutoff_date, s.customer_id
    from cutoffs c
    join sales s on s.invoice_ts < c.cutoff_date
    where s.customer_id is not null
),

active_products as (
    select distinct c.cutoff_date, s.product_id
    from cutoffs c
    join sales s on s.invoice_ts >= c.cutoff_date - 90 and s.invoice_ts < c.cutoff_date
),

history as (
    select distinct c.cutoff_date, s.customer_id, s.product_id
    from cutoffs c
    join sales s on s.invoice_ts >= c.cutoff_date - 365 and s.invoice_ts < c.cutoff_date
    where s.customer_id is not null
),

popular as (
    select cutoff_date, product_id
    from (
        select c.cutoff_date, s.product_id,
               row_number() over (partition by c.cutoff_date
                                  order by count(distinct s.customer_id) desc, s.product_id) as rnk
        from cutoffs c
        join sales s on s.invoice_ts >= c.cutoff_date - 30 and s.invoice_ts < c.cutoff_date
        where s.customer_id is not null
        group by c.cutoff_date, s.product_id
    ) r
    where rnk <= {{ var('n_popular_candidates') }}
),

unioned as (
    select cutoff_date, customer_id, product_id, true as from_history, false as from_popular from history
    union all
    select e.cutoff_date, e.customer_id, p.product_id, false, true
    from eligible e join popular p using (cutoff_date)
)

select u.cutoff_date, u.customer_id, u.product_id,
       bool_or(u.from_history) as from_history,
       bool_or(u.from_popular) as from_popular
from unioned u
join active_products a using (cutoff_date, product_id)
group by 1, 2, 3
