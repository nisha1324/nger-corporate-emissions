-- How each Safeguard year's facilities in the scheme were linked to a controlling corporation: by the same name, by
-- a hand-checked link (and its evidence), or not at all. Emitters are counted once per year (an emitter with several
-- facilities has one link); facilities and tonnes are summed over rows.
WITH f AS (
    SELECT f.year, f.facility_key, f.covered_t, o.emitter_key,
           CASE WHEN o.link_rule = 'same name' THEN 'same name'
                WHEN o.link_rule = 'hand-checked link' THEN 'hand-checked: ' || o.evidence
                ELSE 'not linked' END AS how
    FROM safeguard_facilities f
    JOIN safeguard_owners o ON o.year = f.year AND o.emitter_key = f.emitter_key
    WHERE f.in_scheme
)
SELECT
    year,
    how,
    count(DISTINCT emitter_key)                                                  AS emitters,
    count(*)                                                                     AS rows,
    round(sum(covered_t) / 1e6, 2)                                               AS covered_mt,
    round(100 * sum(covered_t) / sum(sum(covered_t)) OVER (PARTITION BY year), 1) AS covered_share_pct
FROM f
GROUP BY year, how
ORDER BY year, CASE how WHEN 'same name' THEN 1 WHEN 'hand-checked: group name' THEN 2
                        WHEN 'hand-checked: published ownership' THEN 3 ELSE 4 END;
