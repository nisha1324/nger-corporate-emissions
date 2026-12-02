-- Every Safeguard site from the first to the latest Safeguard year, with how it moved in or out of the scheme.
--
--   continuing                     in the scheme both years
--   entered: new to the table      in the scheme in the latest year, not in the first year's table
--   entered: rose above threshold  a 58B eligible facility (below 100,000 t) in the first year, in the scheme in the latest
--   left: not in the table         in the scheme in the first year, not in the latest year's table
--   left: fell below threshold     in the scheme in the first year, a 58B eligible facility in the latest
--   outside the scheme             a 58B eligible facility in every year it is in the table (left out of every total)
--
-- covered_*_58b_t: a site's covered emissions in a year it is in the table only as a 58B eligible facility (not in
-- any scheme total, but shows what a site that fell below the threshold still emitted).
-- The sector is the latest year's if the site is in the scheme then, otherwise the first year's.
-- emissions_effect_t and baseline_effect_t split a continuing site's change in gap when it has a baseline both years:
-- gap change = change in (covered + ACCUs issued) - change in baseline. Other sites' gap changes are in other_gap_t.
CREATE OR REPLACE VIEW safeguard_site_change AS
WITH y AS (SELECT min(year) AS y0, max(year) AS y1 FROM safeguard),
a AS (SELECT sy.* FROM safeguard_site_years sy, y WHERE sy.year = y.y0),
b AS (SELECT sy.* FROM safeguard_site_years sy, y WHERE sy.year = y.y1),
j AS (
    SELECT
        coalesce(b.site_id, a.site_id)                                       AS site_id,
        coalesce(a.site_name, b.site_name)                                   AS site_name,
        CASE WHEN b.in_scheme THEN b.sector ELSE coalesce(a.sector, b.sector) END AS sector,
        CASE WHEN b.in_scheme THEN b.state ELSE coalesce(a.state, b.state) END    AS state,
        CASE
            WHEN a.in_scheme AND b.in_scheme                THEN 'continuing'
            WHEN b.in_scheme AND a.site_id IS NULL          THEN 'entered: new to the table'
            WHEN b.in_scheme                                THEN 'entered: rose above threshold'
            WHEN a.in_scheme AND b.site_id IS NULL          THEN 'left: not in the table'
            WHEN a.in_scheme                                THEN 'left: fell below threshold'
            ELSE 'outside the scheme'
        END                                                                  AS status,
        coalesce(b.emitters, a.emitters)                                     AS emitters,
        CASE WHEN a.in_scheme THEN a.covered_t END                           AS covered_start_t,
        CASE WHEN b.in_scheme THEN b.covered_t END                           AS covered_latest_t,
        CASE WHEN NOT a.in_scheme THEN a.covered_t END                       AS covered_start_58b_t,
        CASE WHEN NOT b.in_scheme THEN b.covered_t END                       AS covered_latest_58b_t,
        CASE WHEN a.in_scheme THEN a.baseline_t END                          AS baseline_start_t,
        CASE WHEN b.in_scheme THEN b.baseline_t END                          AS baseline_latest_t,
        CASE WHEN a.in_scheme THEN a.before_units_t END                      AS before_units_start_t,
        CASE WHEN b.in_scheme THEN b.before_units_t END                      AS before_units_latest_t,
        CASE WHEN a.in_scheme THEN a.gap_t END                               AS gap_start_t,
        CASE WHEN b.in_scheme THEN b.gap_t END                               AS gap_latest_t,
        a.in_scheme AND b.in_scheme AND a.has_baseline AND b.has_baseline    AS both_baselines
    FROM a FULL JOIN b USING (site_id)
)
SELECT
    site_id,
    site_name,
    sector,
    state,
    status,
    emitters,
    covered_start_t,
    covered_latest_t,
    coalesce(covered_latest_t, 0) - coalesce(covered_start_t, 0)                       AS covered_change_t,
    covered_start_58b_t,
    covered_latest_58b_t,
    baseline_start_t,
    baseline_latest_t,
    gap_start_t,
    gap_latest_t,
    coalesce(gap_latest_t, 0) - coalesce(gap_start_t, 0)                               AS gap_change_t,
    CASE WHEN both_baselines THEN before_units_latest_t - before_units_start_t END      AS emissions_effect_t,
    CASE WHEN both_baselines THEN -(baseline_latest_t - baseline_start_t) END          AS baseline_effect_t,
    CASE WHEN NOT coalesce(both_baselines, false)
         THEN coalesce(gap_latest_t, 0) - coalesce(gap_start_t, 0) END                 AS other_gap_t
FROM j;
