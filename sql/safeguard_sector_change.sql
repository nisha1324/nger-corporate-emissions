-- Change by sector from the first to the latest Safeguard year (facilities in the scheme each year).
WITH s AS (
    SELECT year, sector, count(DISTINCT facility_key) AS facilities, sum(covered_t) AS covered_t, sum(baseline_t) AS baseline_t
    FROM safeguard_facilities
    WHERE in_scheme
    GROUP BY year, sector
),
y AS (SELECT min(year) AS y0, max(year) AS y1 FROM safeguard)
SELECT
    coalesce(a.sector, b.sector)                                   AS sector,
    coalesce(a.facilities, 0)                                      AS facilities_start,
    coalesce(b.facilities, 0)                                      AS facilities_latest,
    round(a.covered_t / 1e6, 2)                                    AS covered_start_mt,
    round(b.covered_t / 1e6, 2)                                    AS covered_latest_mt,
    round((coalesce(b.covered_t, 0) - coalesce(a.covered_t, 0)) / 1e6, 2) AS covered_change_mt,
    round(100 * (b.covered_t / a.covered_t - 1), 1)               AS covered_change_pct,
    round(a.baseline_t / 1e6, 2)                                   AS baseline_start_mt,
    round(b.baseline_t / 1e6, 2)                                   AS baseline_latest_mt,
    round((coalesce(b.baseline_t, 0) - coalesce(a.baseline_t, 0)) / 1e6, 2) AS baseline_change_mt,
    round(100 * (b.baseline_t / a.baseline_t - 1), 1)             AS baseline_change_pct
FROM (SELECT s.* FROM s, y WHERE s.year = y.y0) a
FULL JOIN (SELECT s.* FROM s, y WHERE s.year = y.y1) b USING (sector)
ORDER BY coalesce(b.covered_t, 0) DESC;
