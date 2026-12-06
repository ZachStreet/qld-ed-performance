-- One row per quarter for the 26 major EDs combined: each rate is weighted by
-- its own denominator (attendances, or admissions for the admitted-within-4h rate).
with f as (
    select f.*, f.attendances * f.admitted_pct / 100 as admissions
    from {{ ref('fct_ed_quarterly') }} f
    join {{ ref('major_ed_hospitals') }} using (code)
    where f.triage = 'ALL'
)

select
    strftime(quarter, '%Y-%m')                                                        as quarter,
    count(*)                                                                          as hospitals,
    sum(attendances)                                                                  as attendances,
    sum(attendances * stay_within_4h_pct) / sum(attendances)                          as stay_within_4h_pct,
    sum(attendances * seen_in_time_pct) / sum(attendances)                            as seen_in_time_pct,
    sum(admissions * admit_within_4h_pct) / sum(admissions)                           as admit_within_4h_pct,
    sum(admissions) / sum(attendances) * 100                                          as admitted_pct
from f
group by quarter
