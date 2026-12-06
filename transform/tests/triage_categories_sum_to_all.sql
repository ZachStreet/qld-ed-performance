-- For every facility and quarter, categories 1-5 must add up to the published ALL row.
with c as (
    select quarter, code, sum(attendances) as cats_total
    from {{ ref('fct_ed_quarterly') }}
    where triage <> 'ALL'
    group by all
),
a as (
    select quarter, code, attendances as all_row
    from {{ ref('fct_ed_quarterly') }}
    where triage = 'ALL'
)
select *
from c full join a using (quarter, code)
where cats_total is distinct from all_row
