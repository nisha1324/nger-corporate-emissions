-- Station names listed under more than one corporation in a year with *different* figures: a change of
-- control during the year (each reports its own part) or a generic name such as "Facility". Not double
-- counting; listed so the rule that separates the two can be checked.
WITH s AS (
    SELECT year, facility_key,
           count(DISTINCT reporter_key)                                         AS reporters,
           count(DISTINCT (scope1_t, scope2_t, electricity_gj))                 AS figure_sets,
           string_agg(DISTINCT reporter, ' and ' ORDER BY reporter)             AS reporter_names,
           sum(scope1_t) / 1e6                                                  AS scope1_mt
    FROM station_reports
    WHERE status = 'reported'
    GROUP BY year, facility_key
    HAVING count(DISTINCT reporter_key) > 1
)
SELECT year, facility_key AS facility, reporters, figure_sets, reporter_names, scope1_mt
FROM s
WHERE figure_sets > 1
ORDER BY year, scope1_mt DESC, facility;
