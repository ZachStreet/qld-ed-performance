{{ config(severity='warn') }}
-- Warn when the number of reporting facilities changes between quarters (new or closed EDs).
with n as (
    select quarter, count(distinct code) as facilities
    from {{ ref('fct_ed_quarterly') }} group by quarter
)
select * from (
    select quarter, facilities, lag(facilities) over (order by quarter) as prev from n
) where prev is not null and facilities <> prev
