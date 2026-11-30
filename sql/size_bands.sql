-- Corporations in the latest year by size (scope 1 + scope 2), and their share of scope 1.
WITH c AS (
    SELECT scope1_t, scope2_t, scope1_t + scope2_t AS total_t
    FROM filings
    WHERE "table" = 'corp' AND year = getvariable('latest_year')
      AND scope1_t IS NOT NULL AND scope2_t IS NOT NULL
),
b AS (
    SELECT *,
           CASE WHEN total_t < 100e3 THEN 1 WHEN total_t < 250e3 THEN 2 WHEN total_t < 1e6 THEN 3
                WHEN total_t < 5e6 THEN 4 ELSE 5 END AS band
    FROM c
)
SELECT
    band,
    CASE band WHEN 1 THEN '50-100 kt' WHEN 2 THEN '100-250 kt' WHEN 3 THEN '250 kt-1 Mt'
              WHEN 4 THEN '1-5 Mt' ELSE '5 Mt or more' END        AS size,
    count(*)                                                     AS corporations,
    round(100 * count(*) / sum(count(*)) OVER (), 1)             AS corporations_pct,
    round(sum(scope1_t) / 1e6, 1)                                AS scope1_mt,
    round(100 * sum(scope1_t) / sum(sum(scope1_t)) OVER (), 1)   AS scope1_pct,
    round(sum(scope2_t) / 1e6, 1)                                AS scope2_mt,
    round(100 * sum(scope2_t) / sum(sum(scope2_t)) OVER (), 1)   AS scope2_pct
FROM b
GROUP BY band
ORDER BY band;
