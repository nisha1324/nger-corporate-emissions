-- Each controlling corporation with Safeguard facilities, per year: its facilities' covered emissions as a share of
-- the scope 1 it published, and their position against their baselines before carbon units. A share above 100%
-- is possible only where a facility changed hands during the year or the two tables were published at different
-- dates; covered_above_scope1 flags it.
SELECT
    year,
    corporation,
    entity_id,
    facilities,
    round(covered_t / 1e6, 3)                                            AS covered_mt,
    round(scope1_t / 1e6, 3)                                             AS scope1_mt,
    round(100 * covered_t / scope1_t, 1)                                 AS share_of_scope1_pct,
    covered_t > scope1_t                                                 AS covered_above_scope1,
    round(100 * ch4_t / covered_t, 0)                                    AS methane_pct,
    above,
    round(shortfall_t / 1e6, 3)                                          AS shortfall_mt,
    round(headroom_t / 1e6, 3)                                           AS headroom_mt,
    round(gap_t / 1e6, 3)                                                AS net_gap_mt,
    round(100 * covered_t / sum(covered_t) OVER (PARTITION BY year), 1)  AS covered_share_pct,
    round(100 * shortfall_t / sum(shortfall_t) OVER (PARTITION BY year), 1) AS shortfall_share_pct,
    link_rules,
    emitters
FROM safeguard_corp_years
ORDER BY year, covered_t DESC;
