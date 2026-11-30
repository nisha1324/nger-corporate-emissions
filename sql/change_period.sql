-- The same three-way split for the whole period from getvariable('start_year') (the recent
-- peak) to getvariable('latest_year'): corporations in both years, only in the first, only in the last.
-- Continuing corporations are also counted by direction (cut, rose, unchanged).
WITH pairs AS (
    SELECT entity_id,
           max(scope1_t) FILTER (WHERE year = getvariable('start_year'))  AS s0,
           max(scope1_t) FILTER (WHERE year = getvariable('latest_year')) AS s1
    FROM entity_years
    WHERE year IN (getvariable('start_year'), getvariable('latest_year'))
    GROUP BY entity_id
)
SELECT
    getvariable('start_year')                                          AS from_year,
    getvariable('latest_year')                                         AS to_year,
    coalesce(sum(s0), 0) / 1e6                                         AS from_mt,
    coalesce(sum(s1), 0) / 1e6                                         AS to_mt,
    (coalesce(sum(s1), 0) - coalesce(sum(s0), 0)) / 1e6                AS change_mt,
    count(*) FILTER (WHERE s0 IS NOT NULL AND s1 IS NOT NULL)          AS continuing,
    count(*) FILTER (WHERE s1 < s0)                                    AS cut,
    count(*) FILTER (WHERE s1 > s0)                                    AS rose,
    count(*) FILTER (WHERE s1 = s0)                                    AS unchanged,
    coalesce(sum(s0) FILTER (WHERE s1 IS NOT NULL), 0) / 1e6           AS continuing_from_mt,
    coalesce(sum(s1 - s0) FILTER (WHERE s1 < s0), 0) / 1e6             AS continuing_cuts_mt,
    coalesce(sum(s1 - s0) FILTER (WHERE s1 > s0), 0) / 1e6             AS continuing_rises_mt,
    coalesce(sum(s1 - s0), 0) / 1e6                                    AS continuing_change_mt,
    count(*) FILTER (WHERE s0 IS NULL)                                 AS entered,
    coalesce(sum(s1) FILTER (WHERE s0 IS NULL), 0) / 1e6               AS entered_mt,
    count(*) FILTER (WHERE s1 IS NULL)                                 AS "left",
    -coalesce(sum(s0) FILTER (WHERE s1 IS NULL), 0) / 1e6              AS left_mt
FROM pairs;
