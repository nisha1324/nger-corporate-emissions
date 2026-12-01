-- Power stations that more than one corporation reported in full in the same year: the same station
-- name (ignoring a trailing "(facility)") with identical electricity, scope 1 and scope 2 figures.
-- A station listed under two corporations with *different* figures is not here: that is a change of
-- control during the year (each corporation reports its own months) or two stations sharing a generic
-- name, and nothing is counted twice.
-- double_counted_t: how much of the station's scope 1 is counted more than once in that year's published
-- corporate table, i.e. scope 1 x (reporting corporations that are in the table - 1).
CREATE VIEW station_double_counts AS
SELECT
    year,
    facility_key,
    regexp_replace(min(facility), '\s*\(facility\)$', '', 'i')                 AS facility,
    scope1_t,
    scope2_t,
    electricity_gj,
    count(DISTINCT reporter_key)                                              AS reporters,
    count(DISTINCT entity_id)                                                 AS reporters_in_table,
    string_agg(DISTINCT reporter, ' and ' ORDER BY reporter)                  AS reporter_names,
    string_agg(DISTINCT reporter, ' and ' ORDER BY reporter) FILTER (WHERE entity_id IS NULL)
                                                                              AS reporters_not_in_table,
    coalesce(scope1_t, 0) * greatest(count(DISTINCT entity_id) - 1, 0)        AS double_counted_t
FROM station_reports
WHERE status = 'reported'
GROUP BY year, facility_key, scope1_t, scope2_t, electricity_gj
HAVING count(DISTINCT reporter_key) > 1;
