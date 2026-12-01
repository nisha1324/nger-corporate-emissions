-- The facilities with the biggest shortfalls against their baselines in the latest Safeguard year (rows in the scheme).
SELECT
    facility,
    emitter,
    sector,
    state,
    round(covered_t / 1e6, 3)                      AS covered_mt,
    round(baseline_t / 1e6, 3)                     AS baseline_mt,
    round(shortfall_t / 1e6, 3)                    AS shortfall_mt,
    round(100 * shortfall_t / baseline_t, 1)       AS shortfall_pct_of_baseline,
    round(accus_t / 1e6, 3)                        AS accus_m,
    round(coalesce(smcs_surrendered_t, 0) / 1e6, 3) AS smcs_surrendered_m,
    round(net_position_t / 1e6, 3)                 AS net_position_mt,
    mymp,
    excess_situation
FROM safeguard_facilities
WHERE in_scheme AND year = getvariable('sg_latest_year') AND shortfall_t > 0
ORDER BY shortfall_t DESC, facility;
