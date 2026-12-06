-- Queensland Health publishes a statewide total (code 99999) in every file.
-- The hospitals' attendances must add up to it exactly, for every quarter and triage category.
with h as (
    select quarter, triage, sum(attendances) as hospitals_total
    from {{ ref('fct_ed_quarterly') }}
    where code <> 99999
    group by all
),
s as (
    select quarter, triage, attendances as published_total
    from {{ ref('fct_ed_quarterly') }}
    where code = 99999
)
select *
from h full join s using (quarter, triage)
where hospitals_total is distinct from published_total
