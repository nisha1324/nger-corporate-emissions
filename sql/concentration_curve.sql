-- Cumulative share of scope 1 by rank in the latest year (for the concentration chart).
SELECT
    row_number() OVER (ORDER BY scope1_t DESC, name)                       AS rank,
    100 * sum(scope1_t) OVER (ORDER BY scope1_t DESC, name ROWS UNBOUNDED PRECEDING)
        / sum(scope1_t) OVER ()                                            AS cumulative_pct
FROM filings
WHERE "table" = 'corp' AND year = getvariable('latest_year') AND scope1_t IS NOT NULL
ORDER BY rank;
