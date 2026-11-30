-- Data-quality checks on the parsed tables. `expected` is NULL for counts that are information only.
WITH corp AS (SELECT * FROM filings WHERE "table" = 'corp'),
dup_names AS (
    SELECT count(*) AS n FROM (
        SELECT "table", year, name_key FROM filings GROUP BY ALL HAVING count(*) > 1)
),
dup_ids AS (
    SELECT count(*) AS n FROM (
        SELECT "table", year, id_number FROM filings WHERE id_number IS NOT NULL GROUP BY ALL HAVING count(*) > 1)
),
ids_many_names AS (
    SELECT count(*) AS n FROM (
        SELECT id_number FROM corp WHERE id_number IS NOT NULL GROUP BY 1 HAVING count(DISTINCT name_key) > 1)
),
measures AS (
    SELECT count(*) AS n FROM (SELECT year FROM corp GROUP BY 1 HAVING count(DISTINCT energy_measure) > 1)
)
SELECT * FROM (VALUES
    (1,  'Files read (17 years x 2 tables)',
         (SELECT count(DISTINCT "table" || year) FROM filings), 34),
    (2,  'Corporation rows (all years)',
         (SELECT count(*) FROM corp), NULL),
    (3,  'RTC holder rows (all years)',
         (SELECT count(*) FROM filings WHERE "table" = 'rtc'), NULL),
    (4,  'Same name twice in one year and table',
         (SELECT n FROM dup_names), 0),
    (5,  'Same identifier twice in one year and table',
         (SELECT n FROM dup_ids), 0),
    (6,  'Negative emissions or energy values',
         (SELECT count(*) FROM filings WHERE scope1_t < 0 OR scope2_t < 0 OR energy_gj < 0), 0),
    (7,  '2011-12: published "Scope 1+2" differs from scope 1 + scope 2 by more than 1 t',
         (SELECT count(*) FROM filings WHERE scope12_published_t IS NOT NULL
            AND abs(scope12_published_t - (scope1_t + scope2_t)) > 1), 0),
    (8,  '2011-12: published "Scope 1+2" differs by exactly 1 t (rounding)',
         (SELECT count(*) FROM filings WHERE scope12_published_t IS NOT NULL
            AND abs(scope12_published_t - (scope1_t + scope2_t)) = 1), NULL),
    (9,  'Corporations listed with no figures (withheld or no report)',
         (SELECT count(*) FROM filings WHERE status <> 'reported'), NULL),
    (10, 'Reported rows with a blank figure (left missing, never read as 0)',
         (SELECT count(*) FROM filings WHERE status = 'reported'
            AND (scope1_t IS NULL OR scope2_t IS NULL OR energy_gj IS NULL)), NULL),
    (11, 'Corporations with scope 1 + scope 2 under the 50 kt publication threshold',
         (SELECT count(*) FROM corp WHERE scope1_t + scope2_t < 50000), 0),
    (12, 'Identifiers (ABN or ACN) failing their check digit',
         (SELECT count(*) FROM filings WHERE id_valid = false), 0),
    (13, 'Corporation rows from 2013-14 with no usable identifier',
         (SELECT count(*) FROM corp WHERE year >= '2013-14' AND coalesce(id_type, 'none') = 'none'), NULL),
    (14, 'Identifiers that appear under more than one name across years',
         (SELECT n FROM ids_many_names), NULL),
    (15, 'Rows whose note says a facility is also reported by another corporation',
         (SELECT count(*) FROM filings WHERE note ILIKE '%same data%' OR note ILIKE '%appearing twice%'), NULL),
    (16, 'Footnote markers removed from names (e.g. "Boral Limited2")',
         (SELECT count(*) FROM filings WHERE footnote_marker), NULL),
    (17, 'Names containing an undecodable character',
         (SELECT count(*) FROM filings WHERE name LIKE '%' || chr(65533) || '%'), 0),
    (18, 'Years whose corporation table mixes energy measures',
         (SELECT n FROM measures), 0),
    (19, 'Files that are not UTF-8 (decoded as Windows-1252)',
         (SELECT count(DISTINCT "table" || year) FROM filings WHERE encoding = 'cp1252'), NULL),
    (20, 'Table footnotes set aside (not data rows)',
         (SELECT count(*) FROM footnotes), NULL)
) AS t(check_no, "check", found, expected)
ORDER BY check_no;
