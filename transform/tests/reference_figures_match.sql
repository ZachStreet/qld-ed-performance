-- Figures already checked and published in the analysis must still come out the same.
-- A failure means Queensland Health revised a past release, or the pipeline changed a result.
with actual as (
    select 'statewide' as scope, quarter, stay_within_4h_pct, admit_within_4h_pct,
           (select sum(attendances) from {{ ref('fct_ed_quarterly') }} u
             where u.code = 99999 and u.triage in ('1','2','3') and u.quarter = f.quarter) as urgent_cat1_3
    from {{ ref('fct_ed_quarterly') }} f where code = 99999 and triage = 'ALL'
    union all
    select 'major_eds', strptime(quarter, '%Y-%m')::date, stay_within_4h_pct, admit_within_4h_pct, null
    from {{ ref('major_eds_summary') }}
    union all
    select 'code_' || code, quarter, stay_within_4h_pct, admit_within_4h_pct, null
    from {{ ref('fct_ed_quarterly') }} where triage = 'ALL'
),
long as (
    unpivot actual on stay_within_4h_pct, admit_within_4h_pct, urgent_cat1_3
    into name measure value actual
)
select r.*, l.actual
from {{ ref('reference_figures') }} r
left join long l on l.scope = r.scope and l.quarter = r.quarter and l.measure = r.measure
where l.actual is null or abs(round(l.actual, 1) - r.value) > r.tolerance
