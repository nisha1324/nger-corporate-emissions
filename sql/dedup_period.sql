-- The getvariable('start_year') -> getvariable('latest_year') bridge again, with each double-counted
-- power station counted once: every corporation's figures exclude the stations double counted in
-- either year (period_stations.sql), and those stations come back as one line, counted once.
-- By construction from_once_mt + the four corporation steps + stations_change_mt = to_once_mt.
WITH s AS (
    SELECT DISTINCT facility_key FROM station_double_counts
    WHERE double_counted_t > 0 AND year IN (getvariable('start_year'), getvariable('latest_year'))
),
sh AS (
    SELECT entity_id, year, sum(scope1_t) AS t
    FROM station_reports
    WHERE entity_id IS NOT NULL AND facility_key IN (SELECT facility_key FROM s)
      AND year IN (getvariable('start_year'), getvariable('latest_year'))
    GROUP BY entity_id, year
),
ey AS (
    SELECT y.entity_id, y.year, y.scope1_t AS total_t, coalesce(sh.t, 0) AS shared_t
    FROM entity_years y
    LEFT JOIN sh USING (entity_id, year)
    WHERE y.year IN (getvariable('start_year'), getvariable('latest_year'))
),
pairs AS (
    SELECT entity_id,
           max(total_t)            FILTER (WHERE year = getvariable('start_year'))  AS s0,
           max(total_t)            FILTER (WHERE year = getvariable('latest_year')) AS s1,
           max(total_t - shared_t) FILTER (WHERE year = getvariable('start_year'))  AS x0,
           max(total_t - shared_t) FILTER (WHERE year = getvariable('latest_year')) AS x1
    FROM ey
    GROUP BY entity_id
),
dc AS (
    SELECT coalesce(sum(double_counted_t) FILTER (WHERE year = getvariable('start_year')), 0)  AS d0,
           coalesce(sum(double_counted_t) FILTER (WHERE year = getvariable('latest_year')), 0) AS d1
    FROM station_double_counts
    WHERE facility_key IN (SELECT facility_key FROM s)
),
shared_total AS (
    SELECT coalesce(sum(shared_t) FILTER (WHERE year = getvariable('start_year')), 0)  AS r0,
           coalesce(sum(shared_t) FILTER (WHERE year = getvariable('latest_year')), 0) AS r1
    FROM ey
)
SELECT
    getvariable('start_year')                                                       AS from_year,
    getvariable('latest_year')                                                      AS to_year,
    (sum(s0) - any_value(d0)) / 1e6                                                 AS from_once_mt,
    (sum(s1) - any_value(d1)) / 1e6                                                 AS to_once_mt,
    any_value(d0) / 1e6                                                             AS double_counted_start_mt,
    any_value(d1) / 1e6                                                             AS double_counted_latest_mt,
    (sum(s1) - any_value(d1) - sum(s0) + any_value(d0)) / 1e6                       AS change_once_mt,
    count(*) FILTER (WHERE s0 IS NOT NULL AND s1 IS NOT NULL AND x1 < x0)           AS cut,
    count(*) FILTER (WHERE s0 IS NOT NULL AND s1 IS NOT NULL AND x1 > x0)           AS rose,
    coalesce(sum(x1 - x0) FILTER (WHERE x1 < x0), 0) / 1e6                          AS continuing_cuts_mt,
    coalesce(sum(x1 - x0) FILTER (WHERE x1 > x0), 0) / 1e6                          AS continuing_rises_mt,
    coalesce(sum(x1 - x0), 0) / 1e6                                                 AS continuing_change_mt,
    coalesce(sum(x1) FILTER (WHERE s0 IS NULL), 0) / 1e6                            AS entered_mt,
    -coalesce(sum(x0) FILTER (WHERE s1 IS NULL), 0) / 1e6                           AS left_mt,
    ((any_value(r1) - any_value(d1)) - (any_value(r0) - any_value(d0))) / 1e6       AS stations_change_mt
FROM pairs, dc, shared_total;
