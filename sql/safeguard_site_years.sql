-- One row per Safeguard site per year: a site is the same facility followed across years (nger.safeguard.assign_sites:
-- same name, same name apart from punctuation, or a hand-checked link in data/reference/safeguard_facility_links.csv).
-- A site-year adds up its rows: a facility reported by two responsible emitters (changed hands during the year) or a
-- facility reported as two (Fisherman's Landing in 2024-25). Gap, shortfall and headroom are as in
-- safeguard_facilities (before carbon units); gap_t is summed over rows with a baseline and is NULL if none has one.
CREATE OR REPLACE VIEW safeguard_site_years AS
SELECT
    s.site_id,
    any_value(s.site_name)                       AS site_name,
    f.year,
    bool_and(f.in_scheme)                        AS in_scheme,      -- assign_sites raises if a site-year mixes 58B
    min(f.sector)                                AS sector,
    max(f.sector)                                AS sector_max,     -- tests check sector = sector_max
    min(f.state)                                 AS state,
    max(f.state)                                 AS state_max,
    count(*)                                     AS rows,
    string_agg(DISTINCT f.emitter, '; ' ORDER BY f.emitter) AS emitters,
    sum(f.covered_t)                             AS covered_t,
    bool_and(NOT f.no_baseline)                  AS has_baseline,
    sum(f.baseline_t)                            AS baseline_t,
    sum(f.before_units_t) FILTER (WHERE NOT f.no_baseline) AS before_units_t,
    sum(f.gap_t)                                 AS gap_t,
    sum(f.shortfall_t)                           AS shortfall_t,
    sum(f.headroom_t)                            AS headroom_t
FROM safeguard_facilities f
JOIN safeguard_sites s USING (year, facility_key)
GROUP BY s.site_id, f.year;
