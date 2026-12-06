-- Quarters run every three months with no gap (a missed release would show up here).
with q as (select distinct quarter from {{ ref('fct_ed_quarterly') }}),
s as (select quarter, lag(quarter) over (order by quarter) as prev from q)
select * from s where prev is not null and quarter <> prev + interval 3 month
