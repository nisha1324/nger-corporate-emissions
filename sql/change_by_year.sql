-- Each year's change in published scope 1, split three ways (Mt CO2-e):
--   continuing: corporations in the table both years (their own change: cuts and rises),
--   entered:    corporations in the table this year but not last year (their whole emissions),
--   left:       corporations in the table last year but not this year (minus their emissions).
-- continuing_change_mt + entered_mt + left_mt = change_mt exactly.
-- From the first year with identifiers (getvariable('first_year')), so renames are followed.
WITH ey AS (SELECT * FROM entity_years WHERE year >= getvariable('first_year')),
yrs AS (
    SELECT year, lag(year) OVER (ORDER BY year) AS prev
    FROM (SELECT DISTINCT year FROM ey)
),
pairs AS (
    SELECT y.year, y.prev, e.entity_id,
           max(e.scope1_t) FILTER (WHERE e.year = y.prev) AS s0,
           max(e.scope1_t) FILTER (WHERE e.year = y.year) AS s1
    FROM yrs y
    JOIN ey e ON e.year IN (y.prev, y.year)
    WHERE y.prev IS NOT NULL
    GROUP BY y.year, y.prev, e.entity_id
)
SELECT
    prev                                                                     AS from_year,
    year                                                                     AS to_year,
    coalesce(sum(s0), 0) / 1e6                                               AS from_mt,
    coalesce(sum(s1), 0) / 1e6                                               AS to_mt,
    (coalesce(sum(s1), 0) - coalesce(sum(s0), 0)) / 1e6                      AS change_mt,
    count(*) FILTER (WHERE s0 IS NOT NULL AND s1 IS NOT NULL)                AS continuing,
    coalesce(sum(s1 - s0) FILTER (WHERE s1 < s0), 0) / 1e6                   AS continuing_cuts_mt,
    coalesce(sum(s1 - s0) FILTER (WHERE s1 > s0), 0) / 1e6                   AS continuing_rises_mt,
    coalesce(sum(s1 - s0), 0) / 1e6                                          AS continuing_change_mt,
    count(*) FILTER (WHERE s0 IS NULL)                                       AS entered,
    coalesce(sum(s1) FILTER (WHERE s0 IS NULL), 0) / 1e6                     AS entered_mt,
    count(*) FILTER (WHERE s1 IS NULL)                                       AS "left",
    -coalesce(sum(s0) FILTER (WHERE s1 IS NULL), 0) / 1e6                    AS left_mt
FROM pairs
GROUP BY prev, year
ORDER BY year;
