-- One row per controlling corporation per Safeguard year: the facilities in the scheme whose responsible emitter is
-- linked to it (safeguard_owners: same name, or a hand-checked link), against the scope 1 it published that year.
-- A facility that changed hands during the year has a row per responsible emitter and counts at each one's
-- corporation. Gap, shortfall and headroom are as in safeguard_facilities (before carbon units): shortfall and
-- headroom are summed over facilities, gap is their difference (a group's own SMCs can meet its own shortfall).
CREATE OR REPLACE VIEW safeguard_corp_years AS
WITH c AS (
    SELECT f.year, e.entity_id, f.name, f.name_key, f.scope1_t
    FROM filings f
    JOIN entities e USING ("table", year, row_no)
    WHERE f."table" = 'corp'
)
SELECT
    o.year,
    o.entity_id,
    any_value(c.name)                                              AS corporation,
    any_value(c.scope1_t)                                          AS scope1_t,
    count(DISTINCT f.facility_key)                                 AS facilities,
    string_agg(DISTINCT o.emitter, '; ' ORDER BY o.emitter)        AS emitters,
    string_agg(DISTINCT o.link_rule, '; ' ORDER BY o.link_rule)    AS link_rules,
    sum(f.covered_t)                                               AS covered_t,
    sum(f.ch4_t)                                                   AS ch4_t,
    sum(f.baseline_t)                                              AS baseline_t,
    sum(f.gap_t)                                                   AS gap_t,
    sum(f.shortfall_t)                                             AS shortfall_t,
    sum(f.headroom_t)                                              AS headroom_t,
    count(DISTINCT f.facility_key) FILTER (WHERE f.gap_t > 0)      AS above
FROM safeguard_facilities f
JOIN safeguard_owners o ON o.year = f.year AND o.emitter_key = f.emitter_key
JOIN c ON c.year = o.year AND c.name_key = o.corporation_key
WHERE f.in_scheme
GROUP BY o.year, o.entity_id;
