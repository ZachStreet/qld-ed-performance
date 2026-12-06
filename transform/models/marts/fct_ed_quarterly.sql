-- The tidy table: one row per facility x quarter x triage category ('1'..'5', 'ALL').
-- Hospital names change between releases (abbreviations, renames), so each code gets
-- one canonical name: the name it was first published under. Code 99999 is the
-- statewide total that Queensland Health publishes in every file.
with stg as (select * from {{ ref('stg_ed_quarterly') }}),

names as (
    select code, arg_min(facility_raw, quarter) as facility
    from stg
    group by code
)

select
    stg.code,
    case when stg.code = 99999 then 'Queensland (statewide)' else names.facility end as facility,
    stg.triage,
    stg.attendances::bigint     as attendances,
    stg.variation_pct,
    stg.median_wait_min,
    stg.seen_in_time_pct,
    stg.admitted_pct,
    stg.admit_within_4h_pct,
    stg.stay_within_4h_pct,
    stg.left_after_tx_n::bigint as left_after_tx_n,
    stg.left_after_tx_pct,
    stg.dnw_n::bigint           as dnw_n,
    stg.dnw_pct,
    stg.source_file,
    stg.quarter,
    stg.facility_raw
from stg
join names using (code)
