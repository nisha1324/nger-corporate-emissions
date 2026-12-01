-- Each year's published scope 1 with every double-counted power station counted once, from the
-- first year of the generation tables. corp_*: controlling corporations only (as in Part 2);
-- table_* and *_covered_pct: corporations + RTC holders against the CER's stated national total
-- (as in Part 1's coverage check; national totals are stated from 2014-15).
WITH corp AS (
    SELECT year, sum(scope1_t) / 1e6 AS corp_scope1_mt FROM filings WHERE "table" = 'corp' GROUP BY year
),
alltab AS (
    SELECT year, sum(scope1_t) / 1e6 AS table_scope1_mt FROM filings GROUP BY year
),
dc AS (
    SELECT year,
           sum(double_counted_t) / 1e6                                                   AS double_counted_mt,
           string_agg(DISTINCT facility, ', ' ORDER BY facility) FILTER (WHERE double_counted_t > 0)
                                                                                         AS stations
    FROM station_double_counts
    GROUP BY year
)
SELECT
    corp.year,
    corp.corp_scope1_mt,
    coalesce(dc.double_counted_mt, 0)                                                    AS double_counted_mt,
    corp.corp_scope1_mt - coalesce(dc.double_counted_mt, 0)                              AS corp_scope1_once_mt,
    dc.stations,
    n.scope1_mt                                                                          AS cer_scope1_mt,
    round(100 * alltab.table_scope1_mt / n.scope1_mt, 1)                                 AS published_covered_pct,
    round(100 * (alltab.table_scope1_mt - coalesce(dc.double_counted_mt, 0)) / n.scope1_mt, 1)
                                                                                         AS once_covered_pct
FROM corp
JOIN alltab USING (year)
LEFT JOIN dc USING (year)
LEFT JOIN national_totals n USING (year)
WHERE corp.year >= (SELECT min(year) FROM generation)
ORDER BY corp.year;
