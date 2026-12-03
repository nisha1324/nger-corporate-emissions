-- Each controlling corporation with Safeguard facilities, per year: its facilities' covered emissions as a share of
-- the scope 1 it published, and their position against their baselines before carbon units. A share above 100%
-- is possible only where a facility changed hands during the year or the two tables were published at different
-- dates; covered_above_scope1 flags it.
-- covered_share_pct and shortfall_share_pct are shares of the whole scheme that year (every facility in the
-- scheme, linked to a corporation or not), the same base as the facility and sector shares.
WITH scheme AS (
    SELECT year, sum(covered_t) AS covered_t, sum(shortfall_t) AS shortfall_t
    FROM safeguard_facilities
    WHERE in_scheme
    GROUP BY year
)
SELECT
    c.year,
    c.corporation,
    c.entity_id,
    c.facilities,
    round(c.covered_t / 1e6, 3)                                          AS covered_mt,
    round(c.scope1_t / 1e6, 3)                                           AS scope1_mt,
    round(100 * c.covered_t / c.scope1_t, 1)                             AS share_of_scope1_pct,
    c.covered_t > c.scope1_t                                             AS covered_above_scope1,
    round(100 * c.ch4_t / c.covered_t, 0)                                AS methane_pct,
    c.above,
    round(c.shortfall_t / 1e6, 3)                                        AS shortfall_mt,
    round(c.headroom_t / 1e6, 3)                                         AS headroom_mt,
    round(c.gap_t / 1e6, 3)                                              AS net_gap_mt,
    round(100 * c.covered_t / s.covered_t, 1)                            AS covered_share_pct,
    round(100 * c.shortfall_t / s.shortfall_t, 1)                        AS shortfall_share_pct,
    c.link_rules,
    c.emitters
FROM safeguard_corp_years c
JOIN scheme s USING (year)
ORDER BY c.year, c.covered_t DESC;
