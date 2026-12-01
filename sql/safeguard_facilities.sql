-- Safeguard facilities with their position against the baseline before any carbon units are surrendered.
--
--   before_units_t = covered emissions + ACCUs issued to the facility (added back, so abatement sold as
--                    credits is not also counted as a cut at the facility)
--   gap_t          = before_units_t - baseline: above zero, the shortfall the responsible emitter must meet by
--                    surrendering ACCUs or SMCs (or defer under a multi-year monitoring period); below zero,
--                    headroom, for which a standard-baseline facility can be issued SMCs
--   accus_t        = ACCUs surrendered + ACCUs deemed surrendered (the CER counts both as ACCU surrenders)
--
-- The table's net emissions number is before_units_t - accus_t - SMCs surrendered, and its net position is
-- net emissions - baseline; tests check both identities on every row. in_scheme leaves out the "eligible
-- facilities under 58B" (below the 100,000 t threshold), which the CER leaves out of its scheme totals.
CREATE OR REPLACE VIEW safeguard_facilities AS
SELECT
    *,
    NOT eligible_58b                                                      AS in_scheme,
    covered_t + coalesce(accus_issued_t, 0)                               AS before_units_t,
    covered_t + coalesce(accus_issued_t, 0) - baseline_t                  AS gap_t,
    greatest(covered_t + coalesce(accus_issued_t, 0) - baseline_t, 0)     AS shortfall_t,
    greatest(baseline_t - covered_t - coalesce(accus_issued_t, 0), 0)     AS headroom_t,
    coalesce(accus_surrendered_t, 0) + coalesce(accus_deemed_t, 0)        AS accus_t,
    coalesce(accus_surrendered_t, 0) + coalesce(accus_deemed_t, 0)
        + coalesce(smcs_surrendered_t, 0)                                 AS units_surrendered_t
FROM safeguard;
