-- Corporations in the table in only one of getvariable('start_year') and getvariable('latest_year'),
-- largest first. A corporation leaves the table when it falls below the publication threshold,
-- stops operating, or is bought and reported inside another group; the table does not say which.
WITH shared AS (
    SELECT e.entity_id,
           string_agg(DISTINCT regexp_extract(f.note, 'same data for the (.+?) in their', 1), ', ') AS facility
    FROM filings f
    JOIN entities e USING ("table", year, row_no)
    WHERE f.note ILIKE '%same data%' AND f.year IN (getvariable('start_year'), getvariable('latest_year'))
    GROUP BY e.entity_id
),
pairs AS (
    SELECT entity_id,
           max(scope1_t) FILTER (WHERE year = getvariable('start_year'))  AS s0,
           max(scope1_t) FILTER (WHERE year = getvariable('latest_year')) AS s1,
           max(name)                                                      AS name
    FROM entity_years
    WHERE year IN (getvariable('start_year'), getvariable('latest_year'))
    GROUP BY entity_id
    HAVING count(*) = 1
)
SELECT
    CASE WHEN s0 IS NULL THEN 'entered' ELSE 'left' END                AS direction,
    entity_id,
    name,
    coalesce(s1, s0) / 1e6                                             AS scope1_mt,
    (SELECT max(year) FROM entity_years y WHERE y.entity_id = p.entity_id
        AND y.year <= getvariable('latest_year'))                      AS last_year_listed,
    (SELECT min(year) FROM entity_years y WHERE y.entity_id = p.entity_id) AS first_year_listed,
    shared.facility                                                    AS shared_facility
FROM pairs p
LEFT JOIN shared USING (entity_id)
ORDER BY direction, scope1_mt DESC, entity_id;
