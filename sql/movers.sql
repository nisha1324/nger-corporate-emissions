-- Every corporation in the table in both getvariable('start_year') and getvariable('latest_year'),
-- with its change in scope 1 (Mt) and the share of all continuing corporations' gross cuts
-- (or gross rises) it accounts for. Name = latest published name.
-- Energy is the table's 'net energy consumed' (energy used minus the energy content of fuels
-- and energy commodities produced, as defined by the CER).
-- shared_facility_start / _latest: a power station this corporation reports in full although another
-- corporation reports it too (the table's own notes), in that year. Its change is in both corporations' figures.
-- shared_scope1_*_mt: the corporation's scope 1 from power stations double counted in either year (from the
-- CER's generation tables; sql/period_stations.sql), and change_excl_shared_mt its change without them.
WITH s AS (
    SELECT DISTINCT facility_key FROM station_double_counts
    WHERE double_counted_t > 0 AND year IN (getvariable('start_year'), getvariable('latest_year'))
),
sh AS (
    SELECT entity_id,
           sum(scope1_t) FILTER (WHERE year = getvariable('start_year'))  AS sh0,
           sum(scope1_t) FILTER (WHERE year = getvariable('latest_year')) AS sh1
    FROM station_reports
    WHERE entity_id IS NOT NULL AND facility_key IN (SELECT facility_key FROM s)
      AND year IN (getvariable('start_year'), getvariable('latest_year'))
    GROUP BY entity_id
),
shared AS (
    SELECT e.entity_id,
           string_agg(DISTINCT regexp_extract(f.note, 'same data for the (.+?) in their', 1), ', ')
               FILTER (WHERE f.year = getvariable('start_year'))  AS facility_start,
           string_agg(DISTINCT regexp_extract(f.note, 'same data for the (.+?) in their', 1), ', ')
               FILTER (WHERE f.year = getvariable('latest_year')) AS facility_latest
    FROM filings f
    JOIN entities e USING ("table", year, row_no)
    WHERE f.note ILIKE '%same data%' AND f.year IN (getvariable('start_year'), getvariable('latest_year'))
    GROUP BY e.entity_id
),
pairs AS (
    SELECT entity_id,
           max(scope1_t)  FILTER (WHERE year = getvariable('start_year'))  AS s0,
           max(scope1_t)  FILTER (WHERE year = getvariable('latest_year')) AS s1,
           max(scope2_t)  FILTER (WHERE year = getvariable('start_year'))  AS s2_0,
           max(scope2_t)  FILTER (WHERE year = getvariable('latest_year')) AS s2_1,
           max(energy_gj) FILTER (WHERE year = getvariable('start_year'))  AS e0,
           max(energy_gj) FILTER (WHERE year = getvariable('latest_year')) AS e1,
           max(name)      FILTER (WHERE year = getvariable('latest_year')) AS name,
           max(name)      FILTER (WHERE year = getvariable('start_year'))  AS name_start
    FROM entity_years
    WHERE year IN (getvariable('start_year'), getvariable('latest_year'))
    GROUP BY entity_id
    HAVING count(*) = 2
)
SELECT
    entity_id,
    name,
    CASE WHEN name_start <> name THEN name_start END                    AS name_in_start_year,
    s0 / 1e6                                                            AS scope1_start_mt,
    s1 / 1e6                                                            AS scope1_latest_mt,
    (s1 - s0) / 1e6                                                     AS change_mt,
    round(100 * (s1 - s0) / nullif(s0, 0), 1)                           AS change_pct,
    CASE WHEN s1 < s0 THEN round(100 * (s1 - s0) / sum(s1 - s0) FILTER (WHERE s1 < s0) OVER (), 1)
         WHEN s1 > s0 THEN round(100 * (s1 - s0) / sum(s1 - s0) FILTER (WHERE s1 > s0) OVER (), 1)
    END                                                                 AS share_of_gross_pct,
    (s2_1 - s2_0) / 1e6                                                 AS scope2_change_mt,
    round(100 * (e1 - e0) / nullif(e0, 0), 1)                           AS energy_change_pct,
    round(100 * ((s1 / nullif(e1, 0)) / nullif(s0 / nullif(e0, 0), 0) - 1), 1) AS intensity_change_pct,
    shared.facility_start                                               AS shared_facility_start,
    shared.facility_latest                                              AS shared_facility_latest,
    coalesce(sh.sh0, 0) / 1e6                                           AS shared_scope1_start_mt,
    coalesce(sh.sh1, 0) / 1e6                                           AS shared_scope1_latest_mt,
    ((s1 - coalesce(sh.sh1, 0)) - (s0 - coalesce(sh.sh0, 0))) / 1e6     AS change_excl_shared_mt
FROM pairs
LEFT JOIN shared USING (entity_id)
LEFT JOIN sh USING (entity_id)
ORDER BY change_mt, entity_id;
