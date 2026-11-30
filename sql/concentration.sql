-- How concentrated direct (scope 1) emissions are, year by year, among published corporations.
WITH c AS (
    SELECT year, scope1_t,
           row_number() OVER (PARTITION BY year ORDER BY scope1_t DESC, name) AS rank,
           sum(scope1_t) OVER (PARTITION BY year ORDER BY scope1_t DESC, name ROWS UNBOUNDED PRECEDING)
               / sum(scope1_t) OVER (PARTITION BY year)                      AS cum_share
    FROM filings
    WHERE "table" = 'corp' AND scope1_t IS NOT NULL
)
SELECT
    year,
    count(*)                                                   AS corporations,
    round(100 * max(cum_share) FILTER (WHERE rank <= 10), 1)   AS top10_share_pct,
    round(100 * max(cum_share) FILTER (WHERE rank <= 20), 1)   AS top20_share_pct,
    min(rank) FILTER (WHERE cum_share >= 0.5)                  AS corporations_for_half,
    min(rank) FILTER (WHERE cum_share >= 0.8)                  AS corporations_for_80pct
FROM c
GROUP BY year
ORDER BY year;
