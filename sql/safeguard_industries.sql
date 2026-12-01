-- Each ANZSIC industry group per year (facilities in the scheme), the detail behind the broad sectors.
SELECT
    year,
    sector,
    anzsic_code,
    anzsic_name,
    count(DISTINCT facility_key)                                         AS facilities,
    round(sum(covered_t) / 1e6, 2)                                       AS covered_mt,
    round(sum(baseline_t) / 1e6, 2)                                      AS baseline_mt,
    round(sum(gap_t) / 1e6, 2)                                           AS net_gap_mt,
    count(DISTINCT facility_key) FILTER (WHERE gap_t > 0)                AS above,
    round(sum(shortfall_t) / 1e6, 2)                                     AS shortfall_mt,
    round(sum(headroom_t) / 1e6, 2)                                      AS headroom_mt
FROM safeguard_facilities
WHERE in_scheme
GROUP BY year, sector, anzsic_code, anzsic_name
ORDER BY year, sector, anzsic_code;
