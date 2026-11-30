-- How much of the CER's stated national total the published tables add up to (corporations + RTC holders).
-- National totals are only stated on highlights pages from 2014-15.
WITH t AS (
    SELECT year,
           sum(scope1_t) / 1e6  AS table_scope1_mt,
           sum(scope2_t) / 1e6  AS table_scope2_mt,
           sum(energy_gj) / 1e6 AS table_energy_pj
    FROM filings
    GROUP BY year
)
SELECT
    n.year,
    round(t.table_scope1_mt, 1)                         AS table_scope1_mt,
    n.scope1_mt                                         AS cer_scope1_mt,
    round(100 * t.table_scope1_mt / n.scope1_mt, 1)     AS scope1_covered_pct,
    round(t.table_scope2_mt, 1)                         AS table_scope2_mt,
    n.scope2_mt                                         AS cer_scope2_mt,
    round(100 * t.table_scope2_mt / n.scope2_mt, 1)     AS scope2_covered_pct,
    round(t.table_energy_pj, 0)                         AS table_energy_pj,
    n.net_energy_pj                                     AS cer_energy_pj,
    round(100 * t.table_energy_pj / n.net_energy_pj, 1) AS energy_covered_pct
FROM national_totals n
JOIN t USING (year)
ORDER BY n.year;
