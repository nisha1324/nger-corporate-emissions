-- Responsible emitters of facilities in the scheme that are not linked to a controlling corporation, per year,
-- largest first: under a parent not identified by name or a checked source, or in no published corporate table.
SELECT
    f.year,
    o.emitter,
    count(*)                                AS facilities,
    string_agg(f.facility, '; ' ORDER BY f.facility) AS facility_names,
    round(sum(f.covered_t) / 1e6, 3)        AS covered_mt,
    round(sum(f.shortfall_t) / 1e6, 3)      AS shortfall_mt
FROM safeguard_facilities f
JOIN safeguard_owners o ON o.year = f.year AND o.emitter_key = f.emitter_key
WHERE f.in_scheme AND o.entity_id IS NULL
GROUP BY f.year, o.emitter
ORDER BY f.year, sum(f.covered_t) DESC;
