-- Scheme totals per year, for facilities in the scheme (not the 58B eligible facilities).
-- Counts are of facilities: a facility that changed hands during the year has a row per responsible emitter
-- but counts once (as the CER counts it). Tonnes are summed over rows, since each responsible emitter
-- meets its own row's shortfall. Comparisons with baselines use rows that have a baseline (one 2024-25
-- facility has none); "excluding MYMP" leaves out facilities on a multi-year monitoring period, whose
-- position is assessed over several years rather than each year.
SELECT
    year,
    count(DISTINCT facility_key)                                                  AS facilities,
    count(*)                                                                      AS rows,
    count(*) FILTER (WHERE no_baseline)                                           AS no_baseline,
    round(sum(covered_t) FILTER (WHERE no_baseline) / 1e6, 2)                     AS no_baseline_covered_mt,
    count(DISTINCT facility_key) FILTER (WHERE mymp)                              AS mymp,
    round(sum(covered_t) / 1e6, 2)                                                AS covered_mt,
    round(sum(accus_issued_t) / 1e6, 2)                                           AS accus_issued_m,
    round(sum(before_units_t) FILTER (WHERE NOT no_baseline) / 1e6, 2)            AS before_units_mt,
    round(sum(baseline_t) / 1e6, 2)                                               AS baseline_mt,
    round(sum(gap_t) / 1e6, 2)                                                    AS net_gap_mt,
    round(sum(net_t) / 1e6, 2)                                                    AS net_mt,
    count(DISTINCT facility_key) FILTER (WHERE gap_t > 0)                         AS above,
    round(sum(shortfall_t) / 1e6, 2)                                              AS shortfall_mt,
    count(DISTINCT facility_key) FILTER (WHERE gap_t > 0 AND NOT mymp)            AS above_excl_mymp,
    round(sum(shortfall_t) FILTER (WHERE NOT mymp) / 1e6, 2)                      AS shortfall_excl_mymp_mt,
    round(sum(headroom_t) / 1e6, 2)                                               AS headroom_mt,
    count(DISTINCT facility_key) FILTER (WHERE units_surrendered_t > 0)           AS surrendering,
    round(sum(accus_t) / 1e6, 2)                                                  AS accus_m,
    round(sum(smcs_surrendered_t) / 1e6, 2)                                       AS smcs_surrendered_m,
    round(sum(units_surrendered_t) / 1e6, 2)                                      AS units_surrendered_m,
    round(100 * sum(accus_t) / sum(units_surrendered_t), 1)                       AS accu_share_pct,
    count(DISTINCT facility_key) FILTER (WHERE smcs_issued_t > 0)                 AS smc_facilities,
    round(sum(smcs_issued_t) / 1e6, 2)                                            AS smcs_issued_m,
    count(DISTINCT facility_key) FILTER (WHERE net_position_t > 0)                AS still_above,
    round(coalesce(sum(net_position_t) FILTER (WHERE net_position_t > 0), 0) / 1e6, 2) AS still_above_mt
FROM safeguard_facilities
WHERE in_scheme
GROUP BY year
ORDER BY year;
