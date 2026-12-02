-- Every Safeguard site (the same facility followed across years) with its change from the first to the latest year.
-- See sql/safeguard_site_change.sql for the status and effect columns.
SELECT
    site_name,
    sector,
    state,
    status,
    emitters,
    round(covered_start_t / 1e6, 3)        AS covered_start_mt,
    round(covered_latest_t / 1e6, 3)       AS covered_latest_mt,
    round(covered_change_t / 1e6, 3)       AS covered_change_mt,
    round(covered_start_58b_t / 1e6, 3)    AS covered_start_58b_mt,
    round(covered_latest_58b_t / 1e6, 3)   AS covered_latest_58b_mt,
    round(baseline_start_t / 1e6, 3)       AS baseline_start_mt,
    round(baseline_latest_t / 1e6, 3)      AS baseline_latest_mt,
    round(gap_start_t / 1e6, 3)            AS gap_start_mt,
    round(gap_latest_t / 1e6, 3)           AS gap_latest_mt,
    round(gap_change_t / 1e6, 3)           AS gap_change_mt,
    round(emissions_effect_t / 1e6, 3)     AS emissions_effect_mt,
    round(baseline_effect_t / 1e6, 3)      AS baseline_effect_mt,
    round(other_gap_t / 1e6, 3)            AS other_gap_mt
FROM safeguard_site_change
ORDER BY status, sector, site_name;
