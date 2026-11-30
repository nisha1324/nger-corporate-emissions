-- One row per corporation (entity) per year, for comparing years (Part 2).
-- Corporation table only: RTC holders report single facilities on another company's behalf.
-- A corporation listed without figures (2 rows, both before 2014-15) counts as 0, so that
-- each year's total equals the Part 1 total exactly.
CREATE VIEW entity_years AS
SELECT
    f.year,
    e.entity_id,
    e.entity_name,
    f.name,
    f.status,
    coalesce(f.scope1_t, 0) AS scope1_t,
    coalesce(f.scope2_t, 0) AS scope2_t,
    f.energy_gj
FROM filings f
JOIN entities e USING ("table", year, row_no)
WHERE f."table" = 'corp';
