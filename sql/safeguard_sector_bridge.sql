-- From the first to the latest Safeguard year, by sector and for the whole scheme ('All sectors'): how much of the
-- change in covered emissions and in the gap against baselines (before units) comes from the same sites, and how
-- much from sites entering or leaving the scheme. Each row adds up exactly (in tonnes):
--   covered_latest = covered_start + same_sites_change + entered + left
--   gap_latest     = gap_start + baseline_effect + emissions_effect + other_same_site + entered + left
-- "left" figures are negative (what the scheme lost). Sites outside the scheme in both years are not counted.
WITH s AS (SELECT * FROM safeguard_site_change WHERE status <> 'outside the scheme'),
g AS (
    SELECT
        coalesce(sector, 'All sectors')                                                     AS sector,
        GROUPING(sector)                                                                    AS is_total,
        count(*) FILTER (WHERE status = 'continuing')                                       AS same_sites,
        count(*) FILTER (WHERE status = 'entered: new to the table')                        AS entered_new,
        count(*) FILTER (WHERE status = 'entered: rose above threshold')                    AS entered_threshold,
        count(*) FILTER (WHERE status = 'left: not in the table')                           AS left_gone,
        count(*) FILTER (WHERE status = 'left: fell below threshold')                       AS left_threshold,
        count(*) FILTER (WHERE status = 'continuing' AND covered_change_t < 0)              AS same_sites_cut,
        count(*) FILTER (WHERE status = 'continuing' AND covered_change_t > 0)              AS same_sites_rose,
        count(*) FILTER (WHERE status = 'continuing' AND gap_start_t <= 0 AND gap_latest_t > 0) AS crossed_above,
        count(*) FILTER (WHERE status = 'continuing' AND gap_start_t > 0 AND gap_latest_t <= 0) AS crossed_below,
        coalesce(sum(covered_start_t), 0)                                                   AS covered_start_t,
        coalesce(sum(covered_change_t) FILTER (WHERE status = 'continuing'), 0)             AS same_sites_change_t,
        coalesce(sum(covered_change_t) FILTER (WHERE status LIKE 'entered%'), 0)            AS entered_t,
        coalesce(sum(covered_change_t) FILTER (WHERE status LIKE 'left%'), 0)               AS left_t,
        coalesce(sum(covered_latest_t), 0)                                                  AS covered_latest_t,
        coalesce(sum(gap_start_t), 0)                                                       AS gap_start_t,
        coalesce(sum(baseline_effect_t), 0)                                                 AS baseline_effect_t,
        coalesce(sum(emissions_effect_t), 0)                                                AS emissions_effect_t,
        coalesce(sum(other_gap_t) FILTER (WHERE status = 'continuing'), 0)                  AS other_same_site_t,
        coalesce(sum(gap_change_t) FILTER (WHERE status LIKE 'entered%'), 0)                AS gap_entered_t,
        coalesce(sum(gap_change_t) FILTER (WHERE status LIKE 'left%'), 0)                   AS gap_left_t,
        coalesce(sum(gap_latest_t), 0)                                                      AS gap_latest_t
    FROM s
    GROUP BY GROUPING SETS ((sector), ())
)
SELECT
    sector,
    same_sites, entered_new, entered_threshold, left_gone, left_threshold,
    same_sites_cut, same_sites_rose, crossed_above, crossed_below,
    round(covered_start_t / 1e6, 2)            AS covered_start_mt,
    round(same_sites_change_t / 1e6, 2)        AS same_sites_change_mt,
    round(entered_t / 1e6, 2)                  AS entered_mt,
    round(left_t / 1e6, 2)                     AS left_mt,
    round(covered_latest_t / 1e6, 2)           AS covered_latest_mt,
    round(100 * same_sites_change_t / nullif(covered_start_t + left_t, 0), 1) AS same_sites_change_pct,
    round(gap_start_t / 1e6, 2)                AS gap_start_mt,
    round(baseline_effect_t / 1e6, 2)          AS baseline_effect_mt,
    round(emissions_effect_t / 1e6, 2)         AS emissions_effect_mt,
    round(other_same_site_t / 1e6, 2)          AS other_same_site_mt,
    round(gap_entered_t / 1e6, 2)              AS gap_entered_mt,
    round(gap_left_t / 1e6, 2)                 AS gap_left_mt,
    round(gap_latest_t / 1e6, 2)               AS gap_latest_mt
FROM g
ORDER BY is_total, covered_latest_t DESC;
