-- The power stations double counted in getvariable('start_year') or getvariable('latest_year'),
-- with each station's scope 1 counted once in each year, who reported it, and its change.
-- once = the station's rows in the corporate table minus its double count (so a station reported
-- by two corporations in the table counts once, and one reported by none counts 0).
WITH s AS (
    SELECT facility_key, min(facility) AS facility FROM station_double_counts
    WHERE double_counted_t > 0 AND year IN (getvariable('start_year'), getvariable('latest_year'))
    GROUP BY facility_key
),
rows_in_table AS (
    SELECT year, facility_key, sum(scope1_t) AS t,
           string_agg(DISTINCT reporter, ' and ' ORDER BY reporter) AS reporters
    FROM station_reports
    WHERE entity_id IS NOT NULL AND facility_key IN (SELECT facility_key FROM s)
      AND year IN (getvariable('start_year'), getvariable('latest_year'))
    GROUP BY year, facility_key
),
dc AS (
    SELECT year, facility_key, sum(double_counted_t) AS d FROM station_double_counts GROUP BY year, facility_key
),
once AS (
    SELECT r.year, r.facility_key, r.t - coalesce(dc.d, 0) AS once_t, coalesce(dc.d, 0) AS d, r.reporters
    FROM rows_in_table r LEFT JOIN dc USING (year, facility_key)
)
SELECT
    s.facility                                                                             AS facility,
    coalesce(max(once_t) FILTER (WHERE year = getvariable('start_year')), 0) / 1e6         AS once_start_mt,
    coalesce(max(once_t) FILTER (WHERE year = getvariable('latest_year')), 0) / 1e6        AS once_latest_mt,
    (coalesce(max(once_t) FILTER (WHERE year = getvariable('latest_year')), 0)
     - coalesce(max(once_t) FILTER (WHERE year = getvariable('start_year')), 0)) / 1e6     AS change_mt,
    coalesce(max(d) FILTER (WHERE year = getvariable('start_year')), 0) / 1e6              AS double_counted_start_mt,
    coalesce(max(d) FILTER (WHERE year = getvariable('latest_year')), 0) / 1e6             AS double_counted_latest_mt,
    max(reporters) FILTER (WHERE year = getvariable('start_year'))                         AS reporters_start,
    max(reporters) FILTER (WHERE year = getvariable('latest_year'))                        AS reporters_latest
FROM s
LEFT JOIN once USING (facility_key)
GROUP BY s.facility_key, s.facility
ORDER BY change_mt, facility;
