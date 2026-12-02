-- Each state or territory per Safeguard year (facilities in the scheme). 'National' is how transport facilities that
-- operate across states (airlines, rail and road freight) are listed; a facility in two states is listed as both
-- ('NSW; VIC') and kept as its own row. Counts are distinct facilities; tonnes are summed over rows.
WITH f AS (SELECT * FROM safeguard_facilities WHERE in_scheme),
st AS (
    SELECT
        year,
        state,
        count(DISTINCT facility_key)                                         AS facilities,
        sum(covered_t)                                                       AS covered_t,
        sum(ch4_t)                                                           AS ch4_t,
        sum(baseline_t)                                                      AS baseline_t,
        sum(gap_t)                                                           AS gap_t,
        count(DISTINCT facility_key) FILTER (WHERE gap_t > 0)                AS above,
        count(DISTINCT facility_key) FILTER (WHERE NOT no_baseline)          AS with_baseline,
        sum(shortfall_t)                                                     AS shortfall_t,
        sum(headroom_t)                                                      AS headroom_t
    FROM f
    GROUP BY year, state
),
top_sector AS (
    SELECT year, state, arg_max(sector, covered_t) AS top_sector, max(covered_t) AS top_sector_t
    FROM (SELECT year, state, sector, sum(covered_t) AS covered_t FROM f GROUP BY year, state, sector)
    GROUP BY year, state
)
SELECT
    st.year,
    st.state,
    st.facilities,
    round(st.covered_t / 1e6, 2)                                                   AS covered_mt,
    round(100 * st.covered_t / sum(st.covered_t) OVER (PARTITION BY st.year), 1)   AS covered_share_pct,
    round(100 * st.ch4_t / st.covered_t, 1)                                        AS methane_pct,
    round(st.baseline_t / 1e6, 2)                                                  AS baseline_mt,
    round(st.gap_t / 1e6, 2)                                                       AS net_gap_mt,
    st.above,
    round(100.0 * st.above / st.with_baseline, 0)                                  AS above_pct,
    round(st.shortfall_t / 1e6, 2)                                                 AS shortfall_mt,
    round(100 * st.shortfall_t / sum(st.shortfall_t) OVER (PARTITION BY st.year), 1) AS shortfall_share_pct,
    round(st.headroom_t / 1e6, 2)                                                  AS headroom_mt,
    t.top_sector,
    round(100 * t.top_sector_t / st.covered_t, 0)                                  AS top_sector_pct
FROM st JOIN top_sector t USING (year, state)
ORDER BY st.year, st.covered_t DESC;
