-- Each broad sector per year (facilities in the scheme): emissions against baselines, and how shortfalls were met.
-- Counts are distinct facilities; tonnes are summed over rows. before_units and baseline use rows with a baseline,
-- so net_gap_mt = before_units_mt - baseline_mt.
SELECT
    year,
    sector,
    count(DISTINCT facility_key)                                                  AS facilities,
    round(sum(covered_t) / 1e6, 2)                                                AS covered_mt,
    round(100 * sum(ch4_t) / sum(covered_t), 1)                                   AS methane_pct,
    round(sum(covered_t) FILTER (WHERE no_baseline) / 1e6, 2)                     AS no_baseline_mt,
    round(sum(before_units_t) FILTER (WHERE NOT no_baseline) / 1e6, 2)            AS before_units_mt,
    round(sum(baseline_t) / 1e6, 2)                                               AS baseline_mt,
    round(sum(gap_t) / 1e6, 2)                                                    AS net_gap_mt,
    count(DISTINCT facility_key) FILTER (WHERE gap_t > 0)                         AS above,
    round(100.0 * count(DISTINCT facility_key) FILTER (WHERE gap_t > 0)
          / count(DISTINCT facility_key) FILTER (WHERE NOT no_baseline), 0)       AS above_pct,
    round(sum(shortfall_t) / 1e6, 2)                                              AS shortfall_mt,
    round(sum(headroom_t) / 1e6, 2)                                               AS headroom_mt,
    round(sum(accus_t) / 1e6, 2)                                                  AS accus_m,
    round(sum(smcs_surrendered_t) / 1e6, 2)                                       AS smcs_surrendered_m,
    round(sum(smcs_issued_t) / 1e6, 2)                                            AS smcs_issued_m,
    round(coalesce(sum(net_position_t) FILTER (WHERE net_position_t > 0), 0) / 1e6, 2) AS still_above_mt
FROM safeguard_facilities
WHERE in_scheme
GROUP BY year, sector
ORDER BY year, sum(covered_t) DESC;
