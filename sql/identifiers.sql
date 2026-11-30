-- Identifiers in the corporation table, by year (the column exists from 2013-14).
-- A corporation listed without figures has no identifier either, so it counts as 'no usable id'.
SELECT
    year,
    count(*)                                           AS corporations,
    count(*) FILTER (WHERE id_type = 'ABN')            AS abn,
    count(*) FILTER (WHERE id_type = 'ACN')            AS acn,
    count(*) FILTER (WHERE coalesce(id_type, 'none') = 'none') AS no_usable_id,
    count(*) FILTER (WHERE id_valid = false)           AS failing_check_digit
FROM filings
WHERE "table" = 'corp' AND year >= '2013-14'
GROUP BY year
ORDER BY year;
