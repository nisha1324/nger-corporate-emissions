-- Star schema for Power BI (Part 4), in DuckDB SQL.
--
-- Run by nger/star.py on an in-memory database that has the project database
-- (data/nger.duckdb, rebuilt from the committed raw files by nger.build) attached
-- read-only as `src`, and two variables set:
--
--   start_year   Part 2's start year: the recent peak in published corporate scope 1
--   latest_year  the latest reporting year
--
-- Two fact tables at the grain the CER publishes, with dimensions shared between them:
--
--   fct_corporate_year       one row per published row of the corporate tables (controlling
--                            corporations and RTC holders), 2008-09 to 2024-25
--   fct_safeguard_facility   one row per row of the Safeguard baselines and emissions tables
--                            (facility x responsible emitter x year), 2023-24 and 2024-25
--   fct_double_count         power stations reported in full by more than one corporation in a
--                            year (Part 2), to count each station once in yearly totals
--   dim_year                 reporting years (July to June), with the CER's stated national totals
--   dim_corporation          controlling corporations followed across years (nger.entities), RTC
--                            holders, and one member for Safeguard rows not linked to a corporation
--   dim_safeguard_site       Safeguard facilities followed across years (nger.safeguard.assign_sites)
--
-- Every amount is in tonnes CO2-e (energy in GJ), as published, so the measures
-- are sums and ratios of sums and stay right under any filter. Nothing here
-- re-derives a finding: the build checks the star against the tables it came from.

-- ---------------------------------------------------------------------------
-- Dimensions
-- ---------------------------------------------------------------------------

create or replace table dim_year as
with y as (
    select
        year,
        min(energy_measure) filter (where "table" = 'corp')            as energy_measure
    from src.filings
    group by year
)
select
    -- Australian financial year, July to June, named by the year it ends in
    cast(substr(y.year, 1, 4) as integer) + 1                          as year_key,
    y.year                                                             as year_label,
    make_date(cast(substr(y.year, 1, 4) as integer), 7, 1)             as year_start,
    make_date(cast(substr(y.year, 1, 4) as integer) + 1, 6, 30)        as year_end,
    cast(row_number() over (order by y.year) as integer)               as year_index,
    -- the energy column changes meaning (Part 1): only 'net energy consumed' years compare
    y.energy_measure,
    y.energy_measure = 'net energy consumed'                           as net_energy_comparable,
    -- the CER's stated national totals (highlights pages, 2014-15 on), as stated in Mt and PJ
    n.scope1_mt                                                        as cer_national_scope1_mt,
    n.scope2_mt                                                        as cer_national_scope2_mt,
    n.net_energy_pj                                                    as cer_national_net_energy_pj,
    y.year in (select year from src.generation)                        as has_power_station_table,
    y.year in (select year from src.safeguard)                         as has_safeguard_table,
    -- the two years Part 2 compares
    case when y.year = getvariable('start_year') then 'start'
         when y.year = getvariable('latest_year') then 'latest' end    as part2_role
from y
left join src.national_totals n using (year);

-- Controlling corporations are followed across years by nger.entities (ABN/ACN, then
-- name). RTC holders (reporting transfer certificate holders, who report single
-- facilities on another company's behalf) are followed by cleaned name: their table
-- has no identifier column before 2013-14. corporation_key -1 is the member for Safeguard rows whose
-- responsible emitter is not linked to a corporation (Part 3, section 7).
create or replace table dim_corporation as
with corp as (
    select f.year, e.entity_id as corporation_id, f.name, f.name_key, f.id_type, f.id_number,
           f.scope1_t, f.scope2_t, 'Controlling corporation' as reporter_type
    from src.filings f
    join src.entities e using ("table", year, row_no)
    where f."table" = 'corp'
    union all
    select year, 'rtc:' || name_key, name, name_key, id_type, id_number,
           scope1_t, scope2_t, 'RTC holder'
    from src.filings
    where "table" = 'rtc'
),
per as (
    select
        corporation_id,
        any_value(reporter_type)                                       as reporter_type,
        arg_max(name, year)                                            as corporation_name,
        -- different names after cleaning (case, punctuation, Ltd/Limited), so a renamed corporation has 2+
        cast(count(distinct name_key) as integer)                      as names_used,
        arg_max(id_type, year) filter (where id_number is not null)    as latest_id_type,
        arg_max(id_number, year) filter (where id_number is not null)  as latest_id_number,
        min(year)                                                      as first_year,
        max(year)                                                      as last_year,
        cast(count(*) as integer)                                      as years_published,
        bool_or(year = getvariable('start_year'))                      as in_start_year,
        bool_or(year = getvariable('latest_year'))                     as in_latest_year,
        -- size in the latest year, on Part 1's bands (scope 1 + scope 2)
        -- (controlling corporations only, as in Part 1)
        any_value(scope1_t + scope2_t) filter (where year = getvariable('latest_year')
                                                 and reporter_type = 'Controlling corporation')
                                                                       as latest_scope12_t
    from corp
    group by corporation_id
),
banded as (
    select
        *,
        case when latest_scope12_t is null then null
             when latest_scope12_t < 100e3 then 1 when latest_scope12_t < 250e3 then 2
             when latest_scope12_t < 1e6 then 3 when latest_scope12_t < 5e6 then 4 else 5 end
                                                                       as size_band_sort
    from per
),
linked as (
    select distinct entity_id from src.safeguard_owners where entity_id is not null
)
select
    cast(row_number() over (order by reporter_type, corporation_id) as integer) as corporation_key,
    corporation_id,
    reporter_type,
    corporation_name,
    -- unique, for visuals: 7 companies also hold an RTC under the same name
    case reporter_type when 'RTC holder' then corporation_name || ' (RTC holder)'
                       else corporation_name end                       as corporation_label,
    names_used,
    latest_id_type,
    latest_id_number,
    first_year,
    last_year,
    years_published,
    -- Part 2's groups (controlling corporations only): in the table in both compared years,
    -- entered (latest year only) or left (start year only)
    case when reporter_type <> 'Controlling corporation' then null
         when in_start_year and in_latest_year then 'in both years'
         when in_latest_year then 'entered'
         when in_start_year then 'left'
         else 'outside the two years' end                              as part2_group,
    in_latest_year,
    case size_band_sort when 1 then '50-100 kt' when 2 then '100-250 kt' when 3 then '250 kt-1 Mt'
                        when 4 then '1-5 Mt' when 5 then '5 Mt or more' end as latest_size_band,
    cast(size_band_sort as integer)                                    as latest_size_band_sort,
    corporation_id in (select entity_id from linked)                   as has_safeguard_facility
from banded
union all
select
    -1, 'not linked', 'Not linked', '(Safeguard emitter not linked to a corporation)',
    '(Safeguard emitter not linked to a corporation)', null, null, null, null, null, null, null, false, null, null, false;

-- A site is one Safeguard facility followed across years. Sector, state and industry
-- never change for a site (Part 3 tests that), so they live here.
create or replace table dim_safeguard_site as
with rows as (
    select f.*, s.site_id, s.site_name, s.link_rule as site_link_rule
    from src.safeguard_facilities f
    join src.safeguard_sites s using (year, facility_key)
)
select
    cast(row_number() over (order by r.site_id) as integer)            as site_key,
    r.site_id,
    any_value(r.site_name)                                             as site_name,
    min(r.sector)                                                      as sector,
    min(r.state)                                                       as state,
    min(r.anzsic_code)                                                 as anzsic_code,
    min(r.anzsic_name)                                                 as anzsic_name,
    string_agg(distinct r.facility, '; ' order by r.facility)          as names_published,
    min(r.year)                                                        as first_year,
    max(r.year)                                                        as last_year,
    cast(count(distinct r.year) filter (where r.in_scheme) as integer) as years_in_scheme,
    -- how the site was followed: same name, same name apart from punctuation, or a hand-checked link
    string_agg(distinct r.site_link_rule, '; ' order by r.site_link_rule) as site_link_rule,
    -- Part 3, section 5: continuing, entered, left, or outside the scheme
    c.status                                                           as status
from rows r
join src.safeguard_site_change c using (site_id)
group by r.site_id, c.status;

-- ---------------------------------------------------------------------------
-- Facts
-- ---------------------------------------------------------------------------

create or replace table fct_corporate_year as
with rows as (
    select f.*, e.entity_id as corporation_id
    from src.filings f
    join src.entities e using ("table", year, row_no)
    where f."table" = 'corp'
    union all
    select f.*, 'rtc:' || f.name_key
    from src.filings f
    where f."table" = 'rtc'
)
select
    cast(substr(r.year, 1, 4) as bigint) * 100000
        + case r."table" when 'rtc' then 50000 else 0 end + r.row_no  as corporate_row_id,
    cast(substr(r.year, 1, 4) as integer) + 1                          as year_key,
    c.corporation_key,
    case r."table" when 'corp' then 'Controlling corporation' else 'RTC holder' end as reporter_type,
    r.name                                                             as published_name,
    r.id_type,
    r.id_number,
    r.status,
    -- as published: blank stays blank (6 rows), and the two corporations listed with no figures are blank
    r.scope1_t,
    r.scope2_t,
    r.energy_gj,
    r.scope12_published_t
from rows r
join dim_corporation c using (corporation_id);

create or replace table fct_double_count as
select
    (cast(substr(year, 1, 4) as integer) + 1) * 1000
        + cast(row_number() over (partition by year order by facility_key) as integer)
                                                                       as double_count_id,
    cast(substr(year, 1, 4) as integer) + 1                            as year_key,
    facility                                                           as station_name,
    reporter_names,
    cast(reporters_in_table as integer)                                as reporters_in_table,
    scope1_t                                                           as station_scope1_t,
    -- scope 1 counted more than once in that year's corporate table: subtract it once
    double_counted_t
from src.station_double_counts;

create or replace table fct_safeguard_facility as
select
    (cast(substr(f.year, 1, 4) as integer) + 1) * 1000 + f.row_no      as safeguard_row_id,
    cast(substr(f.year, 1, 4) as integer) + 1                          as year_key,
    d.site_key,
    coalesce(c.corporation_key, -1)                                    as corporation_key,
    f.facility                                                         as facility_name,
    -- the facility as published that year. Count facilities with DISTINCTCOUNT on this
    -- within a year: a facility that changed hands mid-year has a row per responsible emitter
    f.facility_key,
    f.emitter                                                          as responsible_emitter,
    coalesce(o.link_rule, 'not linked')                                as owner_link_rule,

    -- flags
    f.in_scheme,
    f.eligible_58b,
    f.mymp,
    f.excess_situation,
    f.no_baseline,
    f.landfill,

    -- emissions and baseline, t CO2-e
    f.covered_t,
    f.baseline_t,
    f.accus_issued_t,
    -- before any units are surrendered: covered + ACCUs issued (added back), and its gap to the baseline
    f.before_units_t,
    f.gap_t,
    f.shortfall_t,
    f.headroom_t,

    -- carbon units, units of 1 t CO2-e
    f.accus_t                                                          as accus_surrendered_t,
    f.smcs_surrendered_t,
    f.units_surrendered_t,
    f.smcs_issued_t,
    f.net_t,
    f.net_position_t,

    -- covered emissions by gas
    f.co2_t,
    f.ch4_t,
    f.n2o_t,
    f.other_ghg_t
from src.safeguard_facilities f
join src.safeguard_sites s using (year, facility_key)
join dim_safeguard_site d using (site_id)
left join src.safeguard_owners o on o.year = f.year and o.emitter_key = f.emitter_key
left join dim_corporation c on c.corporation_id = o.entity_id;
