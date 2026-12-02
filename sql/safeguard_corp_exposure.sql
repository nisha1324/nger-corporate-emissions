-- The corporations with the most published scope 1 in the latest Safeguard year, and how much of it is at their
-- Safeguard facilities (linked through safeguard_owners; 0 if none), and how much it reported at power stations
-- (station_reports: the CER's designated generation facility table, same year). Grid-connected power stations share
-- one sector-wide Safeguard baseline instead of facility baselines.
WITH c AS (
    SELECT f.year, e.entity_id, f.name AS corporation, f.scope1_t
    FROM filings f
    JOIN entities e USING ("table", year, row_no)
    WHERE f."table" = 'corp' AND f.year = getvariable('sg_latest_year') AND f.scope1_t IS NOT NULL
)
SELECT
    row_number() OVER (ORDER BY c.scope1_t DESC)                         AS rank,
    c.corporation,
    c.entity_id,
    round(c.scope1_t / 1e6, 3)                                           AS scope1_mt,
    round(coalesce(y.covered_t, 0) / 1e6, 3)                             AS safeguard_covered_mt,
    round(100 * coalesce(y.covered_t, 0) / c.scope1_t, 1)                AS share_in_safeguard_pct,
    coalesce(y.facilities, 0)                                            AS safeguard_facilities,
    round(coalesce(y.shortfall_t, 0) / 1e6, 3)                           AS shortfall_mt,
    round(coalesce(p.scope1_t, 0) / 1e6, 3)                              AS power_stations_mt,
    round(100 * coalesce(p.scope1_t, 0) / c.scope1_t, 1)                 AS share_at_power_stations_pct
FROM c
LEFT JOIN safeguard_corp_years y ON y.year = c.year AND y.entity_id = c.entity_id
LEFT JOIN (SELECT year, entity_id, sum(scope1_t) AS scope1_t FROM station_reports
           WHERE entity_id IS NOT NULL GROUP BY year, entity_id) p ON p.year = c.year AND p.entity_id = c.entity_id
ORDER BY c.scope1_t DESC
LIMIT 20;
