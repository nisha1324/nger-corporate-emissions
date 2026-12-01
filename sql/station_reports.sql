-- One row per power station per reporting corporation per year (types F and FA), from the CER's
-- designated generation facility tables, with that corporation's entity in the same year's corporate
-- table. entity_id is NULL when the reporter is not in that year's corporate table under the same
-- name: it was below the publication threshold, or the table lists its parent instead.
CREATE VIEW station_reports AS
SELECT
    g.year, g.row_no, g.reporter, g.reporter_key, g.facility, g.facility_key, g.type, g.state,
    g.electricity_gj, g.scope1_t, g.scope2_t, g.primary_fuel, g.status,
    c.entity_id
FROM generation g
LEFT JOIN (SELECT f.year, f.name_key, e.entity_id
           FROM filings f
           JOIN entities e USING ("table", year, row_no)
           WHERE f."table" = 'corp') c
       ON c.year = g.year AND c.name_key = g.reporter_key
WHERE g.type IN ('F', 'FA');
